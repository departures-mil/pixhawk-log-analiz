"""Read-only flight sequence shown in the log timeline."""
import re

import numpy as np

from . import logbrowse


MOTOR_TEST = re.compile(r'^motor\s*test:\s*(?:started|starting|running)\b', re.I)
MOTOR_TEST_ACK = 'MAV_CMD_DO_MOTOR_TEST: MAV_RESULT_ACCEPTED'

ALTITUDE = 'POS.RelHomeAlt|QTUN.Alt|BARO.Alt|GPS.Alt'
SPEED = 'GPS.Spd'
AIRSPEED = 'ARSP.Airspeed|CTUN.Aspd|CTUN.As'
POWER = ('RCOU@motor', 'RCOU@thr', 'ESC.RPM|RPM.RPM1', 'CTUN.ThO|QTUN.ThO')

CHART_FIELDS = {
    'arm': (('ARM.ArmState',), POWER),
    'disarm': (('ARM.ArmState',), POWER),
    'motor': (POWER[:3], ('BAT.Curr', 'RCIN@thr')),
    'takeoff': ((ALTITUDE, 'ATT.Pitch'), (SPEED, AIRSPEED, 'CTUN.ThO|QTUN.ThO')),
    'flight': ((ALTITUDE,), (SPEED, AIRSPEED)),
    'landing': ((ALTITUDE, 'ATT.Pitch'), (SPEED, AIRSPEED, 'CTUN.ThO|QTUN.ThO')),
    'flight_end': ((ALTITUDE, 'ATT.Pitch'), (SPEED, AIRSPEED)),
}

PARAM_FIELDS = {
    'arm': ('ARMING_CHECK', 'ARMING_REQUIRE', 'LOG_DISARMED'),
    'disarm': ('ARMING_REQUIRE', 'DISARM_DELAY', 'LAND_DISARMDELAY'),
    'motor': ('LOG_DISARMED', 'FRAME_CLASS', 'Q_FRAME_CLASS'),
    'takeoff': ('TKOFF_THR_MINSPD', 'TKOFF_THR_MINACC', 'TKOFF_ROTATE_SPD', 'PILOT_TKOFF_ALT'),
    'flight': ('AIRSPEED_MIN', 'AIRSPEED_CRUISE', 'ARSPD_FBW_MIN', 'ARSPD_TYPE', 'Q_ENABLE'),
    'landing': ('LAND_FLARE_ALT', 'LAND_FLARE_SEC', 'LAND_SPEED', 'Q_LAND_FINAL_ALT', 'Q_LAND_FINAL_SPD'),
    'flight_end': ('LOG_DISARMED',),
}


def arm_states(L):
    if L.arm:
        return sorted(L.arm)
    events = sorted((t, event == 10) for t, event in L.events if event in (10, 11))
    if events:
        return events
    stats = L.s('STAT')
    states = []
    if stats.has('Armed'):
        for t, value in zip(stats.t, stats['Armed']):
            if np.isfinite(value) and (not states or states[-1][1] != (value > 0.5)):
                states.append((float(t), value > 0.5))
    return states


def _landing_estimate(A, start, end):
    """Require recorded ground-level altitude and low GPS speed after the airborne segment."""
    track, gps = A.track, A.L.s('GPS')
    if track is None or not gps.has('Spd') or not gps.has('Status'):
        return False
    t, rel = track['t'], track['rel']
    before = rel[(t >= start) & (t < end - 1) & np.isfinite(rel)]
    after = rel[(t >= end) & (t <= end + 10) & np.isfinite(rel)]
    slow = gps['Spd'][(gps.t >= end) & (gps.t <= end + 10) & (gps['Status'] >= 3) & np.isfinite(gps['Spd'])]
    return (len(before) >= 3 and np.max(before) > 6 and len(after) >= 3 and
            np.median(np.abs(after)) < 3 and len(slow) >= 3 and np.median(slow) < 3)


def _takeoff_estimate(A, start, end):
    altitude = A.L.s('POS')
    if not altitude.has('RelHomeAlt'):
        return start, ''
    times = altitude.t
    values = altitude['RelHomeAlt']
    search = np.flatnonzero((times >= start) & (times <= min(end, start + 18)) & np.isfinite(values))
    if len(search) < 5:
        return start, ''
    initial = np.median(values[search[(times[search] - times[search[0]]) <= 0.7]])
    # Don't infer a new takeoff if the log segment already begins well above home.
    if abs(initial) > 3:
        return None, ''
    for i in search[values[search] >= initial + 1.5]:
        later = (times >= times[i] + 1) & (times <= times[i] + 3)
        if np.count_nonzero(later) >= 3 and np.nanmedian(values[later]) >= initial + 3:
            return float(times[i]), 'POS.RelHomeAlt'
    return None, ''


def sequence(A):
    L = A.L
    rows = [
        dict(kind='arm' if armed else 'disarm', start=t, end=t, evidence='record',
             source='HEARTBEAT.base_mode' if L.kind == 'tlog' else
             ('ARM.ArmState' if L.arm else 'EV.Id' if any(e in (10, 11) for _, e in L.events) else 'STAT.Armed'))
        for t, armed in arm_states(L)
    ]
    flights = sorted(A.flights) if A.vehicle not in ('Rover', 'Sub') else []
    start = flights[0][0] if flights else float('inf')
    first_test = min(((t, msg) for t, msg in L.texts if t < start and
                      (msg == MOTOR_TEST_ACK or MOTOR_TEST.match(msg.strip()))), default=None)
    if first_test:
        t, msg = first_test
        rows.append(dict(kind='motor', start=t, end=t, evidence='record', source=msg))

    for index, (a, b) in enumerate(flights):
        launch = next((t for t, event in L.events if event == 28 and a - 3 <= t <= a + 3), None)
        touch = next((t for t, event in L.events if event == 18 and b - 5 <= t <= b + 5), None)
        estimated, source = _takeoff_estimate(A, a, b) if launch is None else (launch, 'EV.Id=28')
        if estimated is not None:
            rows.append(dict(kind='takeoff', start=estimated, end=estimated,
                             evidence='estimate' if launch is None else 'record', source=source))
        rows.append(dict(kind='flight', start=a, end=b, evidence='estimate', source=''))
        if touch is not None:
            rows.append(dict(kind='landing', start=touch, end=touch, evidence='record', source='EV.Id=18'))
        elif (index < len(flights) - 1 or A.verdict.get('kind') not in ('crash', 'incident')) and _landing_estimate(A, a, b):
            rows.append(dict(kind='landing', start=b, end=b, evidence='estimate', source='GPS.Spd + altitude'))
        else:
            rows.append(dict(kind='flight_end', start=b, end=b, evidence='estimate', source=''))
    for kind in ('arm', 'motor', 'takeoff', 'flight', 'landing'):
        if not any(row['kind'] == kind for row in rows):
            rows.append(dict(kind=kind, start=None, end=None, evidence='missing', source=''))
    return sorted(rows, key=lambda row: float('inf') if row['start'] is None else row['start'])


def graph_fields(A, kind):
    left, right = CHART_FIELDS[kind]
    return logbrowse.preset_sel(A, {'L': left, 'R': right})


def parameters(A, kind):
    P = A.L.params
    keys = list(PARAM_FIELDS[kind])
    if kind in ('arm', 'disarm', 'motor'):
        for ch in logbrowse.resolve(A, 'RCOU@motor') + logbrowse.resolve(A, 'RCOU@thr'):
            keys.append(f'SERVO{ch.rsplit("C", 1)[1]}_FUNCTION')
    return [(key, P[key]) for key in dict.fromkeys(keys) if key in P]
