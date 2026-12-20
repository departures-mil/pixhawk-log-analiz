import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from io import BytesIO
from threading import Event, Thread
from time import monotonic, sleep
from types import SimpleNamespace
from urllib.error import HTTPError

import pytest

from app.core import mpassistant, response_time
from app.core.loader import LogData
from app.ui import mission_companion as mc


def test_estimate_learns_by_model_size_and_load_state(tmp_path, monkeypatch):
    monkeypatch.setattr(response_time, 'data_dir', lambda: tmp_path)
    path = tmp_path / 'lm-response-times.json'
    path.write_text('invalid')
    assert response_time.estimate('model', True, 1200)[1] == 0
    response_time.record('model', True, 1200, 12)
    response_time.record('model', False, 1200, 75)
    response_time.record('another', True, 1200, 100)
    assert response_time.estimate('model', True, 1200) == (12, 1)
    assert response_time.estimate('model', False, 1200) == (75, 1)
    response_time.record('model', True, 9000, 42)
    short, n = response_time.estimate('model', True, 1200)
    long, _ = response_time.estimate('model', True, 9000)
    assert short < long and n == 2
    assert json.loads(path.read_text())[0] == ['model', True, 1200, 12]


@pytest.mark.parametrize('reason, attempts', [(b'Model is unloaded.', 2), (b'Invalid input', 1)])
def test_retries_only_unloaded_model(reason, attempts):
    calls = []

    def open_request(req, timeout):
        calls.append(req)
        raise HTTPError('http://localhost/', 400, '', {}, BytesIO(reason))

    control = mpassistant.RequestControl()
    control.attempt = ('model', True, 3000, monotonic())
    with pytest.raises(HTTPError):
        mpassistant._completion(SimpleNamespace(open=open_request), 'req', control, lambda *a: None, 'model')
    assert len(calls) == attempts


def wait(qapp, predicate):
    deadline = monotonic() + 6
    while not predicate():
        qapp.processEvents()
        assert monotonic() < deadline
        sleep(.01)


def test_cancel_stops_wait_and_next_question_learns(qapp, tmp_path, monkeypatch):
    waiting, disconnected = Event(), Event()
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def reply(self, data):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps(data).encode())

        def do_GET(self):
            if self.path.startswith('/api/'):
                self.reply({'models': [{'key': 'test', 'loaded_instances': [1]}]})
            else:
                self.reply({'data': [{'id': 'test'}, {'id': 'backup'}]})

        def do_POST(self):
            body = self.rfile.read(int(self.headers['Content-Length']))
            calls.append(json.loads(body)['model'])
            if len(calls) == 1:
                self.connection.settimeout(8)
                waiting.set()
                if not self.connection.recv(1):
                    disconnected.set()
            else:
                self.reply({'choices': [{'message': {'content': 'Done'}}]})

    with ThreadingHTTPServer(('127.0.0.1', 0), Handler) as server:
        Thread(target=server.serve_forever, daemon=True).start()
        monkeypatch.setattr(response_time, 'data_dir', lambda: tmp_path)
        monkeypatch.setattr(mpassistant, '_local_config', lambda: {
            'endpoint': f'http://127.0.0.1:{server.server_port}', 'autoStart': False})
        monkeypatch.setattr(mpassistant, 'context', lambda *_: {
            'requested_fields': [], 'available_fields': {}, 'events': [], 'modes': [], 'tracking': [],
        })
        page = mc.MissionCompanionPage(None)
        page.A = SimpleNamespace(L=LogData())
        page.plot = lambda *a, **kw: None
        page.show()
        try:
            page.ask('first')
            wait(qapp, lambda: waiting.is_set() and page._estimate)
            old = page._ai_turn
            assert page.cancel_button.isVisible() and not page.send.isVisible()
            assert page._control._socket.gettimeout() is None
            assert mc.text('initial') in page.timing.text()
            page._estimate = (monotonic() - 2, 0)
            page._draw_ai_progress()
            assert mc.text('over') in page.timing.text() and page._ai_timer.isActive()
            page.question.setText('next')
            page.cancel_button.click()
            assert page.send.isEnabled() and not page.cancel_button.isVisible()
            assert page.question.text() == 'next' and not response_time._history()
            page.send.click()
            page._ai_update(old, 'timeout', 'stale')
            wait(qapp, lambda: disconnected.is_set() and page.send.isEnabled())
            assert page.history == [('next', 'Done')]
            assert not page.ai_issues.text() and page.timing.isHidden()
            assert calls == ['test', 'test']
            assert len(response_time._history()) == 1
        finally:
            page.cancel_answer()
            page.close()
            server.shutdown()


def test_queued_cancel_cannot_reach_model(qapp, monkeypatch):
    page = mc.MissionCompanionPage(None)
    page.A = SimpleNamespace(L=LogData())
    page.plot = lambda *args, **kwargs: None
    started = []
    monkeypatch.setattr(mpassistant, 'local_answer', lambda *a, **kw: started.append(True))
    from app.ui.common import _workers
    with mc._AI_LOCK:
        before = _workers.copy()
        page.ask('queued')
        wait(qapp, lambda: page._ai_stage in mc._AI_PROGRESS['queued'])
        page.cancel_button.click()
        wait(qapp, lambda: not _workers.difference(before))
    assert not started and page.send.isEnabled()
    page.close()
