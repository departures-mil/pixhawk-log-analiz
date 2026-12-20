from types import SimpleNamespace

import numpy as np

from app.core.loader import LogData, Series
from app.core.pid_health import evaluate


def _analysis(vehicle, modes):
    log = LogData()
    log.vehicle = vehicle
    log.modes = modes
    return SimpleNamespace(vehicle=vehicle, L=log, flights=[(0, 20)], armed=[(0, 20)])


def test_plane_changes_controller_when_entering_qhover():
    a = _analysis('Plane', [(0, 0, '', 0), (5, 5, '', 0), (12, 18, '', 0)])
    a.L.params['Q_ENABLE'] = 1
    t = np.arange(0, 20, .05)
    target = 25 * np.sin(t * 2)
    a.L.msgs['PIDR'] = Series(t=t, Tar=target, Act=target)
    a.L.msgs['PIQR'] = Series(t=t, Tar=target, Act=target + 30, Limit=np.ones(t.shape))
    rows = evaluate(a)
    assert {(row.mode, row.loop.message, row.status) for row in rows} == {
        ('FBWA', 'PIDR', 'consistent'), ('QHOVER', 'PIQR', 'limited'),
    }
    assert rows[0].moment >= 12.6
    assert rows[0].loop.fields == ('PIQR.Tar', 'PIQR.Act')


def test_rover_speed_and_sampling_gap():
    a = _analysis('Rover', [(0, 10, '', 0)])
    t = np.arange(0, 10, .05)
    a.L.msgs['THR'] = Series(t=t, DesSpeed=np.full(t.shape, 2), Speed=np.zeros(t.shape))
    gap_time = np.arange(0, 20, 1.0)
    a.L.msgs['PIDS'] = Series(t=gap_time, Tar=np.ones(gap_time.shape), Act=np.zeros(gap_time.shape))
    rows = evaluate(a)
    assert [(row.loop.message, row.status) for row in rows] == [('THR', 'tracking')]


def test_copter_uses_rate_fallback_and_detects_oscillation():
    a = _analysis('Copter', [(0, 5, '', 0)])
    t = np.arange(0, 20, .05)
    a.L.msgs['RATE'] = Series(t=t, RDes=np.zeros(t.shape), R=20 * np.sin(t * 2 * np.pi * 2))
    rows = evaluate(a)
    assert [(row.loop.fields, row.status) for row in rows] == [(('RATE.RDes', 'RATE.R'), 'oscillation')]

def test_crash_highlights_the_latest_problem_window():
    a = _analysis('Plane', [(0, 5, '', 0)])
    a.flights = [(np.float64(0), np.float64(140))]
    a.verdict = {'kind': 'crash'}
    t = np.arange(0, 140, .05)
    target = 20 * np.sin(t)
    actual = np.where((t < 8) | (t > 130), target + 30, target)
    a.L.msgs['PIDR'] = Series(t=t, Tar=target, Act=actual)
    row, = evaluate(a)
    assert row.status == 'tracking' and row.moment >= 130
