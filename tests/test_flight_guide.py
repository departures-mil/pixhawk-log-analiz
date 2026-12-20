from pathlib import Path
import struct

import numpy as np
import pytest

from app.core import flight_sequence, flightinfo, loader


def test_flight_form_uses_params_and_explicit_log_details():
    log = loader.LogData()
    log.params.update(Q_ENABLE=1, Q_TILT_ENABLE=1, GPS1_TYPE=9, ARSPD_TYPE=0, ARSPD2_TYPE=2)
    log.board = 'CubeOrangePlus'
    log.texts = [(0, 'GPS1: com.cubepilot.here3+'), (1, 'Propeller size: 19x12'),
                 (2, 'Takeoff weight: 15,2 kg'), (3, 'Crash check disabled'), (4, 'AutoTune: Started')]
    log.msgs['BCL[0]'] = loader.Series({f'V{i}': np.array([3700 if i < 9 else 65535]) for i in range(1, 13)})
    log.msgs['BAT'] = loader.Series(Volt=np.array([27.0]))
    result, source = flightinfo.detect(log)
    assert result == {'autopilot': 'Cube Orange+', 'airframe': 'tiltrotor', 'power': 'electric', 'cells': '8',
                      'airspeed': 'analog', 'gps': 'Here 3+', 'prop': '19×12', 'weight': '15.2', 'purpose': 'tuning'}
    assert source['cells'] == 'log' and source['purpose'] == source['power'] == 'inferred'
    log.texts.append((5, 'Crash: Disarming'))
    assert flightinfo.detect(log)[0]['crashed'] == 'yes'
    result, _ = flightinfo.detect(loader.LogData())
    assert result == {}


def test_tlog_reads_verified_motor_test_and_cell_voltages(tmp_path):
    from pymavlink.dialects.v20 import ardupilotmega as mav

    writer = mav.MAVLink(None, srcSystem=1, srcComponent=1)
    messages = [
        mav.MAVLink_heartbeat_message(1, 3, 0, 0, 4, 3),
        mav.MAVLink_command_ack_message(209, mav.MAV_RESULT_DENIED),
        mav.MAVLink_command_ack_message(209, mav.MAV_RESULT_ACCEPTED),
        mav.MAVLink_battery_status_message(0, 0, 0, 0, [3750] * 6 + [65535] * 4, 0, 0, 0, 90),
        mav.MAVLink_heartbeat_message(1, 3, 128, 0, 4, 3),
    ]
    path = Path(tmp_path) / 'flight.tlog'
    with path.open('wb') as stream:
        for i, message in enumerate(messages):
            stream.write(struct.pack('>Q', 1_700_000_000_000_000 + i * 1_000_000))
            stream.write(message.pack(writer))
    log = loader.load(str(path), use_cache=False)
    assert log.arm == [(0, False), (4, True)]
    assert log.texts == [(2, flight_sequence.MOTOR_TEST_ACK)]
    assert flightinfo.detect(log)[0]['cells'] == '6'


def test_sequence_uses_real_events_and_does_not_invent_landing():
    from types import SimpleNamespace
    from app.core import logbrowse

    log = loader.LogData()
    log.duration = 90
    log.params['ARMING_CHECK'] = 1
    log.events = [(13, 10), (20, 28), (80, 11)]
    log.texts = [(2, 'Motor Test: cancelled'), (5, flight_sequence.MOTOR_TEST_ACK), (33, 'Motor Test: started')]
    analysis = SimpleNamespace(L=log, vehicle='Plane', flights=[(20, 78)], track=None, verdict={})
    rows = flight_sequence.sequence(analysis)
    by_kind = {row['kind']: row for row in rows}
    assert by_kind['motor']['start'] == 5
    assert by_kind['takeoff']['source'] == 'EV.Id=28'
    assert by_kind['flight_end']['start'] == 78 and by_kind['landing']['start'] is None
    assert flight_sequence.parameters(analysis, 'arm') == [('ARMING_CHECK', 1)]
    np.testing.assert_equal(logbrowse.series(log, 'ARM.ArmState'), [[13, 80, 90], [1, 0, 0]])
    log.events.append((78, 18))
    assert any(row['kind'] == 'landing' and row['source'] == 'EV.Id=18' for row in flight_sequence.sequence(analysis))


def test_estimated_takeoff_follows_sustained_altitude_rise():
    from types import SimpleNamespace

    log = loader.LogData()
    times = np.arange(0.0, 30.0, 0.25)
    log.arm = [(5.0, True)]
    log.msgs['POS'] = loader.Series(t=times, RelHomeAlt=np.maximum(0, times - 7.0) * 2)
    analysis = SimpleNamespace(L=log, vehicle='Plane', flights=[(5.0, 25.0)], track=None, verdict={'kind': 'crash'})
    rows = {r['kind']: r for r in flight_sequence.sequence(analysis)}
    assert rows['takeoff']['start'] == 7.75
    assert rows['takeoff']['source'] == 'POS.RelHomeAlt'
    assert rows['landing']['start'] is None


def test_chart_drag_focuses_visible_data_and_restores_extent(qapp):
    from matplotlib.backend_bases import MouseEvent
    from matplotlib.figure import Figure
    from matplotlib.ticker import FuncFormatter
    from app.ui.chartview import ChartView

    fig = Figure()
    ax = fig.add_subplot()
    ax.plot([0, 30, 40, 60], [100, 4, 8, 200])
    ax.set(xlim=(0, 60), ylim=(0, 210))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: str(value)))
    view = ChartView()
    view.set_figure(fig, None)
    view.canvas.draw()
    view.range_btn.click()
    for kind, x in [('button_press_event', 25), ('motion_notify_event', 45), ('button_release_event', 45)]:
        px, py = ax.transData.transform((x, 6))
        MouseEvent(kind, view.canvas, px, py, button=1)._process()
    np.testing.assert_allclose(ax.get_xlim(), (25, 45), atol=0.5)
    assert ax.get_ylim()[1] < 10
    assert not view.range_btn.isChecked()
    view.full_btn.click()
    assert ax.get_xlim() == (0, 60) and ax.get_ylim() == (0, 210)
    view.close()


@pytest.mark.parametrize('automatic', [False, True])
def test_open_log_prefills_dialog_from_current_log(win, monkeypatch, tmp_path, automatic):
    from types import SimpleNamespace
    from app.ui import main_window
    from app.ui.flightform import FlightInfoDialog

    log = loader.LogData()
    log.params['GPS_TYPE'] = 9
    log.texts = [(0, 'Propeller size: 15x5.5')]
    path = tmp_path / 'opened.BIN'
    path.write_bytes(b'fixture')
    settings = flightinfo.conf(win.settings)
    monkeypatch.setitem(win.settings, 'fi', {**settings, 'ask': True})
    monkeypatch.setitem(win.settings, 'fi_last', {'weight': '99', 'gps': 'Here 2'})
    jobs, info = [], []
    def run_bg(job, **callbacks):
        jobs.append((job, callbacks['on_done']))
        return SimpleNamespace()

    def confirm(dialog):
        if automatic:
            assert dialog.values() == {'gps': 'Here 2', 'prop': '15×5.5', 'weight': '99'}
            dialog.b_auto.click()
        assert dialog.rows['gps'][2].text() == '🔎'
        info.append(dialog.values())
        return 1

    monkeypatch.setattr(main_window, 'run_bg', run_bg)
    monkeypatch.setattr(loader, 'load', lambda *_a, **_kw: log)
    monkeypatch.setattr(FlightInfoDialog, 'exec', confirm)
    monkeypatch.setattr(win, '_analyze', lambda _L, _real, _uid, values, *_a: info.append(values))
    if automatic:
        monkeypatch.setattr(win.archive, 'get', lambda _uid: {'info': '{"gps":"Here 2","weight":"99"}'})
    try:
        win.open_log(str(path), archive=False)
        job, loaded = jobs.pop(0)
        loaded(job())
        assert info == [{'gps': 'DroneCAN', 'prop': '15×5.5'}] * 2
    finally:
        win.pages['analysis'].set_busy(False)


def test_clear_all_empties_fields_and_ignores_pending_ai(win, monkeypatch):
    from app.core import ai
    from app.ui import flightform

    callbacks = {}
    monkeypatch.setattr(ai, 'available', lambda _settings: True)
    monkeypatch.setattr(flightform, 'run_bg', lambda _job, **kw: callbacks.update(kw))
    dlg = flightform.FlightInfoDialog(win, {'power': 'gas', 'gas_cc': '28', 'cells': '8', 'notes': 'notes',
                                           'autopilot': 'custom board', 'crashed': 'yes'},
                                     {'power': 'prev', 'cells': 'log', 'notes': 'ai'}, L=loader.LogData())
    dlg.b_ai.click()
    dlg.b_clear.click()
    assert dlg.values() == {}
    assert all(not badge.text() and not badge.toolTip() for _, _, badge in dlg.rows.values())
    assert dlg.secs['event'].count.text() == '0 / 3'
    assert dlg.b_ai.isEnabled()
    callbacks['on_done']({'airframe': 'quadplane', 'power': 'electric'})
    assert dlg.values() == {}
    dlg.done(dlg.DialogCode.Accepted)
    assert dlg.values() == {}
    dlg.deleteLater()


def test_timeline_opens_arm_chart_with_related_parameters(win, monkeypatch):
    from types import SimpleNamespace
    from app.ui import pages_a

    log = loader.LogData()
    log.duration = 50
    log.events = [(10, 10), (40, 11)]
    log.params['ARMING_CHECK'] = 1
    analysis = SimpleNamespace(L=log, vehicle='Plane', flights=[], track=None, verdict={})
    timeline = win.pages['timeline']
    browser = win.pages['logbrowser']
    monkeypatch.setattr(pages_a, 'run_bg', lambda *args, **kwargs: None)
    monkeypatch.setattr(browser, 'on_show', lambda: None)
    monkeypatch.setattr(browser, 'redraw', lambda **kwargs: None)
    monkeypatch.setattr(browser, 'A', analysis)
    timeline.flight_guide.set_analysis(analysis)
    timeline.flight_guide.table.selectRow(0)
    assert 'ARMING_CHECK=1' in timeline.flight_guide.detail.text()
    timeline.flight_guide.graph.click()
    assert win.keys[win.currentRow()] == 'logbrowser'
    assert browser.sel == [{'key': 'ARM.ArmState', 'side': 'L'}]
    assert browser._keep_x == (2, 18)
    win.goto('analysis')
