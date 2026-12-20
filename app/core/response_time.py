"""Local, bounded timing history. Never persist prompts, log paths or replies."""
import json
import math
from pathlib import Path
from statistics import median
from tempfile import NamedTemporaryFile

from .paths import data_dir


def _history():
    try:
        path = Path(data_dir()) / 'lm-response-times.json'
        rows = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(rows, list):
            return [r for r in rows[-240:] if isinstance(r, list) and len(r) == 4
                    and isinstance(r[0], str) and isinstance(r[1], bool)
                    and type(r[2]) is int and 0 < r[2] < 100_000_000
                    and type(r[3]) in (float, int) and 0 < r[3] <= 86400]
    except (ValueError, OSError):
        pass
    return []


def record(model, warm, size, seconds):
    if not 0 <= seconds <= 86400:
        return
    rows = _history()
    rows.append([model, warm, size, round(max(seconds, .001), 3)])
    temp = None
    try:
        path = Path(data_dir()) / 'lm-response-times.json'
        with NamedTemporaryFile('w', encoding='utf-8', dir=path.parent, delete=False) as stream:
            temp = Path(stream.name)
            json.dump(rows[-240:], stream)
        temp.replace(path)
    except OSError:
        if temp:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass


def estimate(model, warm, size):
    """Give recent, similarly sized requests more weight and limit isolated outliers."""
    rows = [(n, t) for m, w, n, t in _history() if m == model and w == warm][-40:]
    if not rows:
        # Rounded starting points from local log review benchmarks.
        name = model.casefold().split('/')[-1]
        return {'qwen3-32b': 120, 'qwen3.5-9b': 15, 'glm-4.7-flash': 70,
                'gpt-oss-20b': 30}.get(name, 60), 0
    center = median(t for _, t in rows)
    total = weights = 0.
    for age, (n, t) in enumerate(reversed(rows)):
        similarity = min(n, size) / max(n, size)
        weight = .92 ** age * similarity ** 2
        total += weight * min(center * 2.5, max(center / 2.5, t))
        weights += weight
    return max(1, math.ceil(total / weights)), len(rows)
