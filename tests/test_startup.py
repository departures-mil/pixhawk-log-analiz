"""Exercise the application entry point in a fresh offscreen Qt process."""
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

import pytest


@pytest.mark.parametrize('case', [
    'interactive', 'companion', 'apply', 'apply-restart', 'visible-restart', 'ipc', 'updated', 'failed', 'hidden',
    'apply-auth',
])
def test_main_startup(tmp_path, case):
    root = Path(__file__).resolve().parents[1]
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', APPDATA=str(tmp_path),
               USERNAME='pixhawk-smoke-' + uuid.uuid4().hex,
               FC_PAKET_DEPOSU=str(tmp_path / 'packages'), PYTHONPATH=str(root),
               PX_PACKWATCH='0')

    def run(startup_case):
        result = subprocess.run([sys.executable, __file__, startup_case], cwd=root, env=env,
                                capture_output=True, text=True, timeout=60,
                                creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0)
        assert result.returncode == 0, result.stdout + result.stderr
        assert 'startup checks passed' in result.stdout, result.stdout + result.stderr

    run(case)
    if case == 'apply-restart':
        stored = json.loads((tmp_path / 'PixhawkLogAnaliz' / 'fccore.json').read_text(encoding='utf-8'))
        assert stored['update.window'] == {'visible': False, 'state': 0}
    elif case == 'visible-restart':
        from PySide6.QtCore import Qt

        stored = json.loads((tmp_path / 'PixhawkLogAnaliz' / 'fccore.json').read_text(encoding='utf-8'))
        assert stored['update.window'] == {'visible': True, 'state': Qt.WindowFullScreen.value}
        run('captured-relaunch')


@pytest.mark.parametrize(('flag', 'entrypoint'), [
    ('--analyze', 'cli'), ('--check-modules', 'check_modules'),
])
def test_headless_dispatch(monkeypatch, flag, entrypoint):
    from PySide6 import QtWidgets
    from app import main

    def gui_started(*args):
        pytest.fail('Headless command constructed QApplication')

    monkeypatch.setattr(QtWidgets, 'QApplication', gui_started)
    monkeypatch.setattr(sys, 'argv', ['pixhawk', flag])
    monkeypatch.setattr(main, entrypoint, lambda argv: argv[1])
    assert main.main() == flag


def smoke_main(case):
    from PySide6.QtCore import QTimer, Qt
    from PySide6.QtNetwork import QLocalSocket
    from PySide6.QtWidgets import QApplication, QDialog
    from app.core.sync import LanServer
    from app.main import main
    from app.ui import ajan, main_window
    from fccore.updater import Updater

    LanServer.start = lambda self: None

    data = Path(os.environ['APPDATA']) / 'PixhawkLogAnaliz'
    data.mkdir(exist_ok=True)
    (data / 'settings.json').write_text(json.dumps({
        'online': False, 'watch_enabled': False, 'auto_update_check': False,
        'require_login': case == 'apply-auth',
    }))
    postures = {
        'updated': ('--fc-updated', True, Qt.WindowFullScreen),
        'failed': ('--fc-update-failed=9.9.9', True, Qt.WindowMinimized),
        'hidden': ('--fc-updated=9.9.9', False, Qt.WindowNoState),
        'captured-relaunch': ('--fc-updated=9.9.9', True, Qt.WindowFullScreen),
    }
    footprint = data / 'fccore.json'
    if case in postures:
        flag, visible, state = postures[case]
        if case != 'captured-relaunch':
            footprint.write_text(json.dumps({
                'update.window': {'visible': visible, 'state': state.value},
                'whatsnew.seen': '1.0.0',
            }))
    else:
        flag = ('--apply-update' if case.startswith('apply') else
                '--mp-companion' if case == 'companion' else None)
    sys.argv = ['pixhawk-smoke'] + ([flag] if flag else [])

    login_calls = []
    real_login = main_window.MainWindow.login

    def login(window, **kwargs):
        login_calls.append(window)
        return real_login(window, **kwargs)

    main_window.MainWindow.login = login
    if case == 'apply-auth':
        from app.core import security

        security.users = lambda archive: [{'id': 1, 'name': 'tester', 'role': 'student'}]

        def unexpected_prompt(dialog):
            pytest.fail('background startup opened a login prompt')

        QDialog.exec = unexpected_prompt
    if case == 'companion':
        # Keep the actual page's asynchronous matching; no native MP window exists.
        from app.ui import mission_companion
        mission_companion.mpreview.active_log = lambda *a, **k: None

    def check(updater):
        # Exercise the real run() and Qt controller with a controlled discovery result.
        updater._set(status='available', plan={'version': '9.9.9'})
        updater._set(status='none', plan=None)
        return None

    if case in ('apply', 'ipc'):
        Updater._check = check

    def on_start(app, window):
        assert case != 'apply-auth', 'background startup continued without credentials'
        assert login_calls == [window]

        def finish():
            assert window.core.updates._notice is None
            assert not any(isinstance(w, QDialog) and w.isVisible()
                           for w in app.topLevelWidgets())
            print('startup checks passed', flush=True)

        def inspect():
            try:
                inspect_window()
            except BaseException:
                import traceback
                traceback.print_exc()
                app.exit(1)

        def inspect_window():
            if case == 'interactive':
                assert window.isVisible() and window.isFullScreen()
                assert window.topbar.b_full.isVisible() and window.topbar.b_close.isVisible()
                window.topbar.b_full.click()
                assert window.isVisible() and not window.isFullScreen()
                window.topbar.b_full.click()
                assert window.isFullScreen()
                finish()
                window.topbar.b_close.click()
                assert not window.isVisible()
            elif case == 'companion':
                assert window.isVisible() and not window.isFullScreen() and not window.isMaximized()
                assert window.pages['mp_companion'].following
                finish()
                window.close()
            elif case in postures:
                assert window.isVisible() == visible
                assert window.windowState() & ~Qt.WindowActive == state
                assert window.testAttribute(Qt.WA_ShowWithoutActivating)
                assert 'update.window' not in json.loads(footprint.read_text(encoding='utf-8'))
                finish()
                app.quit()
            elif case == 'apply-restart':
                def apply_pending(relaunch):
                    assert relaunch
                    assert not window.isVisible()
                    print('startup checks passed', flush=True)

                window.core.updates.u._pending = apply_pending
            elif case == 'visible-restart':
                assert window.isVisible() and window.isFullScreen()
                ctl = window.core.updates
                finish()
                ctl.u._pending = lambda relaunch: None
                ctl.run()
            else:
                ctl = window.core.updates

                def verify_update(status):
                    if status['status'] != 'none':
                        return
                    try:
                        if case == 'apply':
                            assert not window.isVisible()
                        else:
                            assert window.isMinimized()
                        finish()
                        if case == 'ipc':
                            app.quit()
                    except BaseException:
                        import traceback
                        traceback.print_exc()
                        app.exit(1)

                ctl.state_changed.connect(verify_update)
                if case == 'ipc':
                    window.showMinimized()
                    window.activateWindow = lambda: pytest.fail('automation activated the window')
                    socket = QLocalSocket(window)
                    socket.connectToServer('PixhawkLogAnaliz-' + os.environ['USERNAME'])
                    assert socket.waitForConnected(1000)
                    socket.write(b'apply-update:\n')
                    socket.flush()
                    window.smoke_socket = socket

        if case.startswith('apply'):
            inspect()
        else:
            QTimer.singleShot(0, inspect)
        QTimer.singleShot(10000, lambda: app.exit(2))

    ajan.baslat = on_start
    main()
    if case == 'apply-auth':
        assert len(login_calls) == 1
        print('startup checks passed', flush=True)


if __name__ == '__main__':
    smoke_main(sys.argv[1])
