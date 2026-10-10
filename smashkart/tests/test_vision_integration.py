import json
import threading
import time
import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend.main import app, CARS, PATH, RaceController
from backend.inputs.camera_input import CameraInput
from backend.inputs.vision_demo import DEMO_CALIBRATION, VisionDemoInput, render_demo
from backend.tracking.calibration import CalibrationStore
from backend.tracking.coordinate_mapper import CoordinateMapper
from backend.tracking.tracker import ImageTracker
from backend.integration import make_race_processor


def calibration():
    return json.loads(json.dumps(DEMO_CALIBRATION))


def test_synthetic_images_are_detected_and_calibrated_under_perspective():
    source = VisionDemoInput(CARS, PATH)
    truth = source.simulator.read(0, 0)
    frame = render_demo(truth.cars, CARS, PATH)
    transform = np.array([[.9, .06, 30], [.02, .86, 25], [.000015, .00005, 1.]])
    warped = cv2.warpPerspective(frame, transform, (1280, 720))
    config = calibration()
    config['camera_points'] = cv2.perspectiveTransform(np.array([config['camera_points']], np.float32), transform)[0].tolist()
    tracker = ImageTracker(CARS, config)
    result = tracker.process(warped, 3)
    assert {p.id for p in result.cars} == {1, 2, 3, 4}
    for observed in result.cars:
        expected = next(p for p in truth.cars if p.id == observed.id)
        assert [observed.x, observed.y] == pytest.approx([expected.x, expected.y], abs=.005)
    assert tracker.raw_frame_jpeg.startswith(b'\xff\xd8')
    assert tracker.diagnostics['mapped_cars'] == 4
    assert tracker.process(cv2.resize(warped, (640, 360)), 4).cars == []
    assert 'calibration expects' in tracker.diagnostics['calibration_error']
    assert tracker.diagnostics['frame_size'] == [640, 360]
    assert tracker.raw_frame_jpeg.startswith(b'\xff\xd8')
    with pytest.raises(ValueError, match='calibration expects'):
        CoordinateMapper(config).prepare_frame(cv2.resize(warped, (640, 360)))


def test_unknown_markers_are_reported_and_not_forwarded():
    frame = np.full((720, 1280, 3), 255, np.uint8)
    tag = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), 12, 100)
    frame[200:300, 200:300] = cv2.cvtColor(tag, cv2.COLOR_GRAY2BGR)
    tracker = ImageTracker(CARS, calibration())
    assert tracker.process(frame, 0).cars == []
    assert tracker.diagnostics['unknown_ids'] == [12]


def test_duplicate_marker_id_is_ambiguous_and_not_forwarded():
    frame = np.full((720, 1280, 3), 255, np.uint8)
    tag = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), 1, 100)
    for x in (200, 600):
        frame[200:300, x:x+100] = cv2.cvtColor(tag, cv2.COLOR_GRAY2BGR)
    tracker = ImageTracker(CARS, calibration())
    assert tracker.process(frame, 0).cars == []
    assert tracker.diagnostics['duplicate_ids'] == [1]


@pytest.mark.parametrize('points', [
    [[300, 85], [980, 637], [980, 85], [300, 637]],
    [[300, 85]] * 4,
    [[300, 85], [980, 85], [float('nan'), 637], [300, 637]],
])
def test_invalid_calibration_cannot_replace_saved_profile(tmp_path, points):
    path = tmp_path / 'calibration.json'
    store = CalibrationStore(path, calibration())
    store.save(calibration())
    original = path.read_bytes()
    invalid = calibration(); invalid['camera_points'] = points
    with pytest.raises(ValueError):
        store.save(invalid)
    assert path.read_bytes() == original
    assert CalibrationStore(path, {}).value == calibration()


def test_api_calibration_lifecycle_and_live_handoff(tmp_path, monkeypatch):
    def temporary_store(self, name=None):
        name = name or self.source_name
        if name not in self._calibrations:
            self._calibrations[name] = CalibrationStore(tmp_path / f'{name}.json', calibration())
        return self._calibrations[name]
    monkeypatch.setattr(RaceController, 'calibration_store', temporary_store)
    with TestClient(app) as client:
        assert client.post('/api/source/vision_demo').status_code == 200
        observations = client.get('/api/telemetry').json()
        assert len(observations['telemetry']['cars']) == 4
        assert observations['synthetic']
        assert client.get('/api/camera/frame?raw=true').status_code == 200
        payload = dict(source='vision_demo', **calibration())
        assert client.post('/api/calibration', json=payload).status_code == 200
        assert (tmp_path / 'vision_demo.json').exists()
        centre = client.post('/api/calibration/map', json={'points': [[640, 361]]}).json()['points'][0]
        assert centre == pytest.approx([.5, .5], abs=.0001)
        assert client.post('/api/calibration/map', json={'points': [[1, 2, 3]]}).status_code == 422
        client.post('/api/race/start')
        assert client.post('/api/calibration', json=payload).status_code == 409
        with client.websocket_connect('/ws/telemetry') as socket:
            data = socket.receive_json()
            assert data['type'] == 'telemetry'
            assert data['source'] == 'vision_demo'
        client.post('/api/race/pause')
        assert client.post('/api/calibration', json=dict(payload, source='camera')).status_code == 409
        bad = dict(payload, camera_points=[[0, 0]] * 4)
        assert client.post('/api/calibration', json=bad).status_code == 422
        assert client.get('/api/calibration').json()['calibration']['camera_points'] == payload['camera_points']
        client.post('/api/source/simulation')
        assert not client.get('/api/calibration').json()['saved']
        client.post('/api/source/vision_demo')
        assert client.get('/api/calibration').json()['saved']


def test_resolution_change_allows_reference_capture_and_recalibration(tmp_path, monkeypatch):
    wrong = calibration()
    wrong['frame_size'] = [640, 360]
    def temporary_store(self, name=None):
        name = name or self.source_name
        if name not in self._calibrations:
            self._calibrations[name] = CalibrationStore(tmp_path / f'{name}.json', wrong)
        return self._calibrations[name]
    monkeypatch.setattr(RaceController, 'calibration_store', temporary_store)
    with TestClient(app) as client:
        assert client.post('/api/source/vision_demo').status_code == 200
        state = client.get('/api/telemetry').json()
        assert state['telemetry']['cars'] == []
        assert 'calibration expects' in state['error']
        assert state['connected']  # Acquisition works; mapping is blocked.
        assert client.get('/api/camera/frame?raw=true').status_code == 200
        assert client.post('/api/calibration', json=dict(source='vision_demo', **calibration())).status_code == 200
        client.post('/api/race/start')
        deadline = time.monotonic() + 1
        while time.monotonic() < deadline:
            state = client.get('/api/telemetry').json()
            if state['telemetry']['cars']: break
            time.sleep(.01)
        assert len(state['telemetry']['cars']) == 4
        assert state['error'] is None
    # A fresh controller/process reloads the profile from disk.
    with TestClient(app) as client:
        client.post('/api/source/vision_demo')
        assert client.get('/api/calibration').json()['saved']


def test_camera_latest_frame_capture_and_stale_stream(tmp_path, monkeypatch):
    stopped = threading.Event()
    source = VisionDemoInput(CARS, PATH)
    frame = render_demo(source.simulator.read(0, 0).cars, CARS, PATH)
    class FakeCapture:
        released = False
        def isOpened(self): return True
        def set(self, *_): pass
        def read(self):
            time.sleep(.01)
            return (False, None) if stopped.is_set() else (True, frame)
        def release(self): self.released = True
    capture = FakeCapture()
    monkeypatch.setattr(cv2, 'VideoCapture', lambda _: capture)
    camera = CameraInput(0, CARS, calibration())
    try:
        deadline = time.monotonic() + 1
        while time.monotonic() < deadline:
            result = camera.read(0, 0)
            if result.cars: break
            time.sleep(.01)
        assert len(result.cars) == 4 and camera.connected
        stopped.set(); time.sleep(.03)
        with camera._lock:
            camera._received_at = time.monotonic() - 3
        assert camera.read(1, .1).cars == []
        assert not camera.connected
    finally:
        camera.close()
    assert capture.released and not camera._worker.is_alive()


def test_race_processor_can_be_replaced_without_changing_capture(monkeypatch):
    class Processor:
        def __init__(self, cars, path): self.seen = None
        def update(self, telemetry): self.seen = telemetry
        def reset(self): self.seen = None
        def snapshot(self): return []
    import backend.integration as integration
    monkeypatch.setattr(integration.importlib, 'import_module', lambda _: type('Module', (), {'Processor': Processor}))
    monkeypatch.setenv('SMASHKART_RACE_PROCESSOR', 'vedant.module:Processor')
    processor = make_race_processor(CARS, PATH)
    data = VisionDemoInput(CARS, PATH).read(0, 0)
    processor.update(data)
    assert processor.seen is data
