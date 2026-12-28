"""Receive MAVLink 1/2 over USB or a transparent serial radio."""
import struct
import time
from pathlib import Path
from tempfile import NamedTemporaryFile

from pymavlink.dialects.v20 import ardupilotmega as mav
from serial import Serial


class Capture:
    def __init__(self, port, baud, directory):
        self.parser = mav.MAVLink(None)
        self.parser.robust_parsing = True
        self.directory = Path(directory)
        self.file = None
        self.path = None
        self.count = 0
        self.heartbeat = None
        self.started = time.monotonic()
        self.serial = Serial(port, baud, timeout=0)

    def poll(self):
        data = self.serial.read(min(self.serial.in_waiting, 8192))
        if not data:
            return
        for message in self.parser.parse_buffer(data) or ():
            if message.get_type() == 'BAD_DATA':
                continue
            if (message.get_type() == 'HEARTBEAT' and message.type != mav.MAV_TYPE_GCS
                    and message.autopilot != mav.MAV_AUTOPILOT_INVALID):
                self.heartbeat = time.monotonic()
            if self.file is None:
                self.directory.mkdir(parents=True, exist_ok=True)
                self.file = NamedTemporaryFile(dir=self.directory, prefix=time.strftime('Pixhawk-%Y%m%d-%H%M%S-'),
                                               suffix='.tlog', delete=False)
                self.path = self.file.name
            self.file.write(struct.pack('>Q', time.time_ns() // 1000) + message.get_msgbuf())
            self.count += 1

    def close(self):
        try:
            if self.file is not None:
                self.file.close()
        finally:
            self.serial.close()
