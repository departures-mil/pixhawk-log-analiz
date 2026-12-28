"""Compass selection reported by the primary EKF lane."""
import numpy as np


def active_compass(log):
    """Match the primary EKF lane to its last reported compass selection."""
    primary = log.s('XKF4')
    if not primary.has('PI'):
        return None
    lanes = {}
    for lane in np.unique(primary['PI'][np.isfinite(primary['PI'])]):
        series = log.s(f'XKFS[{int(lane)}]')
        if series.has('MI'):
            lanes[lane] = series
    if not lanes:
        return None
    times = np.unique(np.concatenate([primary.t] + [series.t for series in lanes.values()]))
    index = np.searchsorted(primary.t, times, side='right') - 1
    selected = np.full(times.size, np.nan)
    for lane, series in lanes.items():
        sample = np.searchsorted(series.t, times, side='right') - 1
        mask = (index >= 0) & (primary['PI'][index] == lane) & (sample >= 0)
        selected[mask] = series['MI'][sample[mask]]
    selected[selected < 0] = np.nan
    if np.isfinite(selected).any():
        return times, selected
