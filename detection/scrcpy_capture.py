"""Continuously capture the scrcpy window using Windows Graphics Capture."""
import ctypes
import threading
import time

from windows_capture import WindowsCapture


class ScrcpyCapture:
    def __init__(self, window_handle):
        self.window_handle = window_handle
        self.latest = None
        self.error = None
        self.lock = threading.Lock()
        self.capture = WindowsCapture(window_hwnd=window_handle, cursor_capture=False,
                                      minimum_update_interval=16)

        @self.capture.event
        def on_frame_arrived(frame, control):
            image = frame.convert_to_bgr().frame_buffer.copy()
            with self.lock:
                self.latest = (time.monotonic(), image)

        @self.capture.event
        def on_closed():
            self.error = "scrcpy closed. Reopen it to resume live tracking."

        self.control = self.capture.start_free_threaded()

    def close(self):
        self.control.stop()


_capture = None


def sample_window():
    global _capture
    hwnd = ctypes.windll.user32.FindWindowW(None, "scrcpy")
    if not hwnd:
        raise RuntimeError("Open the scrcpy window to resume live tracking.")
    if ctypes.windll.user32.IsIconic(hwnd):
        raise RuntimeError("Restore the minimized scrcpy window to resume tracking.")
    if _capture is None or _capture.window_handle != hwnd:
        if _capture is not None:
            _capture.close()
        _capture = ScrcpyCapture(hwnd)
    with _capture.lock:
        sample = _capture.latest
    if sample is None:
        raise RuntimeError("Waiting for the first scrcpy frame.")
    return {"frame": sample[1], "state": "sharing", "session_id": str(hwnd),
            "seq": int(sample[0] * 1000), "timestamp_seconds": sample[0]}
