import numpy as np
import pytest
from PySide6.QtWidgets import QApplication

from app.core import magfit as mf
from app.core.loader import LogData, Series
from app.ui.magfit import MagFitPage, propulsion_description


@pytest.fixture
def log():
    log = LogData()
    t = np.arange(900) / 10
    log.duration = t[-1]
    ones = np.ones_like(t)
    log.msgs['GPS'] = Series(t=t, Lat=40*ones, Lng=30*ones, Status=3*ones)
    log.msgs['ATT'] = Series(t=t, Roll=0*ones, Pitch=0*ones, Yaw=t*30 % 360)
    field, _ = mf.reference(log, t)
    current = 15 + 8*np.sin(t)
    log.msgs['BAT'] = Series(t=t, Curr=current)
    log.msgs['MAG'] = Series(t=t, **dict(zip(('MagX', 'MagY', 'MagZ'),
                                            (field + current[:, None]*[1, -2, 3]).T)))
    return log


def calculate(log, **kwargs):
    return mf.analyze_propulsion(log, 'MAG', mf.AUTO_SOURCE, 0, 90, **kwargs)


def test_auto_does_not_identify_power_from_battery_rpm_or_q_mode(log):
    t = log.s('MAG').t
    log.msgs['RPM'] = Series(t=t, rpm1=2500 + 300*np.sin(t))
    log.params['Q_ENABLE'] = 1
    assert calculate(log, info={'power': 'electric'})['system'] == 'unknown'
    assert calculate(log, info={'power': 'electric', 'power_confirmed': 'electric'})['system'] == 'electric'


def test_auto_checks_legacy_current_and_distinct_indexed_esc(log):
    t = log.s('MAG').t
    log.msgs['BAT[0]'] = log.msgs['BAT']
    log.msgs['BAT']['Curr'] = np.full_like(t, 15)
    log.msgs['CURR[1]'] = Series(t=t, Curr=15 + 8*np.sin(t))
    log.msgs['ESC'] = Series(t=t, RPM=np.full_like(t, 2000))
    log.msgs['ESC[1]'] = Series(t=t, RPM=np.full_like(t, 2200), Curr=np.full_like(t, 3))

    data = calculate(log)
    assert data['measured_sources'] == ['BAT[0].Curr', 'CURR[1].Curr', 'ESC[1].RPM',
                                        'ESC[1].Curr', 'ESC.RPM']
    assert data['observation']['source'] == 'CURR[1].Curr'
    assert mf.fit_supported(data['observation'])
    assert not data['motor_assessed']


def test_alias_mapping_preserves_hybrid_conflict(log):
    t = log.s('MAG').t
    log.msgs['RPM[0]'] = log.msgs['RPM'] = Series(t=t, rpm1=2500 + 300*np.sin(t))
    data = calculate(log, system='hybrid',
                     mappings={'lift_rpm': 'RPM.rpm1', 'pusher_rpm': 'RPM[0].rpm1'})
    assert not any(branch['fits'] for branch in data['evidence'])
    assert 'Aynı RPM kanalı iki kola eşlendi' in ' '.join(data['unassigned'])


def test_no_source_overlap_can_find_measured_evidence_in_original(log):
    t = log.s('MAG').t
    log.msgs['BAT'] = Series(t=t[300:], Curr=15 + 8*np.sin(t[300:]))
    data = mf.analyze_propulsion(log, 'MAG', mf.AUTO_SOURCE, 0, 20)
    assert data['observation']['motor_fit_blocker'] == 'missing_input'
    assert np.isnan(data['x']).all()
    assert data['model'] is None
    assert mf.fit_supported(data['full_recording']['observation'])


def test_vtol_mode_prevents_petrol_only_inference_when_configuration_is_incomplete(log):
    log.params['ICE_ENABLE'] = 1
    log.modes = [(5, 18, '', 0)]
    assert calculate(log)['system'] == 'unknown'


def test_electric_current_full_recording_can_compare(log):
    data = calculate(log, system='electric', mappings={'lift_current': 'BAT.Curr'})
    fit, = data['evidence'][0]['fits']
    assert fit['model'] is not None
    assert fit['bank_comparison'] is not None
    log.cut = {'full': None}
    fit, = calculate(log, system='electric', mappings={'lift_current': 'BAT.Curr'})['evidence'][0]['fits']
    assert fit['bank_comparison'] is None


def test_petrol_current_is_context_only_and_throttle_is_command(log):
    t = log.s('MAG').t
    log.params.update(ICE_ENABLE=1, Q_ENABLE=0)
    log.msgs['CTUN'] = Series(t=t, ThO=0.5 + 0.4*np.sin(t))
    data = calculate(log)
    assert data['system'] == 'gas'
    assert data['source'] == 'CTUN.ThO'
    assert 'gaz komutudur' in ' '.join(propulsion_description(data)[0])
    data = mf.analyze_propulsion(log, 'MAG', 'BAT.Curr', 0, 90)
    assert data['source'] == 'BAT.Curr'
    assert data['model'] is None
    assert data['evidence'][0]['fits'] == []
    assert 'yardımcı elektrik' in ' '.join(data['unassigned'])


@pytest.mark.parametrize('lift,pusher', [(True, True), (True, False), (False, True), (False, False)])
def test_hybrid_branches_and_active_intervals(log, lift, pusher):
    t = log.s('MAG').t
    log.params.update(ICE_ENABLE=1, Q_ENABLE=1, ICE_RPM_CHAN=2, ICE_RPM_THRESH=1000,
                      SERVO5_FUNCTION=33)
    # RPM1 is unrelated. Its variation must not cause it to be assigned.
    log.msgs['RPM'] = Series(t=t, rpm1=5000 + 200*np.sin(t))
    if pusher:
        log.msgs['RPM']['rpm2'] = np.where(t >= 35, 2500 + 300*np.sin(t), 600)
    if lift:
        log.msgs['ESC[4]'] = Series(t=t, RPM=np.where((t >= 10) & (t < 60), 1000 + 300*np.sin(t), 0))
    data = calculate(log, mappings={'lift_current': 'BAT.Curr'} if lift else {})
    assert data['system'] == 'hybrid'
    electrical, combustion = data['evidence']
    assert [fit['source'] for fit in electrical['fits']] == (['BAT.Curr', 'ESC[4].RPM'] if lift else [])
    assert [fit['source'] for fit in combustion['fits']] == (['RPM.rpm2'] if pusher else [])
    if lift:
        assert electrical['periods'] == [(10, 59.9)]
        assert np.isfinite(electrical['fits'][0]['x']).sum() == 500
    if pusher:
        assert combustion['periods'] == [(35, 89.9)]
    assert all(fit['bank_comparison'] is None for branch in data['evidence'] for fit in branch['fits'])


def test_normal_tab_accepts_manual_mapping_offscreen(log, monkeypatch):
    monkeypatch.setenv('QT_QPA_PLATFORM', 'offscreen')
    app = QApplication.instance() or QApplication([])
    t = log.s('MAG').t
    log.path = 'mixed.bin'
    log.msgs['RPM'] = Series(t=t, rpm1=2500 + 300*np.sin(t), rpm2=1200 + 200*np.sin(t))
    page = MagFitPage()
    monkeypatch.setattr('app.ui.magfit.run_bg', lambda fn, on_done, **_: on_done(fn()))
    try:
        page.bind(log)
        assert 'Belirlenemedi' in page.summary.text()
        page.system.setCurrentIndex(page.system.findData('electric'))
        page.mappings['lift_current'].setCurrentIndex(page.mappings['lift_current'].findData('BAT.Curr'))
        page.refresh()
        assert 'Elektrik devresi akımı' in page.summary.text()
        page.system.setCurrentIndex(page.system.findData('gas'))
        page.refresh()
        assert 'yardımcı elektrik devresi' in page.summary.text()
        assert 'Elektrik devresi akımı' not in page.summary.text()
        page.system.setCurrentIndex(page.system.findData('hybrid'))
        for role, source in [('pusher_rpm', 'RPM.rpm1'), ('lift_rpm', 'RPM.rpm1')]:
            control = page.mappings[role]
            control.setCurrentIndex(control.findData(source))
        page.refresh()
        assert 'Aynı RPM kanalı iki kola eşlendi' in page.summary.text()
        page.mappings['lift_rpm'].setCurrentIndex(page.mappings['lift_rpm'].findData('RPM.rpm2'))
        page.mappings['lift_current'].setCurrentIndex(page.mappings['lift_current'].findData('BAT.Curr'))
        page.refresh()
        summary = page.summary.text()
        for phrase in ('Elektrikli kaldırma', 'Benzinli itici', 'RPM.rpm1', 'RPM.rpm2', 'BAT.Curr'):
            assert phrase in summary
        assert len(page.canvas.figure.axes) == 4
        page.bind(log)
        assert page.system.currentData() == 'hybrid'
        assert page.mappings['lift_rpm'].currentData() == 'RPM.rpm2'
    finally:
        page.close()
        app.processEvents()
