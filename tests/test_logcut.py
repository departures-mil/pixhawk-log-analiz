"""v1.1.18: log kesme (yalnız çalışılacak aralık) ve uçuş bilgileri formunun liste görünümü."""
import numpy as np
import pytest


@pytest.fixture(scope='module')
def two(tmp_path_factory):
    """İki ayrı kurulu dönemi olan log: sentetik uçuşu ikinci bir ARM/DISARM çifti ile çoğalt."""
    from app.core import synth, loader
    p = str(tmp_path_factory.mktemp('lc') / 'n.BIN'); synth.generate(p, 'normal', duration=300.0)
    L = loader.load(p, use_cache=False)
    return L


def test_crop_shifts_time_and_keeps_params(two):
    from app.core import logcut, analysis
    L = two
    C = logcut.crop(L, 100.0, 200.0)
    assert abs(C.duration - 100.0) < 1e-6
    for name, s in C.msgs.items():
        if len(s.get('t', [])):
            assert s['t'].min() >= -1e-9 and s['t'].max() <= 100.0 + 1e-9, name
    assert C.params is L.params
    assert C.t0_us == int(L.t0_us + 100e6)                   # Mission Planner TimeUS eşlemesi korunur
    if L.gps_time0:
        assert abs(C.unix_at(0.0) - L.unix_at(100.0)) < 1e-6   # saat korunur
    assert logcut.is_cut(C) and logcut.restore(C) is L and not logcut.is_cut(L)
    A = analysis.Analysis(C)
    assert A.verdict.get('kind')
    # kesilmiş logda aralık yeniden seçilirse asıl loga göre hesaplanır
    C2 = logcut.crop(C, 10.0, 50.0)
    assert abs(C2.cut['t0'] - 110.0) < 1e-6 and logcut.restore(C2) is L


def test_crop_mode_and_arm_at_start(two):
    from app.core import logcut
    L = two
    C = logcut.crop(L, 150.0, 250.0)
    if L.modes: assert C.modes and C.modes[0][0] == 0.0     # kesim başındaki aktif mod taşınır
    per = logcut._armed_periods(L)
    if any(a < 150 < b for a, b in per): assert C.arm and C.arm[0] == (0.0, True)


def test_records_and_range(two):
    from app.core import logcut
    rs = logcut.records(two)
    assert rs and all(r['t1'] > r['t0'] for r in rs)
    a, b = logcut.record_range(two, rs[0])
    assert 0 <= a < b <= two.duration


def test_flight_form_dropdowns_and_sections(win):
    from app.ui.flightform import FlightInfoDialog, ChoiceBox
    from app.core import flightinfo as FI
    d = FlightInfoDialog(win, {'gps': 'Here 3', 'autopilot': 'Benim kartım', 'crashed': 'no', 'power': 'electric', 'cells': '7'}, {'gps': 'log'})
    kinds = {q: k for q, (k, w) in d.w.items()}
    assert kinds['gps'] == 'combo' and kinds['autopilot'] == 'combo' and kinds['airframe'] == 'combo' and kinds['pilot'] == 'line'
    v = d.values()
    assert v['gps'] == 'Here 3' and v['autopilot'] == 'Benim kartım' and v['crashed'] == 'no' and v['cells'] == '7'
    ap = d.w['autopilot'][1]
    assert isinstance(ap, ChoiceBox) and ap.isEditable()
    heads = [ap.model().item(i).text() for i in range(ap.count()) if not ap.model().item(i).isEnabled()]
    assert 'CUAV' in heads and len(heads) >= 6                            # gruplu açılır liste
    af = d.w['airframe'][1]; assert not af.isEditable()
    i = af.findData('quadplane'); af.setCurrentIndex(i); assert d.values()['airframe'] == 'quadplane'
    af.setCurrentIndex(0); assert 'airframe' not in d.values()            # '—' seçimi kaldırır
    ap.setEditText('cube orange+'); assert d.values()['autopilot'] == 'Cube Orange+'   # büyük/küçük harf duyarsız eşleşme
    # bölümler ve koşullu sorular
    assert set(d.secs) == {'event', 'power', 'frame', 'crew'}
    assert not d.rows['gas_cc'][1].isVisibleTo(d)
    pw = d.w['power'][1]; pw.setCurrentIndex(pw.findData('gas'))
    assert d.rows['gas_cc'][1].isVisibleTo(d) and not d.rows['cells'][1].isVisibleTo(d)
    assert d.rows['gps'][2].text() == '🔎'
    d.secs['power'].set_open(False); assert not d.secs['power'].body.isVisibleTo(d)
    d._toggle_all(); assert not any(s.is_open() for s in d.secs.values())
    d._toggle_all(); assert all(s.is_open() for s in d.secs.values())
    d.secs['crew'].set_open(False); d.reject()
    assert FI.conf(win.settings)['closed'] == ['crew']                     # katlama durumu hatırlanır
    d.deleteLater()


def test_flight_form_rtl_and_added_options(win, monkeypatch):
    from app.ui import i18n
    from app.ui.flightform import FlightInfoDialog
    from app.core import flightinfo as FI
    old = dict(win.settings.get('fi') or {})
    win.settings['fi'] = {**FI.conf(win.settings), 'add': {'autopilot': ['Benim FC']}, 'off': ['pilot'], 'closed': []}
    g = FI.grouped('autopilot', win.settings, 'ar')
    assert g[-1][1] == [('Benim FC', 'Benim FC')] and g[-1][0] == FI.ADDED_G[2]
    monkeypatch.setattr(i18n, 'lang', lambda: 'ar'); import app.ui.flightform as ff; monkeypatch.setattr(ff, 'lang', lambda: 'ar')
    d = FlightInfoDialog(win, {'autopilot': 'Benim FC'}, {})
    assert d.layoutDirection().name == 'RightToLeft' and 'pilot' not in d.w and d.values()['autopilot'] == 'Benim FC'
    assert d.secs['event'].head.text().endswith('الحادثة')
    d.reject(); d.deleteLater(); win.settings['fi'] = old


def test_window_cut_and_restore(win, two, monkeypatch, qapp):
    import time
    from app.core import analysis, logcut
    from app.ui import logcut_dlg
    win.A = analysis.Analysis(two); win.uid = 'test-uid'
    for p in win.pages.values():
        try: p.on_analysis(win.A)
        except Exception: pass

    class Fake:
        def __init__(self, *a, **k):
            class R:
                def isChecked(self): return True
            self.rem = R(); self.result_range = Fake.rng
        def exec(self): return True
    monkeypatch.setattr(logcut_dlg, 'LogCutDialog', Fake)

    def wait(cond):
        t0 = time.time()
        while not cond() and time.time() - t0 < 60: qapp.processEvents(); time.sleep(0.05)
        assert cond()
    Fake.rng = (60.0, 160.0); win.cut_log()
    wait(lambda: logcut.is_cut(win.A.L))
    assert abs(win.A.L.duration - 100) < 1e-6 and win.settings['log_cuts']['test-uid'] == [60.0, 160.0]
    assert win.pages['analysis'].cutbar.isVisibleTo(win.pages['analysis'])
    win.restore_log()
    wait(lambda: not logcut.is_cut(win.A.L))
    assert 'test-uid' not in win.settings['log_cuts'] and not win.pages['analysis'].cutbar.isVisibleTo(win.pages['analysis'])
