"""v1.1.22: güncelleme indirmesi takılırsa yeniden bağlanır, kaldığı yerden devam eder (1.1.19/1.1.20'de %0'da kalıyordu)."""
import hashlib, io, os, tempfile, threading, time

import pytest

from fccore.updater import Updater, UpdateError

DATA = os.urandom(300_000)
SHA = hashlib.sha256(DATA).hexdigest()


class Resp:
    def __init__(self, data, status=200, hang_after=None, ev=None):
        self.b = io.BytesIO(data); self.status = status; self.hang_after = hang_after; self.sent = 0
        self.ev = ev or threading.Event()
        self.headers = {}
        if status == 206:
            total = len(DATA)
            self.headers['Content-Range'] = f'bytes {total - len(data)}-{total - 1}/{total}'

    def read(self, n):
        if self.hang_after is not None and self.sent >= self.hang_after:
            self.ev.wait(10)                    # bekçi close() ile kırar
            raise OSError('closed')
        b = self.b.read(n if self.hang_after is None else min(n, self.hang_after - self.sent))
        self.sent += len(b)
        return b

    def close(self):
        self.ev.set()


def mk(opener):
    d = tempfile.mkdtemp()
    u = Updater(repo='x', app='x', version='1.0.0', opener=opener, staging=d)
    u.STALL_S = 1; u.CONNECT_S = 2
    return u, d


def item():
    return {'url': 'https://github.com/x', 'size': len(DATA), 'sha256': SHA}


def test_stall_then_resume_with_range():
    calls = []

    def opener(url, headers=None):
        calls.append(dict(headers or {}))
        if len(calls) == 1:
            return Resp(DATA, hang_after=100_000)          # 100 KB sonra takılır
        off = int(headers['Range'].split('=')[1].rstrip('-'))
        return Resp(DATA[off:], status=206)
    u, d = mk(opener)
    u.TRIES = 3
    seen = []
    u.subscribe(lambda s: seen.append((s.get('retry'), (s.get('progress') or {}).get('done'))))
    out = u.download(item(), os.path.join(d, 'p.bin'), 'patch')
    assert open(out, 'rb').read() == DATA
    assert calls[1] == {'Range': 'bytes=100000-'}
    assert any(r == 2 for r, _ in seen)                    # arayüz "yeniden bağlanılıyor (2/5)" gösterir
    assert 'stopped at 100000' in open(os.path.join(d, 'updater.log'), encoding='utf-8').read()


def test_server_ignores_range_restarts_from_zero():
    calls = []

    def opener(url, headers=None):
        calls.append(headers)
        if len(calls) == 1:
            return Resp(DATA, hang_after=50_000)
        return Resp(DATA, status=200)                     # Range yok sayıldı
    u, d = mk(opener)
    out = u.download(item(), os.path.join(d, 'p.bin'), 'patch')
    assert open(out, 'rb').read() == DATA


def test_connect_hang_times_out_and_retries():
    calls = []

    def opener(url, headers=None):
        calls.append(1)
        if len(calls) == 1:
            time.sleep(5)                                # DNS/bağlanma takıldı
        return Resp(DATA)
    u, d = mk(opener)
    out = u.download(item(), os.path.join(d, 'p.bin'), 'full')
    assert open(out, 'rb').read() == DATA and len(calls) == 2


def test_resume_across_runs_and_stale_part_dropped():
    u, d = mk(lambda url, headers=None: Resp(DATA[int(headers['Range'][6:-1]):], status=206) if headers else Resp(DATA))
    dest = os.path.join(d, 'p.bin')
    open(dest + '.part', 'wb').write(DATA[:1234]); open(dest + '.part.sha', 'w').write(SHA)
    assert open(u.download(item(), dest, 'patch'), 'rb').read() == DATA
    # başka bir dosyanın (eski hedef) yarım parçası → silinir, baştan iner
    open(dest + '.part', 'wb').write(b'x' * 999); open(dest + '.part.sha', 'w').write('0' * 64)
    os.remove(dest)
    assert open(u.download(item(), dest, 'patch'), 'rb').read() == DATA


def test_gives_up_with_error_not_forever():
    u, d = mk(lambda url, headers=None: Resp(DATA, hang_after=10))
    u.TRIES = 2
    t = time.time()
    with pytest.raises(UpdateError) as e:
        u.download(item(), os.path.join(d, 'p.bin'), 'patch')
    assert e.value.code in ('STALLED', 'OFFLINE') and time.time() - t < 30


def test_old_style_opener_without_headers_still_works():
    u, d = mk(lambda url: Resp(DATA))
    assert open(u.download(item(), os.path.join(d, 'p.bin'), 'full'), 'rb').read() == DATA
