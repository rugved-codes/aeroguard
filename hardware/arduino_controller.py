import time
import serial
from serial.tools import list_ports


class Controller:
    def __init__(self):
        self.port = None
        self.state = "R"
        self.since = 0
        self.error = ""

    @staticmethod
    def ports():
        return [p.device for p in list_ports.comports()]

    def connect(self, name):
        self.disconnect()
        self.error = ""
        self.port = serial.Serial(name,115200,timeout=.3,write_timeout=.5)
        time.sleep(3)
        self.port.reset_input_buffer()
        self.send("N",0)

    def disconnect(self):
        if self.port:
            self.send("N",0)
            if self.port:
                self.port.close()
        self.port = None

    def send(self, command, now):
        fallback_time = now
        if self.port:
            now = time.monotonic()
            try:
                self.port.write((command+"\n").encode())
                expected = {"G":"GREEN","R":"RED","N":"RED","Y":"YELLOW","C":"CRASH"}[command]
                deadline = time.monotonic() + 1.5
                while time.monotonic() < deadline:
                    if self.port.readline().strip() == f"ACK:{expected}".encode():
                        break
                else:
                    raise serial.SerialException("Firmware acknowledgement missing")
            except (OSError,serial.SerialException) as exc:
                self.error = str(exc)
                self.port.close()
                self.port = None
                now = fallback_time
        self.state = "R" if command=="N" else command
        self.since = now

    def update(self, level, crash, override, now):
        age = (time.monotonic() if self.port else now)-self.since
        target = self.state
        if crash: target = "C"
        elif override: target = "G"
        elif self.state=="C": target = "R"
        elif self.state=="R" and age>=8: target = "G"
        elif self.state=="G" and age>=(8 if level=="LOW" else 30): target = "Y"
        elif self.state=="Y" and age>=3: target = "R"
        if target!=self.state:
            self.send(target,now)
        return self.state
