import os
import time
from types import SimpleNamespace

import pytest
from pymavlink.dialects.v20 import ardupilotmega as mav

from app.core import loader


@pytest.mark.skipif(os.name != 'posix', reason='Uses a pseudo-terminal as a USB serial port')
@pytest.mark.parametrize('profile', [0, 1, 2])
def test_capture_to_analyzer(qapp, tmp_path, monkeypatch, profile):
    import pty
    from app.ui import telemetry

    master, slave = pty.openpty()
    port = os.ttyname(slave)
    monkeypatch.setattr(telemetry.list_ports, 'comports',
                        lambda: [SimpleNamespace(device=port, description='Test')])
    monkeypatch.setattr(telemetry.QStandardPaths, 'writableLocation', lambda _: str(tmp_path))
    dialog = telemetry.TelemetryDialog(None)
    try:
        dialog.profile.setCurrentIndex(profile)
        dialog.start.click()
        capture = dialog.capture
        assert capture.serial.baudrate == (115200 if profile == 2 else 57600)
        encoder = mav.MAVLink(None, srcSystem=1, srcComponent=1)
        heartbeat = encoder.heartbeat_encode(mav.MAV_TYPE_QUADROTOR, mav.MAV_AUTOPILOT_ARDUPILOTMEGA,
                                             0, 0, mav.MAV_STATE_STANDBY)
        attitude = encoder.attitude_encode(1000, .1, .2, .3, 0, 0, 0)
        frame = heartbeat.pack(encoder, force_mavlink1=True)
        os.write(master, b'noise' + frame[:4])
        dialog.poll()
        assert capture.heartbeat is None
        os.write(master, frame[4:] + attitude.pack(encoder))
        deadline = time.monotonic() + 2
        while capture.count < 2 and time.monotonic() < deadline:
            dialog.poll()
        assert capture.count == 2 and capture.heartbeat is not None
        dialog.finish.click()
        assert not capture.serial.is_open and dialog.result()
        log = loader.load(dialog.path)
        assert log.vehicle == 'Copter'
        assert log.msgs['ATT']['Roll'][0] == pytest.approx(5.72958)
    finally:
        dialog.stop()
        os.close(slave)
        os.close(master)


def test_toolbar_opens_dialog_and_passes_recording_to_analysis(win, monkeypatch, tmp_path):
    from app.ui.telemetry import TelemetryDialog

    path = str(tmp_path / 'recording.tlog')
    opened = []

    def finish(dialog):
        dialog.path = path
        return 1

    monkeypatch.setattr(TelemetryDialog, 'exec', finish)
    monkeypatch.setattr(win, 'open_log', opened.append)
    win.topbar.buttons['telemetry'].click()
    assert opened == [path]
