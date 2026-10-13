"""Synthetic image source. Race positions must be recovered by OpenCV, never copied."""
import cv2
import numpy as np
from .base_input import TelemetryInput
from .simulator import SimulatorInput
from ..tracking.tracker import ImageTracker


DEMO_CALIBRATION = dict(camera_points=[[300, 85], [980, 85], [980, 637], [300, 637]],
    track_points=[[0, 0], [1, 0], [1, 1], [0, 1]], frame_size=[1280, 720])


def render_demo(positions, cars, path):
    frame = np.full((720, 1280, 3), (23, 28, 24), dtype=np.uint8)
    pixels = np.array([[300 + x * 680, 85 + y * 552] for x, y in path.points], dtype=np.int32)
    if path.assets is not None:
        road = cv2.resize(path.assets.mask, (680, 552), interpolation=cv2.INTER_NEAREST)
        frame[85:637,300:980][road>0] = (65,76,69)
    else:
        cv2.polylines(frame, [pixels], True, (65, 76, 69), 38, cv2.LINE_AA)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    ids = {c['id']: c['aruco_id'] for c in cars}
    for car in positions:
        if not car.visible:
            continue
        x, y = round(300 + car.x * 680), round(85 + car.y * 552)
        tag = cv2.aruco.generateImageMarker(dictionary, ids[car.id], 28)
        frame[y-18:y+18, x-18:x+18] = 255
        frame[y-14:y+14, x-14:x+14] = cv2.cvtColor(tag, cv2.COLOR_GRAY2BGR)
    cv2.putText(frame, 'SYNTHETIC VISION INPUT / DETECTED POSITIONS', (24, 35), cv2.FONT_HERSHEY_SIMPLEX, .65, (180, 240, 200), 1)
    return frame


class VisionDemoInput(TelemetryInput):
    def __init__(self, cars, path, calibration=None):
        self.cars, self.path = cars, path
        self.simulator = SimulatorInput(cars, path)
        # Space tags apart so the first frame has four independently detectable markers.
        self.simulator.progress = {car['id']: i * .18 for i, car in enumerate(cars)}
        self.tracker = ImageTracker(cars, calibration or DEMO_CALIBRATION)

    def read(self, race_time, dt):
        ground_truth = self.simulator.read(race_time, dt)
        frame = render_demo(ground_truth.cars, self.cars, self.path)
        result = self.tracker.process(frame, race_time)
        self.connected, self.error = True, self.tracker.diagnostics.get('calibration_error')
        self.frame_jpeg, self.detections = self.tracker.frame_jpeg, self.tracker.detections
        return result
