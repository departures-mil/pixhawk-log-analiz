"""Screen recorded controller tracking by operating mode and axis."""
from dataclasses import dataclass
import math

import numpy as np

from .knowledge import mode_name


@dataclass(frozen=True)
class Loop:
    axis: str
    message: str
    target: str
    actual: str
    gains: str
    floor: float

    @property
    def fields(self):
        return tuple(f'{self.message}.{field}' for field in (self.target, self.actual))


@dataclass(frozen=True)
class Finding:
    loop: Loop
    mode: str
    status: str
    start: float
    end: float
    moment: float
    fraction: float
    samples: int


AXES = ('roll', 'pitch', 'yaw')
QT_MODES = {'QSTABILIZE', 'QHOVER', 'QLOITER', 'QLAND', 'QRTL', 'QAUTOTUNE', 'QACRO'}
SUB_MODES = {0: 'STABILIZE', 1: 'ACRO', 2: 'ALT_HOLD', 3: 'AUTO', 4: 'GUIDED', 7: 'CIRCLE', 9: 'SURFACE', 16: 'POSHOLD', 19: 'MANUAL'}


def mode_windows(analysis):
    seen = {}
    for when, number, name, _ in analysis.L.modes:
        if math.isfinite(when):
            default = SUB_MODES.get(number, f'MODE{number}') if analysis.vehicle == 'Sub' else mode_name(analysis.vehicle, number)
            seen[when] = (name or default).upper().replace(' ', '_')
    modes = []
    for when, mode in sorted(seen.items()):
        if not modes or modes[-1][1] != mode:
            modes.append((when, mode))
    for i, (when, mode) in enumerate(modes):
        if mode in {'MANUAL', 'HOLD', 'TRAINING', 'INITIALISING', 'INITIALIZING', 'LOITER_ALT_QLAND',
                    'AUTOTUNE', 'QAUTOTUNE', 'SYSTEMID'} or mode.startswith('MODE'):
            continue
        following = modes[i + 1][0] if i + 1 < len(modes) else math.inf
        for start, end in (analysis.armed if analysis.vehicle == 'Sub' else analysis.flights):
            left, right = max(start, when + .6), min(end, following)
            if right - left >= 2:
                yield mode, left, right


def loops(vehicle, mode, is_quadplane=False):
    if vehicle in ('Rover', 'Boat'):
        return ((Loop('steer', 'PIDS', 'Tar', 'Act', 'ATC_STR_RAT_', .12),),
                (Loop('speed', 'THR', 'DesSpeed', 'Speed', 'ATC_SPEED_', .25),))
    if vehicle not in ('Plane', 'Copter', 'Sub'):
        return ()
    families = []
    if vehicle == 'Plane' and mode not in QT_MODES:
        families.append(tuple((Loop(axis, 'PID' + letter, 'Tar', 'Act', gain, 3),)
                              for axis, letter, gain in zip(AXES, 'RPY', ('RLL_RATE_', 'PTCH_RATE_', 'YAW_RATE_'))))
    if vehicle != 'Plane' or mode in QT_MODES or (is_quadplane and mode in {'AUTO', 'GUIDED', 'RTL'}):
        quad = vehicle == 'Plane'
        prefix = 'Q_A_RAT_' if quad else 'ATC_RAT_'
        families.append(tuple((Loop(('vtol_' if quad else '') + axis, ('PIQ' if quad else 'PID') + letter,
                                    'Tar', 'Act', prefix + gain, .08),
                               Loop(('vtol_' if quad else '') + axis, 'RATE', letter + 'Des', letter, prefix + gain, 4))
                              for axis, letter, gain in zip(AXES, 'RPY', ('RLL_', 'PIT_', 'YAW_'))))
    return tuple(choices for family in families for choices in family)


def _windows(series, loop, left, right):
    times = series['t']
    lo, hi = np.searchsorted(times, (left, right))
    # Use only the part of the log covered by both the controller and the operating mode.
    start = lo
    while start < hi:
        stop = min(hi, int(np.searchsorted(times, times[start] + 4)))
        selection = slice(start, stop)
        start = stop
        t, target, actual = (series[field][selection] for field in ('t', loop.target, loop.actual))
        good = np.isfinite(t) & np.isfinite(target) & np.isfinite(actual)
        t, target, actual = t[good], target[good], actual[good]
        if len(t) < 8 or t[-1] - t[0] < 1.5 or np.max(np.diff(t)) > 0.6:
            continue
        limited = np.zeros(len(t), dtype=bool)
        if 'Flags' in series:
            flags = series['Flags'][selection][good]
            valid = np.isfinite(flags)
            limited[valid] = (flags[valid].astype(np.int64) & 3) != 0
        elif 'Limit' in series:
            limited = series['Limit'][selection][good] == 1
        yield t, target, actual, limited


def _classify(loop, mode, data):
    t, target, actual, limited = data
    error = actual - target
    magnitude = np.abs(error)
    scale = float(np.percentile(np.abs(target), 85))
    demand = float(np.percentile(target, 95) - np.percentile(target, 5))
    tolerance = max(loop.floor, .25 * scale, .18 * demand)
    high = magnitude > tolerance
    duration = float(t[-1] - t[0])
    weights = np.diff(t) / duration

    def share(mask):
        return float(np.sum(weights * (mask[:-1] & mask[1:])))

    mismatch = share(high)
    saturation = share(high & limited)
    strong = error[high]
    if saturation >= .25:
        status, fraction = 'limited', saturation
        closest = np.argmax(np.where(high & limited, magnitude, -1))
    elif demand < tolerance and mismatch >= .30 and np.count_nonzero(np.diff(np.sign(strong))) >= 4:
        status, fraction, closest = 'oscillation', mismatch, int(np.argmax(magnitude))
    elif mismatch >= .40:
        status, fraction, closest = 'tracking', mismatch, int(np.argmax(magnitude))
    elif demand >= loop.floor * 2 and mismatch < .20:
        status, fraction, closest = 'consistent', mismatch, 0
    else:
        status, fraction, closest = 'insufficient', mismatch, 0
    return Finding(loop, mode, status, float(t[0]), float(t[-1]), float(t[closest]), fraction, len(t))


PRIORITY = {'limited': 4, 'oscillation': 3, 'tracking': 2, 'consistent': 1, 'insufficient': 0}


def evaluate(analysis):
    """Return a representative recorded window for each mode and loop."""
    best = {}
    quad = analysis.L.params.get('Q_ENABLE', 0) > 0
    verdict = getattr(analysis, 'verdict', {})
    event_end = max((end for _, end in analysis.flights), default=0) if verdict.get('kind') == 'crash' else 0

    def rank(row):
        severity = PRIORITY[row.status]
        near_end = severity >= 2 and bool(event_end) and event_end - 60 <= row.moment <= event_end
        return near_end, severity, -row.fraction if row.status == 'consistent' else row.fraction

    for mode, left, right in mode_windows(analysis):
        for candidates in loops(analysis.vehicle, mode, quad):
            for loop in candidates:
                series = analysis.L.s(loop.message)
                if not all(field in series for field in ('t', loop.target, loop.actual)):
                    continue
                found = False
                for data in _windows(series, loop, left, right):
                    found = True
                    row = _classify(loop, mode, data)
                    key = (mode, loop.axis)
                    weight = rank(row)
                    if key not in best or weight > best[key][0]:
                        best[key] = weight, row
                if found:
                    break
    return [row for _, row in sorted(best.values(), key=lambda item: (not item[0][0], -item[0][1], item[1].moment))]
