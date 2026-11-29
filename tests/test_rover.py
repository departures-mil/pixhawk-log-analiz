"""v1.1.24 ArduRover desteği: araç tanıma, sürüş bölümleri, kaza/çarpma/devrilme/ters direksiyon teşhisi, metinler (3 dil), grafikler,
uzman dersleri, soru bankası, Log Gezgini görünümleri, motor bankası ve eğitim kitabı bölümü."""
import pytest


@pytest.fixture(scope='module')
def rv(tmp_path_factory):
    from app.core import synth_rover, loader, analysis
    d = tmp_path_factory.mktemp('rv'); out = {}
    for sc in synth_rover.SCENARIOS:
        p = str(d / f'{sc}.BIN'); synth_rover.generate(p, sc)
        out[sc] = analysis.Analysis(loader.load(p, use_cache=False))
    return out


def test_vehicle_and_frame(rv):
    from app.core import rover
    A = rv['normal']
    assert A.vehicle == 'Rover' and rover.frame(A.L) == 'ackermann'
    assert A.flights and A.phases
    assert {'steering', 'speed', 'nav'} <= set(A.health)
    assert 'airspeed' not in A.health


def test_verdicts(rv):
    assert rv['normal'].verdict['kind'] == 'normal'
    c = rv['collision']; assert c.verdict['kind'] == 'crash' and c.root['cause'] == 'stuck'
    assert {'rv_crashchk', 'rv_collision'} <= {e['k'] for e in c.verdict['evidence']}
    r = rv['rollover']; assert r.verdict['kind'] == 'crash' and r.root['cause'] == 'control'
    assert 'rv_rollover' in {e['k'] for e in r.verdict['evidence']}
    x = rv['reversed']; assert x.verdict['kind'] in ('incident', 'crash') and x.root['cause'] == 'setup'
    assert x.rv.get('steer_rev')
    # araç hiç hareket etmedi ama kuruluyken pilot gaz verdi ve çıkış yok → 'hareket yok' değil kurulum sorunu
    n = rv['nooutput']; assert not n.flights and n.verdict['kind'] == 'incident' and n.verdict['severity'] == 'serious'
    assert 'rv_nf_no_output' in {e['k'] for e in n.verdict['evidence']} and n.root['cause'] == 'setup'


def test_texts_three_languages(rv):
    from app.core import texts, report
    A = rv['collision']
    texts.set_vehicle('Rover')
    try:
        for lg in ('tr', 'en', 'ar'):
            for k in ('cause_stuck', 'why_stuck', 'prevent_stuck', 'cause_setup', 'cause_steering', 'cause_nav', 'dom_steering', 'dom_speed', 'v_crash'):
                assert texts.T(k, lg) and texts.T(k, lg) != k
        assert 'uçuş' not in texts.T('v_normal', 'tr').lower()
    finally:
        texts.set_vehicle('')
    for lg in ('tr', 'ar'):
        d = report.ReportData(A, lg)
        assert d is not None


def test_rover_charts(rv):
    from app.core import charts_rover, charts
    A = rv['normal']
    for key, fn in charts_rover.ALL:
        assert fn(A, 'tr') is not None, key
    assert charts_rover.chart_steer(_plane(), 'tr') is None


def _plane():
    class P: vehicle = 'Plane'
    return P()


def test_pilot_metrics(rv):
    p = rv['normal'].pilot
    assert p and 'landing' not in p['scores'] and {'throttle', 'nav'} <= set(p['scores'])


def test_expert_and_questions(rv):
    from app.core import expert as EX, qbank as QB, texts
    rvk = [k for k in EX.L if EX.veh(k) == 'Rover']
    assert len(rvk) >= 16 and len(EX.golden('ar', 'Rover')) == 10
    texts.set_vehicle('Rover')
    try:
        for c in ('setup', 'steering', 'nav', 'stuck', 'compass', 'power', 'control'):
            ks = EX.for_cause(c); assert ks and all(EX.veh(k) == 'Rover' for k in ks), c
    finally:
        texts.set_vehicle('')
    assert all(not EX.veh(k) for k in EX.for_cause('compass'))
    q = [x for x in QB.builtin() if x['topic'] == 'rover']
    assert len(q) >= 90 and all(QB.validate(x) is None for x in q)
    assert len({x['id'] for x in q}) == len(q)


def test_logbrowser_presets(rv):
    from app.core import logbrowse
    A = rv['collision']
    ids = [p['id'] for p in logbrowse.presets(A)]
    assert ids[0] == 'overview' and 'rv_steer' in ids and 'stall' not in ids
    st = logbrowse.expert_steps(A, 'ar')
    assert st and any(s['preset'] == 'rv_speed' for s in st)
    assert 'stuck' in logbrowse.practice_causes(A)


def test_practice_and_lessons(rv):
    from app.core import practice, lessons, texts
    A = rv['collision']; texts.set_vehicle('Rover')
    try:
        qs = practice.generate(A, 'tr', n=20, seed=3)
        assert qs and not any('irtifa' in q['q'] for q in qs)
        ls = lessons.build(A, 'tr')
        assert ls and not any(s['title'] in ('Kalkış', 'İniş', 'En yüksek irtifa') for s in ls)
    finally:
        texts.set_vehicle('')


def test_motor_bank_rover():
    import os
    from app.core import motororder as MO
    ids = {f['id']: f for f in MO.bank()['frames']}
    for k in ('rv_ackermann', 'rv_skid', 'rv_boat_twin', 'rv_sail', 'rv_omni3', 'rv_balance'):
        assert k in ids and os.path.exists(MO.image(k)), k
    f = MO.find_for_params({'FRAME_CLASS': 2, 'SERVO1_FUNCTION': 73, 'SERVO3_FUNCTION': 74}, 'Rover')
    assert f and (f.get('id') if isinstance(f, dict) else f) == 'rv_boat_twin'


def test_textbook_rover_section(tmp_path):
    from app.core import textbook
    assert 'rover' in textbook.SECTIONS
    p = str(tmp_path / 'tb.pdf'); textbook.build_book(p, 'ar', sections=['rover'])
    import os
    assert os.path.getsize(p) > 20000


def test_ui_pages_accept_rover(win, rv, qapp):
    """Her sayfa Rover analizini hatasız alır; özet, grafikler, Log Gezgini ve uzman sekmesi Rover içeriği gösterir."""
    A = rv['collision']; win.A = A; win.uid = 'rv-test'
    bad = []
    for k, p in win.pages.items():
        try: p.on_analysis(A)
        except Exception as e: bad.append((k, repr(e)))
    assert not bad, bad
    win.titlebar.set_log(A)
    for k in ('analysis', 'logbrowser', 'crashlib'):
        if k in win.pages: win.goto(k); qapp.processEvents()
    pg = win.pages['crashlib']; i = pg.f_cause.findData('veh:Rover'); assert i >= 0
    pg.tabs.setCurrentIndex(1); pg.f_cause.setCurrentIndex(i); assert pg.ls.count() >= 16
