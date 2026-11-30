"""v1.1.28 ortak paketlerle çevrimdışı çeviri motorları (bkz. yerelzeka.py).

GemmaEngine   TranslateGemma GGUF (ortak `llm` paketi) — programla gelen llama.cpp `llama-server` (Vulkan: ekran kartı, yoksa işlemci)
              yerel bir bağlantı noktasında açılır; istem biçimi ve havacılık yönergesi öbür programlarla aynıdır (ortak-cekirdek fc-mt.js
              gemmaPrompt); metinde geçen sözlük terimleri zorunlu karşılık olarak verilir.
OnnxNLLB      Meta NLLB-200 600M ONNX (ortak `mt` paketi) — onnxruntime (Windows'ta DirectML ile ekran kartı, olmazsa işlemci) +
              tokenizers; ışın araması (4). Cümle bölme, terim koruma ve İngilizce pivot NLLBEngine'den gelir.
"""
from __future__ import annotations
import atexit, json, os, socket, subprocess, sys, threading, time, urllib.request
import numpy as np
from . import yerelzeka as YZ

NAMES = {'tr': 'Turkish', 'en': 'English', 'ar': 'Arabic'}
NLLB_CODE = {'en': 'eng_Latn', 'tr': 'tur_Latn', 'ar': 'arb_Arab'}


def gemma_prompt(text, src, tgt, terms=None, domain='havacilik'):
    S, T = NAMES[src], NAMES[tgt]
    gl = '; '.join(f'{a} = {b}' for a, b in (terms or []))
    return (f'<start_of_turn>user\nYou are a professional {S} ({src}) to {T} ({tgt}) translator. Your goal is to accurately convey the meaning '
            f'and nuances of the original {S} text while adhering to {T} grammar, vocabulary, and cultural sensitivities. '
            + ('Keep numbers, names, units and codes unchanged.' if domain == 'genel' else
               'The text comes from official aviation training and operations documents: use standard ICAO/EASA aviation terminology and a '
               'formal register; keep numbers, units, codes and abbreviations unchanged.')
            + (f' Use exactly these term translations: {gl}.' if gl else '')
            + f'\nProduce only the {T} translation, without any additional explanations or commentary. Please translate the following {S} '
              f'text into {T}:\n\n\n{text}<end_of_turn>\n<start_of_turn>model\n')


# ------------------------------------------------------------------ llama-server
def server_exe():
    e = os.environ.get('PX_LLAMA_SERVER')
    if e and os.path.isfile(e): return e
    base = getattr(sys, '_MEIPASS', None) or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    for d in (os.path.join(base, 'llama'), os.path.join(os.path.dirname(sys.executable), 'llama'), os.path.join(base, '_internal', 'llama')):
        for n in ('llama-server.exe', 'llama-server'):
            p = os.path.join(d, n)
            if os.path.isfile(p): return p
    return None


class _Server:
    lock = threading.Lock(); proc = None; port = None; model = None

    @classmethod
    def url(cls, model, gpu=True):
        with cls.lock:
            if cls.proc and cls.proc.poll() is None and cls.model == model: return f'http://127.0.0.1:{cls.port}'
            cls.stop()
            exe = server_exe()
            if not exe: raise RuntimeError('llama-server missing')
            s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close()
            args = [exe, '-m', model, '--host', '127.0.0.1', '--port', str(port), '-c', '8192', '-np', '1', '--no-webui',
                    '-ngl', '999' if gpu else '0', '-t', str(max(1, (os.cpu_count() or 4) - 1))]
            flags = 0x08000000 if os.name == 'nt' else 0          # CREATE_NO_WINDOW
            cls.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, stdin=subprocess.DEVNULL,
                                        cwd=os.path.dirname(exe), creationflags=flags)
            cls.port = port; cls.model = model
            t0 = time.time()
            while time.time() - t0 < 600:                         # 12B ilk yüklemede yavaş diskte birkaç dakika sürebilir
                if cls.proc.poll() is not None:
                    cls.proc = None
                    if gpu: return cls.url(model, gpu=False)        # ekran kartı sürücüsü sorunu: işlemciyle
                    raise RuntimeError('llama-server exited')
                try:
                    with urllib.request.urlopen(f'http://127.0.0.1:{port}/health', timeout=2) as r:
                        if r.status == 200: return f'http://127.0.0.1:{port}'
                except Exception:
                    pass
                time.sleep(0.5)
            cls.stop(); raise RuntimeError('llama-server timeout')

    @classmethod
    def stop(cls):
        p = cls.proc; cls.proc = None; cls.model = None
        if p and p.poll() is None:
            try: p.terminate(); p.wait(10)
            except Exception:
                try: p.kill()
                except Exception: pass


atexit.register(_Server.stop)
YZ._RELEASE_HOOKS.append(_Server.stop)


def gemma_complete(prompt, max_tokens, gpu=True):
    model = YZ.llm_path()
    if not model: raise RuntimeError('TranslateGemma pack not installed')
    url = _Server.url(model, gpu)
    body = json.dumps({'prompt': prompt, 'n_predict': int(max_tokens), 'temperature': 0, 'top_k': 1, 'stop': ['<end_of_turn>'],
                       'cache_prompt': False}).encode('utf-8')
    req = urllib.request.Request(url + '/completion', data=body, headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=900) as r:
        out = json.loads(r.read().decode('utf-8')).get('content', '')
    return out.split('<end_of_turn>')[0].strip()


def gemma_available():
    return bool(YZ.llm_path() and server_exe())


# ------------------------------------------------------------------ NLLB-200 ONNX
class Nllb:
    _inst = {}; _lock = threading.Lock()

    @classmethod
    def get(cls, d, gpu=True):
        with cls._lock:
            if d not in cls._inst: cls._inst[d] = cls(d, gpu)
            return cls._inst[d]

    @classmethod
    def release(cls):
        with cls._lock: cls._inst.clear()

    def __init__(self, d, gpu=True):
        import onnxruntime as ort
        from tokenizers import Tokenizer
        self.tok = Tokenizer.from_file(os.path.join(d, 'tokenizer.json'))
        self.tok.no_truncation(); self.tok.no_padding()
        cfg = json.load(open(os.path.join(d, 'config.json'), encoding='utf-8'))
        self.eos = cfg.get('eos_token_id', 2); self.pad = cfg.get('pad_token_id', 1)
        self.start = cfg.get('decoder_start_token_id', 2)
        self.layers = cfg.get('decoder_layers', 12); self.heads = cfg.get('decoder_attention_heads', 16)
        self.hd = cfg.get('d_model', 1024) // self.heads
        prov = ['CPUExecutionProvider']
        if gpu and 'DmlExecutionProvider' in ort.get_available_providers(): prov = ['DmlExecutionProvider'] + prov
        so = ort.SessionOptions(); so.intra_op_num_threads = max(1, (os.cpu_count() or 4) - 1)
        # bellek: fp32 modeller ~3,5 GB; grafik iyileştirmesi hızı ~4 kat artırır ama belleği ~2 kat kullanır → 16 GB altında kapalı
        so.graph_optimization_level = (ort.GraphOptimizationLevel.ORT_ENABLE_BASIC if YZ.ram_gb() >= 15 else
                                     ort.GraphOptimizationLevel.ORT_DISABLE_ALL); so.enable_cpu_mem_arena = False
        so.add_session_config_entry('session.disable_prepacking', '1')
        if prov[0] == 'DmlExecutionProvider': so.enable_mem_pattern = False; so.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL

        def sess(f):
            try: return ort.InferenceSession(os.path.join(d, 'onnx', f), so, providers=prov)
            except Exception:
                return ort.InferenceSession(os.path.join(d, 'onnx', f), so, providers=['CPUExecutionProvider'])
        self.enc = sess('encoder_model.onnx'); self.dec = sess('decoder_model_merged.onnx')
        self.dec_in = [i.name for i in self.dec.get_inputs()]
        self.dec_out = [o.name for o in self.dec.get_outputs()]
        self.device = 'gpu' if 'Dml' in self.enc.get_providers()[0] else 'cpu'
        self.run_lock = threading.Lock()

    def tid(self, code):
        i = self.tok.token_to_id(code)
        if i is None: raise RuntimeError('token ' + code)
        return i

    def translate(self, sents, src, tgt, beams=4, max_len=256):
        with self.run_lock:
            return [self._one(s, src, tgt, beams, max_len) if s.strip() else '' for s in sents]

    def _one(self, text, src, tgt, beams, max_len):
        ids = self.tok.encode(text, add_special_tokens=False).ids[:480]
        ids = [self.tid(NLLB_CODE[src])] + ids + [self.eos]
        inp = np.array([ids], dtype=np.int64); mask = np.ones_like(inp)
        hs = self.enc.run(None, {'input_ids': inp, 'attention_mask': mask})[0]
        hs = np.repeat(hs, beams, axis=0); mask = np.repeat(mask, beams, axis=0)
        tgt_id = self.tid(NLLB_CODE[tgt])
        empty = np.zeros((beams, self.heads, 0, self.hd), dtype=np.float32)
        past = {n: empty for n in self.dec_in if n.startswith('past_key_values')}
        seqs = [[self.start, tgt_id] for _ in range(beams)]
        scores = np.zeros(beams, dtype=np.float64); scores[1:] = -1e9      # başta tek ışın
        done = []
        cur = np.array([[self.start, tgt_id]] * beams, dtype=np.int64)
        limit = min(max_len, int(len(ids) * 2.2) + 16)
        enc_kv = None
        for step in range(limit):
            feed = {'input_ids': cur, 'encoder_hidden_states': hs, 'encoder_attention_mask': mask}
            if 'use_cache_branch' in self.dec_in: feed['use_cache_branch'] = np.array([step > 0])
            feed.update(past)
            out = dict(zip(self.dec_out, self.dec.run(None, feed)))
            logits = out['logits'][:, -1, :].astype(np.float64)
            logp = logits - logits.max(axis=1, keepdims=True)
            logp = logp - np.log(np.exp(logp).sum(axis=1, keepdims=True))
            logp[:, self.pad] = -1e9
            if len(seqs[0]) < 3: logp[:, self.eos] = -1e9
            cand = (scores[:, None] + logp)
            flat = cand.ravel(); top = np.argpartition(-flat, beams * 2)[:beams * 2]
            top = top[np.argsort(-flat[top])]
            nb, nt, ns = [], [], []
            for k in top:
                b, t = divmod(int(k), logp.shape[1])
                if t == self.eos:
                    done.append((flat[k] / (len(seqs[b]) ** 1.0), seqs[b][2:]))
                    continue
                nb.append(b); nt.append(t); ns.append(flat[k])
                if len(nb) == beams: break
            if len(done) >= beams or not nb: break
            if done and max(d[0] for d in done) > max(s / (len(seqs[0]) + 1) for s in ns): break
            idx = np.array(nb)
            seqs = [seqs[b] + [t] for b, t in zip(nb, nt)]; scores = np.array(ns)
            if enc_kv is None:   # kodlayıcı K/V ilk adımda üretilir; bütün ışınlarda aynıdır (girdi tekrarlandı), sıralama gerekmez
                enc_kv = {n: out['present' + n[len('past_key_values'):]] for n in past if '.encoder.' in n}
            newp = {}
            for n in past:
                newp[n] = enc_kv[n] if '.encoder.' in n else out['present' + n[len('past_key_values'):]][idx]
            past = newp
            cur = np.array([[t] for t in nt], dtype=np.int64)
        if not done:
            done = [(scores[0] / len(seqs[0]), seqs[0][2:])]
        best = max(done, key=lambda x: x[0])[1]
        return self.tok.decode(best, skip_special_tokens=True).strip()


YZ._RELEASE_HOOKS.append(Nllb.release)


def nllb_available():
    if not YZ.mt_dir(): return False
    try:
        import onnxruntime, tokenizers  # noqa: F401
        return True
    except Exception:
        return False
