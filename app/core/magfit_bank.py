"""Read aggregate held-out MagFit results without accessing flight recordings."""
import json
from dataclasses import dataclass
from functools import lru_cache
from math import isfinite
from pathlib import Path
from types import MappingProxyType

from .paths import res


_GROUP_KEYS = {f'{vehicle}|{family}' for vehicle in ('Plane', 'Copter', 'Rover')
               for family in ('BAT', 'RPM', 'CTUN')}
_GROUP_KEYS.update({'QuadPlane|BAT', 'QuadPlane|CTUN'})


@dataclass(frozen=True)
class BankGroup:
    n: int
    q25: float
    median: float
    q75: float


@dataclass(frozen=True)
class Comparison:
    quartile: int
    n: int
    current: float
    median: float


def parse_bank(document):
    """Return eligible groups. Each distinct log record counts once."""
    groups = {}
    try:
        bank = json.loads(document)
    except (ValueError, RecursionError):
        return groups
    if not isinstance(bank, dict) or type(bank.get('schema')) is not int or bank['schema'] != 1:
        return groups
    if not isinstance(bank.get('groups'), dict):
        return groups
    for key, group in bank['groups'].items():
        if key not in _GROUP_KEYS or not isinstance(group, dict):
            continue
        n = group.get('n')
        if type(n) is not int or n < 20:
            continue
        cuts = [group.get(name) for name in ('q25', 'median', 'q75')]
        if any(type(value) not in (int, float) for value in cuts):
            continue
        try:
            q25, median, q75 = map(float, cuts)
        except OverflowError:
            continue
        if isfinite(q25) and isfinite(q75) and q25 <= median <= q75 <= 1:
            groups[key] = BankGroup(n, q25, median, q75)
    return groups


@lru_cache(maxsize=8)
def _read_version(path, modified_ns, size):
    return MappingProxyType(parse_bank(path.read_text(encoding='utf-8')))


def read_bank(path=None):
    """Reuse parsed data until the local file changes."""
    path = Path(path) if path is not None else Path(res('data', 'magfit_bank.json'))
    try:
        stat = path.stat()
        return _read_version(path, stat.st_mtime_ns, stat.st_size)
    except (OSError, UnicodeError):
        return MappingProxyType({})


def reference_group(vehicle, source, groups):
    family = source.partition('.')[0].partition('[')[0]
    return groups.get(f'{vehicle}|{family}')


def compare_model(vehicle, source, model, groups):
    group = reference_group(vehicle, source, groups)
    if group is None or model is None:
        return None
    before, after = map(float, model[2:4])
    if not (isfinite(before) and isfinite(after) and before > 0 and after >= 0):
        return None
    current = (before - after) / before
    if not isfinite(current):
        return None
    # A value exactly on a boundary belongs to the higher quartile.
    quartile = 1 + sum(current >= cut for cut in (group.q25, group.median, group.q75))
    return Comparison(quartile, group.n, current, group.median)
