"""ArduRover gerçek log ölçümü (v1.1.24).

Girdi: BENCH_DIR (varsayılan /tmp/rvbench) içinde <id>.bin dosyaları; tools_data/crashbench/{rover,rn}_manifest.json (crashbench.py
'rover' / 'repos' / 'rovernormal' taramalarının çıktısı) ve elle, uzman yanıtları okunarak yazılmış etiketler
tools_data/crashbench/labels_rover.json: {"labels": {id: {label: crash|incident|normal, cause, alt, exclude, note}}}.

Etiket anlamı: crash = kaza (çarpma, devrilme, takılıp kalma, kontrolden çıkma) ya da aracı görevi sürdüremez hâle getiren ciddi arıza;
incident = sürüş tamamlandı ama uzmanların belirttiği belirgin bir sorun var (zikzak, rota tutmama, ayar); normal = sorunsuz sürüş.
İkili puan (kırım/olay ↔ normal) crash+incident'i "sorunlu" sayar.

Kullanım: python tools_data/roverbench.py run [--blind]   (--blind: sonuçlar 'blind' etiketiyle geçmişe yazılır)
          python tools_data/roverbench.py score
"""
from __future__ import annotations
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
BENCH = os.environ.get('BENCH_DIR', '/tmp/rvbench')
CB = os.path.join(ROOT, 'tools_data', 'crashbench')


def manifest():
    man = {}
    for f in ('rover_manifest.json', 'rn_manifest.json', 'rb_manifest.json', 'rbn_manifest.json', 'rs_manifest.json', 'rsn_manifest.json'):
        p = os.path.join(CB, f)
        if os.path.exists(p):
            for k, v in json.load(open(p, encoding='utf-8')).items():
                man.setdefault(str(k), {**v, 'id': str(k), 'src': f.split('_')[0]})
    return man


def labels():
    p = os.path.join(CB, 'labels_rover.json')
    if not os.path.exists(p): return {}
    return json.load(open(p, encoding='utf-8')).get('labels', {})


def _one(args):
    tid, m = args
    p = os.path.join(BENCH, f'{tid}.bin')
    if not os.path.exists(p): return None
    t0 = time.time()
    try:
        from app.core import loader, analysis
        L = loader.load(p, use_cache=False)
        A = analysis.Analysis(L)
        v = A.verdict or {}; r = A.root or {}
        return {**m, 'vehicle': A.vehicle, 'frame': _frame(L), 'got': v.get('kind'), 'sev': v.get('severity'), 'got_cause': r.get('cause'),
                'others': r.get('others'), 'overall': A.overall, 'dur': round(L.duration or 0), 'sec': round(time.time() - t0, 1),
                'ev': [e['k'] for e in v.get('evidence', [])], 'bad': [k for k, h in A.health.items() if h.get('status') == 'bad'],
                'warn': [k for k, h in A.health.items() if h.get('status') == 'warn'], 'rv': {k: x for k, x in (getattr(A, 'rv', None) or {}).items()
                                                                                              if isinstance(x, (int, float, bool, str))}}
    except Exception as e:
        return {**m, 'got': 'error', 'err': repr(e)[:300]}


def _frame(L):
    try:
        from app.core import rover
        return rover.frame(L)
    except Exception:
        return None


def analyse(ids=None, jobs=None):
    man = manifest(); lab = labels()
    for tid, l in lab.items():
        if tid in man:
            man[tid] = {**man[tid], 'label_forum': man[tid].get('label'), 'label': l.get('label', man[tid].get('label')),
                        'cause_hint': l.get('cause'), 'cause_alt': l.get('alt') or [], 'exclude': l.get('exclude', False), 'note': l.get('note', ''),
                        'label_src': 'expert'}
    items = sorted((k, v) for k, v in man.items() if (ids is None or k in ids))
    res = []
    with ProcessPoolExecutor(jobs or int(os.environ.get('BENCH_JOBS', '4'))) as ex:
        for r in ex.map(_one, items, chunksize=1):
            if r is None: continue
            res.append(r)
            print(f"{r['id']}: {r.get('vehicle')} label={r.get('label')} got={r.get('got')}/{r.get('sev')} cause={r.get('got_cause')} hint={r.get('cause_hint')}",
                  flush=True)
    return res


def pos(r):
    return r.get('got') == 'crash' or (r.get('got') == 'incident' and r.get('sev') != 'minor')


def score(res):
    ok = [r for r in res if r.get('got') not in (None, 'error') and not r.get('exclude') and r.get('vehicle') == 'Rover'
          and r.get('label') in ('crash', 'incident', 'normal')]
    bad = lambda r: r['label'] in ('crash', 'incident')
    tp = sum(1 for r in ok if bad(r) and pos(r)); fn = sum(1 for r in ok if bad(r) and not pos(r))
    fp = sum(1 for r in ok if not bad(r) and pos(r)); tn = sum(1 for r in ok if not bad(r) and not pos(r))
    cr = [r for r in ok if r['label'] == 'crash']
    ch = [r for r in ok if bad(r) and r.get('cause_hint')]
    want = lambda r: {r['cause_hint'], *(r.get('cause_alt') or [])}
    cm = sum(1 for r in ch if r.get('got_cause') in want(r))
    cm2 = sum(1 for r in ch if r.get('got_cause') in want(r) or set(r.get('others') or []) & want(r))
    return {'n': len(ok), 'n_crash': len(cr), 'n_incident': sum(1 for r in ok if r['label'] == 'incident'), 'n_normal': tn + fp,
            'tp': tp, 'fn': fn, 'fp': fp, 'tn': tn, 'accuracy': round((tp + tn) / max(len(ok), 1), 3),
            'recall': round(tp / max(tp + fn, 1), 3), 'specificity': round(tn / max(tn + fp, 1), 3),
            'crash_caught': sum(1 for r in cr if pos(r)), 'crash_verdict': sum(1 for r in cr if r['got'] == 'crash'),
            'false_crash': sum(1 for r in ok if r['label'] == 'normal' and r['got'] == 'crash'),
            'cause_n': len(ch), 'cause_match': cm, 'cause_acc': round(cm / max(len(ch), 1), 3), 'cause_any': cm2,
            'cause_any_acc': round(cm2 / max(len(ch), 1), 3), 'errors': sum(1 for r in res if r.get('got') == 'error'),
            'not_rover': sum(1 for r in res if r.get('got') not in (None, 'error') and r.get('vehicle') != 'Rover')}


def write(res, tag='dev'):
    s = score(res)
    p = os.path.join(CB, 'rover_results.json')
    hist = []
    if os.path.exists(p):
        try: hist = [h for h in json.load(open(p, encoding='utf-8')).get('history', []) if h.get('tag') != 'dev']
        except Exception: pass
    hist.append({'date': time.strftime('%Y-%m-%d %H:%M'), 'tag': tag, **s})
    json.dump({'score': s, 'history': hist[-20:], 'results': res}, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    # Gerçek Kaza Logları kütüphanesine Rover vakaları (Plane/Copter vakaları korunur)
    cl = os.path.join(ROOT, 'app', 'data', 'crashlib.json')
    try: lib = json.load(open(cl, encoding='utf-8'))
    except Exception: lib = {'cases': []}
    keep = [c for c in lib.get('cases', []) if c.get('vehicle') != 'Rover']
    rv = [{k: r.get(k) for k in ('id', 'title', 'url', 'log_url', 'label', 'cause_hint', 'mb', 'vehicle', 'got', 'got_cause', 'dur', 'created')}
          for r in res if r.get('got') not in (None, 'error') and r.get('vehicle') == 'Rover' and not r.get('exclude')]
    lib['cases'] = keep + rv; lib['score_rover'] = s
    json.dump(lib, open(cl, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    pct = lambda x: f"%{x * 100:.0f}"
    L = ['# ArduRover gerçek log ölçümü', '',
         f"Kaynak: discuss.ardupilot.org Rover/Boat konuları, ArduPilot GitHub issue'ları, açık GitHub depoları ve Zenodo veri setleri · "
         f"Tarih: {hist[-1]['date']} · Ölçülen Rover logu: {s['n']} (kaza {s['n_crash']}, sorunlu {s['n_incident']}, normal {s['n_normal']}); "
         f"okunamayan {s['errors']}, Rover olmayan {s['not_rover']}.", '',
         'Etiketler uzman yanıtları elle okunarak yazıldı (tools_data/crashbench/labels_rover.json). SITL/simülasyon ve tezgâh logları ölçüm dışıdır.', '',
         '| Ölçüt | Değer |', '|---|---|',
         f"| Genel doğruluk (sorunlu ↔ normal) | {pct(s['accuracy'])} |",
         f"| Sorunlu sürüşü yakalama (duyarlılık) | {pct(s['recall'])} ({s['tp']}/{s['tp'] + s['fn']}) |",
         f"| Normal sürüşü doğru tanıma (özgüllük) | {pct(s['specificity'])} ({s['tn']}/{s['tn'] + s['fp']}) |",
         f"| Kaza loglarında yakalama | {s['crash_caught']}/{s['n_crash']} (kesin 'kaza' kararı {s['crash_verdict']}) |",
         f"| Normal logda yanlış 'kaza' kararı | {s['false_crash']} |",
         f"| Kök neden uyumu (ana neden) | {pct(s['cause_acc'])} ({s['cause_match']}/{s['cause_n']}) |",
         f"| Kök neden uyumu (ana veya ikincil) | {pct(s['cause_any_acc'])} ({s['cause_any']}/{s['cause_n']}) |", '',
         '## Ölçüm geçmişi', '', '| Tarih | Etiket | Log | Doğruluk | Duyarlılık | Özgüllük | Kök neden |', '|---|---|---|---|---|---|---|']
    for h in hist[-10:]:
        L.append(f"| {h['date']} | {h['tag']} | {h['n']} | {pct(h['accuracy'])} | {pct(h['recall'])} | {pct(h['specificity'])} | {pct(h['cause_acc'])} |")
    L += ['', '## Log listesi', '', '| Konu | Çerçeve | Etiket | Program | Kök neden (program) | Kök neden (uzman) | Süre |', '|---|---|---|---|---|---|---|']
    for r in sorted((r for r in res if r.get('vehicle') == 'Rover' and not r.get('exclude')), key=lambda r: (r.get('label') or '', r.get('got') or '')):
        mark = '✅' if pos(r) == (r.get('label') in ('crash', 'incident')) else '❌'
        ttl = (r.get('title') or '').replace('|', '/')[:70]
        L.append(f"| [{ttl}]({r.get('url')}) | {r.get('frame') or '-'} | {r.get('label')} | {mark} {r.get('got')} | {r.get('got_cause') or '-'} | "
                 f"{r.get('cause_hint') or '-'} | {r.get('dur') or '-'} sn |")
    os.makedirs(os.path.join(ROOT, 'docs'), exist_ok=True)
    open(os.path.join(ROOT, 'docs', 'rover_test_sonuclari.md'), 'w', encoding='utf-8').write('\n'.join(L) + '\n')
    print(json.dumps(s, indent=1))
    return s


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'run'
    if cmd == 'run':
        res = analyse()
        json.dump(res, open(os.path.join(BENCH, 'last.json'), 'w'), ensure_ascii=False)
        write(res, 'blind' if '--blind' in sys.argv else os.environ.get('BENCH_TAG', 'dev'))
    elif cmd == 'score':
        res = json.load(open(os.path.join(BENCH, 'last.json')))
        lab = labels()
        for r in res:
            l = lab.get(r['id'])
            if l: r.update(label=l.get('label', r.get('label')), cause_hint=l.get('cause'), cause_alt=l.get('alt') or [], exclude=l.get('exclude', False))
        write(res, os.environ.get('BENCH_TAG', 'dev'))
