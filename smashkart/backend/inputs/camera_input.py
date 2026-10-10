import cv2
import threading
import time
from .base_input import TelemetryInput
from ..models.schemas import Telemetry
from ..tracking.tracker import ImageTracker


class CameraInput(TelemetryInput):
    def __init__(self, device, cars, calibration):
        self.capture = cv2.VideoCapture(device)
        if not self.capture.isOpened():
            self.capture.release()
            raise ValueError(f'Camera {device} unavailable. Check device and macOS camera permission.')
        self.capture.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.capture.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.tracker = ImageTracker(cars, calibration)
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._frame = None
        self._received_at = 0.0
        self._sequence = 0
        self._processed = -1
        self.connected = False
        self.error = 'Waiting for camera frames.'
        self._worker = threading.Thread(target=self._capture, daemon=True)
        self._worker.start()

    def _capture(self):
        while not self._stop.is_set():
            ok, frame = self.capture.read()
            if self._stop.is_set():
                return
            if ok:
                with self._lock:
                    self._frame = frame.copy()
                    self._received_at = time.monotonic()
                    self._sequence += 1
            else:
                self._stop.wait(.05)

    def read(self, race_time, dt):
        with self._lock:
            frame, received, sequence = self._frame, self._received_at, self._sequence
        self.connected = frame is not None and time.monotonic() - received < 2
        self.error = None if self.connected else 'No recent camera frame. Check the device and camera permission.'
        if not self.connected:
            self.frame_jpeg = None
            return Telemetry(race_time)
        if sequence == self._processed:
            self.error = self.tracker.diagnostics.get('calibration_error')
            return Telemetry(race_time)
        self._processed = sequence
        result = self.tracker.process(frame, race_time)
        self.error = self.tracker.diagnostics.get('calibration_error')
        self.frame_jpeg, self.detections = self.tracker.frame_jpeg, self.tracker.detections
        return result

    def close(self):
        self._stop.set()
        self._worker.join(timeout=.5)
        self.capture.release()
