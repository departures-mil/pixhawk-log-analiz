"""v1.1.28 ortak çevrimdışı çeviri paketleri: öbür programlarla (ortak-cekirdek fc-yerel-zeka-main.js) aynı klasör, durum, kilit ve ilerleme."""
import hashlib, http.server, io, json, os, sys, tarfile, threading, time
import pytest
from app.core import yerelzeka as YZ, ceviri as CV, yz_motor as YM


def _sha(b): return hashlib.sha256(b).hexdigest()


@pytest.fixture
def srv(tmp_path, monkeypatch):
    """Sahte sürüm sunucusu: mt (tar + iki dosya) ve llm (iki parçalı gguf). Range destekli, yavaşlatılabilir."""
    meta = io.BytesIO()
    with tarfile.open(fileobj=meta, mode='w') as t:
        for n, b in (('nllb-200-distilled-600M/tokenizer.json', b'{}'), ('nllb-200-distilled-600M/config.json', b'{}')):
            ti = tarfile.TarInfo(n); ti.size = len(b); t.addfile(ti, io.BytesIO(b))
    enc, dec = os.urandom(300_000), os.urandom(500_000)
    g1, g2 = os.urandom(400_000), os.urandom(200_000)
    files = {'mt-meta.tar': meta.getvalue(), 'enc.onnx': enc, 'dec.onnx': dec, 'g.000': g1, 'g.001': g2}
    man = {'version': 3, 'packs': {
        'mt': {'version': 'mtv1', 'files': [
            {'asset': 'mt-meta.tar', 'size': len(files['mt-meta.tar']), 'sha256': _sha(files['mt-meta.tar']), 'extract': True},
            {'asset': 'enc.onnx', 'size': len(enc), 'sha256': _sha(enc), 'path': 'nllb-200-distilled-600M/onnx/encoder_model.onnx'},
            {'asset': 'dec.onnx', 'size': len(dec), 'sha256': _sha(dec), 'path': 'nllb-200-distilled-600M/onnx/decoder_model_merged.onnx'}]},
        'llm-4b': {'files': [{'asset': 'translategemma-4b-it.gguf', 'size': len(g1) + len(g2), 'sha256': _sha(g1 + g2),
                              'path': 'translategemma-4b-it.gguf',
                              'parts': [{'asset': 'g.000', 'size': len(g1), 'sha256': _sha(g1)}, {'asset': 'g.001', 'size': len(g2), 'sha256': _sha(g2)}]}]},
        'llm-12b': {'files': [{'asset': 'x', 'size': 1, 'sha256': ''}]}}}
    files['paketler.json'] = json.dumps(man).encode()
    hits = {}; slow = {'s': 0}

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_GET(self):
            n = self.path.strip('/'); hits[n] = hits.get(n, 0) + 1
            b = files.get(n)
            if b is None: self.send_response(404); self.end_headers(); return
            st = 0; r = self.headers.get('Range')
            if r: st = int(r.split('=')[1].split('-')[0]); self.send_response(206)
            else: self.send_response(200)
            self.send_header('Content-Length', str(len(b) - st)); self.end_headers()
            for i in range(st, len(b), 65536):
                self.wfile.write(b[i:i + 65536])
                if slow['s']: time.sleep(slow['s'])
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv('PX_YZ_RELEASE', f'http://127.0.0.1:{s.server_address[1]}/')
    monkeypatch.setenv('FC_PAKET_DEPOSU', str(tmp_path / 'depo'))
    monkeypatch.setattr(YZ, 'ram_gb', lambda: 8)
    YZ._MAN.update(t=0, d=None)
    yield {'hits': hits, 'slow': slow, 'files': files}
    s.shutdown()


def test_install_shared_layout(srv, tmp_path):
    evs = []
    got = YZ.install(['llm', 'mt'], evs.append)
    assert got == ['llm', 'mt']
    r = tmp_path / 'depo' / 'yerel-zeka'
    st = json.loads((r / 'durum.json').read_text(encoding='utf-8'))
    assert st['packs']['mt']['version'] == 'mtv1' and 'llm' in st['packs']           # JS ile aynı durum dosyası ve anahtarlar
    assert (r / 'llm' / 'translategemma-4b-it.gguf').stat().st_size == 600_000      # 8 GB → 4B; parçalar birleşti
    assert YZ.mt_dir().endswith('nllb-200-distilled-600M') and YZ.variant() == 'translategemma-4b-it'
    assert (r / 'mt' / '.dosyalar.json').exists() and not (r / '.indirilen' / 'mt').exists()
    assert not (r / '.ilerleme.json').exists() and not (r / '.kilit-indir').exists()
    e = [x for x in evs if x['phase'] == 'indiriliyor']
    assert e and all(k in e[-1] for k in ('pct', 'doneMB', 'totalMB', 'leftMB', 'speed', 'eta')) and evs[-1]['phase'] == 'bitti'
    n = dict(srv['hits'])
    assert YZ.install(['llm', 'mt']) == [] and srv['hits']['enc.onnx'] == n['enc.onnx']   # kurulu: hiçbir şey inmez


def test_already_installed_by_other_program(srv, tmp_path):
    """Öbür program (JS) kurduysa bu program indirmez."""
    r = tmp_path / 'depo' / 'yerel-zeka'; (r / 'mt' / 'nllb-200-distilled-600M' / 'onnx').mkdir(parents=True)
    for f in ('tokenizer.json', 'onnx/encoder_model.onnx', 'onnx/decoder_model_merged.onnx'):
        (r / 'mt' / 'nllb-200-distilled-600M' / f).write_bytes(b'x')
    (r / 'durum.json').write_text(json.dumps({'packs': {'mt': {'version': 'mtv1', 'aktarildi': 'Falcon Ofis'}}}), encoding='utf-8')
    assert YZ.install(['mt']) == [] and 'enc.onnx' not in srv['hits']
    assert YZ.mt_dir()


def test_resume_partial_from_other_program(srv, tmp_path):
    """Başka programın yarım bıraktığı .part dosyası kaldığı yerden sürer."""
    r = tmp_path / 'depo' / 'yerel-zeka' / '.indirilen' / 'mt'; r.mkdir(parents=True)
    (r / 'dec.onnx.part').write_bytes(srv['files']['dec.onnx'][:200_000])
    YZ.install(['mt'])
    assert (tmp_path / 'depo' / 'yerel-zeka' / 'mt' / 'nllb-200-distilled-600M' / 'onnx' / 'decoder_model_merged.onnx').stat().st_size == 500_000


def test_waits_for_other_program_and_shows_its_progress(srv, tmp_path):
    r = YZ.root()
    lock = os.path.join(r, '.kilit-indir')
    with open(lock, 'w') as w: json.dump({'pid': 1, 'program': 'Falcon Ofis', 't': 0}, w)
    with open(os.path.join(r, '.ilerleme.json'), 'w') as w:
        json.dump({'phase': 'indiriliyor', 'pct': 42.0, 'doneMB': 10, 'totalMB': 24, 'program': 'Falcon Ofis', 'pid': 1, 't': int(time.time() * 1000)}, w)
    evs = []
    th = threading.Thread(target=lambda: evs.append(('ok', YZ.install(['mt'], evs.append))))
    th.start(); time.sleep(3)
    assert any(isinstance(e, dict) and e.get('baska') == 'Falcon Ofis' and e.get('pct') == 42.0 for e in evs)
    assert 'enc.onnx' not in srv['hits']                                            # kilit varken indirmez
    os.remove(lock); os.remove(os.path.join(r, '.ilerleme.json'))
    th.join(30)
    assert evs[-1] == ('ok', ['mt'])


def test_stale_lock_is_taken(srv):
    lock = os.path.join(YZ.root(), '.kilit-indir')
    open(lock, 'w').close(); old = time.time() - 600; os.utime(lock, (old, old))
    assert YZ.install(['mt']) == ['mt']


def test_verify_drops_broken_pack(srv, tmp_path):
    YZ.install(['mt'])
    f = tmp_path / 'depo' / 'yerel-zeka' / 'mt' / 'nllb-200-distilled-600M' / 'onnx' / 'encoder_model.onnx'
    f.write_bytes(b'kisa')
    assert YZ.verify(['mt']) == ['mt'] and not YZ.installed('mt')
    assert YZ.install(['mt']) == ['mt'] and f.stat().st_size == 300_000


def test_gemma_prompt_same_as_other_programs():
    p = YM.gemma_prompt('Check the propeller.', 'en', 'ar', [('propeller', 'المروحة')])
    assert p.startswith('<start_of_turn>user\nYou are a professional English (en) to Arabic (ar) translator.')
    assert 'ICAO/EASA aviation terminology' in p and 'Use exactly these term translations: propeller = المروحة.' in p
    assert p.endswith('Check the propeller.<end_of_turn>\n<start_of_turn>model\n')


@pytest.mark.skipif(sys.platform == 'win32', reason='sahte llama-server betiği (shebang) POSIX')
def test_gemma_engine_via_llama_server(srv, tmp_path, monkeypatch):
    YZ.install(['llm'])
    fake = tmp_path / 'llama-server'
    fake.write_text('#!' + sys.executable + '\n' + r'''
import sys, json, http.server
a = sys.argv; port = int(a[a.index('--port') + 1])
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b'{}')
    def do_POST(self):
        b = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        txt = b['prompt'].split('\n\n\n', 1)[1].split('<end_of_turn>')[0]
        self.send_response(200); self.end_headers()
        self.wfile.write(json.dumps({'content': 'TR(' + txt + ')' + ('<end_of_turn>junk' if 'propeller' in txt else '')}).encode())
http.server.HTTPServer(('127.0.0.1', port), H).serve_forever()
''')
    fake.chmod(0o755)
    monkeypatch.setenv('PX_LLAMA_SERVER', str(fake))
    try:
        e = CV.engines({'tx_mode': 'offline'}, net=False)
        assert type(e[0]).__name__ == 'GemmaEngine' and e[0].name == 'TranslateGemma 4B'
        out = e[0].batch(['Check the propeller.', '  Battery  '], 'en', 'tr', CV.entries({}), [])
        assert out[0] == 'TR(Check the propeller.)' and out[1] == '  TR(Battery)  '
    finally:
        YM._Server.stop()


def test_offline_engine_order(srv, monkeypatch):
    YZ.install(['llm', 'mt'])
    monkeypatch.setattr(YM, 'server_exe', lambda: '/x/llama-server')
    monkeypatch.setattr(YM, 'nllb_available', lambda: True)
    names = [type(x).__name__ for x in CV.engines({'tx_mode': 'offline'}, net=False)]
    assert names == ['GemmaEngine', 'OnnxNLLBEngine']
    names = [type(x).__name__ for x in CV.engines({'tx_mode': 'offline', 'yz_llm': False}, net=False)]
    assert names == ['OnnxNLLBEngine']
