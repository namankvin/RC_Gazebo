import asyncio
from dataclasses import asdict
from contextlib import asynccontextmanager, suppress
import json
import os
from pathlib import Path
import time
import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .inputs.simulator import SimulatorInput
from .inputs.gazebo_input import GazeboInput
from .inputs.video_input import VideoInput
from .inputs.camera_input import CameraInput
from .inputs.vision_demo import VisionDemoInput, DEMO_CALIBRATION
from .tracking.path import TrackPath
from .tracking.aruco_detector import ArucoDetector
from .models.schemas import Telemetry
from .tracking.calibration import CalibrationStore
from .tracking.coordinate_mapper import CoordinateMapper
from .integration import make_race_processor

ROOT = Path(__file__).resolve().parent
CARS = json.loads((ROOT / 'config/cars.json').read_text())
TRACK = json.loads((ROOT / 'config/track.json').read_text())
if os.getenv('SMASHKART_CALIBRATION'):
    TRACK['calibration'] = json.loads(Path(os.environ['SMASHKART_CALIBRATION']).read_text())
PATH = TrackPath(TRACK)


class SpeedRequest(BaseModel):
    multiplier: float = Field(ge=1, le=5)


class InputSettings(BaseModel):
    video_path: str | None = None
    camera_device: int = Field(default=0, ge=0, le=100)


class CalibrationRequest(BaseModel):
    source: str
    camera_points: list[list[float]]
    track_points: list[list[float]]
    frame_size: list[int]
    camera_matrix: list[list[float]] | None = None
    distortion_coefficients: list[float] | None = None


class MappingRequest(BaseModel):
    points: list[list[float]] = Field(min_length=1, max_length=100)


class RaceController:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.engine = make_race_processor(CARS, PATH)
        self._calibrations = {}
        self.input_settings = InputSettings(video_path=os.getenv('SMASHKART_VIDEO'),
            camera_device=int(os.getenv('SMASHKART_CAMERA', '0')))
        self.source_name = 'simulation'
        self.source = SimulatorInput(CARS, PATH)
        self.status = 'ready'
        self.race_time = 0.0
        self.multiplier = 1.0
        self.last_tick = time.monotonic()
        self.sequence = 0
        self.telemetry = self.source.read(0, 0)
        self.engine.update(self.telemetry)

    def calibration_store(self, name=None):
        name = name or self.source_name
        if name not in self._calibrations:
            override = os.getenv('SMASHKART_CALIBRATION') if name not in ('simulation', 'vision_demo') else None
            path = override or ROOT / f'config/calibration.{name}.local.json'
            fallback = DEMO_CALIBRATION if name in ('simulation', 'vision_demo') else TRACK['calibration']
            self._calibrations[name] = CalibrationStore(path, fallback)
        return self._calibrations[name]

    def make_source(self, name, settings=None):
        settings = settings or self.input_settings
        calibration = self.calibration_store(name).value
        if name == 'simulation':
            return SimulatorInput(CARS, PATH)
        if name == 'gazebo':
            return GazeboInput(CARS, calibration)
        if name == 'vision_demo':
            return VisionDemoInput(CARS, PATH, calibration)
        if name == 'video':
            filename = settings.video_path
            if not filename:
                raise ValueError('Choose a local video path in Camera setup, or set SMASHKART_VIDEO.')
            return VideoInput(filename, CARS, calibration)
        if name == 'camera':
            return CameraInput(settings.camera_device, CARS, calibration)
        raise ValueError('Unknown telemetry source.')

    async def change_source(self, name, settings=None):
        async with self.lock:
            source = await asyncio.to_thread(self.make_source, name, settings)
            try:
                telemetry = await asyncio.to_thread(source.read, 0, 0)
            except Exception:
                await asyncio.to_thread(source.close)
                raise
            await asyncio.to_thread(self.source.close)
            self.source = source
            self.source_name = name
            if settings is not None:
                self.input_settings = settings
            self.engine.reset()
            self.race_time = 0.0
            self.status = 'ready'
            self.multiplier = 1.0
            self.last_tick = time.monotonic()
            self.telemetry = telemetry
            self.engine.update(telemetry)

    async def tick(self):
        while True:
            started = time.monotonic()
            async with self.lock:
                dt = started - self.last_tick
                self.last_tick = started
                if self.status == 'running':
                    # Substep simulation after a delayed tick; never skip an entire finish crossing.
                    remaining = dt * self.multiplier
                    while remaining > 1e-8:
                        step = min(remaining, 0.05) if self.source_name == 'simulation' else remaining
                        self.race_time += step
                        try:
                            data = await asyncio.to_thread(self.source.read, self.race_time, step)
                            self.telemetry = data
                            self.engine.update(data)
                        except Exception as exc:
                            self.source.error = str(exc)
                            self.source.connected = False
                            self.telemetry = Telemetry(self.race_time)
                            self.engine.update(Telemetry(self.race_time))
                        remaining -= step
                elif self.source_name in ('gazebo', 'camera', 'vision_demo'):
                    # Keep preview/connection live while race timing is paused.
                    try:
                        self.telemetry = await asyncio.to_thread(self.source.read, self.race_time, 0)
                    except Exception as exc:
                        self.source.error = str(exc)
                        self.source.connected = False
                        self.telemetry = Telemetry(self.race_time)
                self.sequence += 1
            await asyncio.sleep(max(0.001, 0.05 - (time.monotonic() - started)))

    def snapshot(self):
        return dict(type='race_state', timestamp=time.time(), sequence=self.sequence,
            race_time=self.race_time, status=self.status, source=self.source_name,
            source_connected=self.source.connected, source_error=self.source.error,
            speed_multiplier=self.multiplier, cars=self.engine.snapshot(),
            detections=self.source.detections, track_length_m=PATH.length,
            vision=self.vision_snapshot())

    def vision_snapshot(self):
        tracker = getattr(self.source, 'tracker', None)
        return dict(source=self.source_name, connected=self.source.connected,
            error=self.source.error, telemetry=asdict(self.telemetry),
            diagnostics=tracker.diagnostics if tracker else {},
            calibration_saved=self.calibration_store().saved,
            synthetic=self.source_name in ('simulation', 'vision_demo'))


@asynccontextmanager
async def lifespan(app):
    app.state.race = RaceController()
    task = asyncio.create_task(app.state.race.tick())
    yield
    task.cancel()
    with suppress(asyncio.CancelledError):
        await task
    app.state.race.source.close()


app = FastAPI(title='SmashKart Live Tracker', lifespan=lifespan)
app.add_middleware(CORSMiddleware,
    allow_origins=os.getenv('SMASHKART_CORS', 'http://localhost:5173,http://127.0.0.1:5173').split(','),
    allow_methods=['GET', 'POST'], allow_headers=['*'])


@app.get('/health')
async def health():
    return {'status': 'ok', 'source': app.state.race.source_name}


@app.get('/api/race')
async def race():
    return app.state.race.snapshot()


@app.get('/api/cars')
async def cars():
    return CARS


@app.get('/api/track')
async def track():
    return dict(TRACK, centreline=PATH.points.tolist(), length_m=PATH.length,
        finish_line=PATH.finish_line, assets={name: f'/api/track/assets/{name}' for name in
        ('map.png', 'mask.png', 'centerline.png', 'manifest.json', 'centerline_coordinates.csv')} if PATH.assets else {},
        map_sample=PATH.asset_manifest.get('sample', True) if PATH.asset_manifest else True)


@app.get('/api/track/assets/{name}')
async def track_asset(name: str):
    if not PATH.assets or name not in ('map.png', 'mask.png', 'centerline.png', 'manifest.json', 'centerline_coordinates.csv'):
        raise HTTPException(404, 'Unknown track asset.')
    return FileResponse(PATH.assets.directory / name)


@app.get('/api/leaderboard')
async def leaderboard():
    return dict(race_time=app.state.race.race_time, cars=[dict(car_id=car['id'],
        lap_number=car['lap'], track_progress=car['progress'],
        total_progress=car['lap'] + car['progress'], position=car['position'],
        status=car['status']) for car in app.state.race.engine.snapshot()])


@app.post('/api/race/start')
async def start():
    async with app.state.race.lock:
        app.state.race.status = 'running'
        app.state.race.last_tick = time.monotonic()
    return app.state.race.snapshot()


@app.post('/api/race/pause')
async def pause():
    async with app.state.race.lock:
        app.state.race.status = 'paused'
    return app.state.race.snapshot()


@app.post('/api/race/reset')
async def reset():
    try:
        await app.state.race.change_source(app.state.race.source_name)
    except ValueError as exc:
        raise HTTPException(503, str(exc)) from exc
    return app.state.race.snapshot()


@app.post('/api/race/speed')
async def speed(body: SpeedRequest):
    async with app.state.race.lock:
        if app.state.race.source_name != 'simulation':
            raise HTTPException(400, 'Speed controls are available in simulation only.')
        app.state.race.multiplier = body.multiplier
    return app.state.race.snapshot()


@app.post('/api/source/{source}')
async def source(source: str, body: InputSettings | None = None):
    if source not in ('simulation', 'vision_demo', 'gazebo', 'video', 'camera'):
        raise HTTPException(400, 'Unknown telemetry source.')
    try:
        await app.state.race.change_source(source, body)
    except (ValueError, OSError, cv2.error) as exc:
        raise HTTPException(503, str(exc)) from exc
    return app.state.race.snapshot()


@app.websocket('/ws/race')
async def websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(app.state.race.snapshot())
            await asyncio.sleep(0.05)
    except (WebSocketDisconnect, RuntimeError):
        pass


@app.get('/api/camera/frame')
async def camera_frame(raw: bool = False):
    controller = app.state.race
    if controller.source_name != 'simulation':
        if raw and not controller.source.connected:
            raise HTTPException(503, 'No recent frame available for calibration.')
        tracker = getattr(controller.source, 'tracker', None)
        jpeg = tracker.raw_frame_jpeg if raw and tracker else controller.source.frame_jpeg
        if not jpeg:
            raise HTTPException(503, controller.source.error or 'Waiting for camera frame.')
        return Response(jpeg, media_type='image/jpeg', headers={'Cache-Control': 'no-store'})
    # A clearly labelled synthetic view; live telemetry remains generated by SimulatorInput.
    frame = np.full((720, 1280, 3), (23, 28, 24), dtype=np.uint8)
    points = np.array([[300 + x * 680, 85 + y * 552] for x, y in TRACK['centreline']], dtype=np.int32)
    if PATH.assets:
        road = cv2.resize(PATH.assets.mask, (680, 552), interpolation=cv2.INTER_NEAREST)
        frame[85:637,300:980][road>0] = (65,76,69)
    else:
        cv2.polylines(frame, [points], True, (65, 76, 69), 38, cv2.LINE_AA)
    dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    for car in controller.engine.snapshot():
        if not car['visible']:
            continue
        cx, cy = int(300 + car['x'] * 680), int(85 + car['y'] * 552)
        marker = cv2.aruco.generateImageMarker(dictionary, car['aruco_id'], 28)
        frame[cy-18:cy+18, cx-18:cx+18] = 255
        frame[cy-14:cy+14, cx-14:cx+14] = cv2.cvtColor(marker, cv2.COLOR_GRAY2BGR)
    detector = ArucoDetector()
    frame = detector.annotate(frame, detector.detect(frame))
    cv2.putText(frame, 'SYNTHETIC CAMERA / ARUCO DEMO', (28, 40), cv2.FONT_HERSHEY_SIMPLEX, .7, (180, 240, 200), 1)
    _, encoded = cv2.imencode('.jpg', frame)
    return Response(encoded.tobytes(), media_type='image/jpeg', headers={'Cache-Control': 'no-store'})


@app.get('/api/telemetry')
async def telemetry():
    """Camera-to-Vedant handoff: mapped observations before any race validation."""
    snap = app.state.race.vision_snapshot()
    if hasattr(app.state.race, 'external_telemetry') and app.state.race.external_telemetry:
        snap['external_cars'] = app.state.race.external_telemetry
    return snap


@app.post('/api/telemetry')
async def receive_telemetry(payload: dict | list[dict]):
    """Receives external telemetry from Right-Half camera tracking."""
    items = payload if isinstance(payload, list) else [payload]
    controller = app.state.race
    if not hasattr(controller, 'external_telemetry'):
        controller.external_telemetry = {}
    for item in items:
        car = item.get('car')
        if car:
            controller.external_telemetry[car] = item
    return {'status': 'ok', 'received': len(items)}


@app.websocket('/ws/telemetry')
async def telemetry_websocket(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            await websocket.send_json(dict(type='telemetry', **app.state.race.vision_snapshot()))
            await asyncio.sleep(.05)
    except (WebSocketDisconnect, RuntimeError):
        pass


@app.get('/api/calibration')
async def get_calibration():
    controller = app.state.race
    store = controller.calibration_store()
    return dict(source=controller.source_name, saved=store.saved, calibration=store.value,
        frame_size=controller.vision_snapshot()['diagnostics'].get('frame_size', [1280, 720]))


@app.post('/api/calibration/map')
async def map_calibration(body: MappingRequest):
    if any(len(point) != 2 or not np.isfinite(point).all() for point in body.points):
        raise HTTPException(422, 'Each point must contain two finite pixel coordinates.')
    mapper = CoordinateMapper(app.state.race.calibration_store().value)
    return dict(points=mapper.map_points(body.points).tolist())


@app.post('/api/calibration')
async def save_calibration(body: CalibrationRequest):
    controller = app.state.race
    async with controller.lock:
        if controller.status == 'running':
            raise HTTPException(409, 'Pause the race before changing calibration.')
        if body.source != controller.source_name:
            raise HTTPException(409, 'Input source changed. Capture a new reference image.')
        value = body.model_dump(exclude={'source'}, exclude_none=True)
        try:
            mapper = CoordinateMapper(value)
            width, height = value['frame_size']
            if any(not (0 <= x < width and 0 <= y < height) for x, y in value['camera_points']):
                raise ValueError('Calibration points must be inside the reference frame.')
            observed = controller.vision_snapshot()['diagnostics'].get('frame_size')
            if observed and observed != value['frame_size']:
                raise ValueError('Calibration resolution does not match the selected input.')
            controller.calibration_store().save(value)
        except (ValueError, TypeError, cv2.error) as exc:
            raise HTTPException(422, str(exc)) from exc
        except OSError as exc:
            raise HTTPException(503, f'Could not save calibration: {exc}') from exc
        tracker = getattr(controller.source, 'tracker', None)
        if tracker is not None:
            tracker.mapper = mapper
            if hasattr(controller.source, '_processed'):
                controller.source._processed = -1
        controller.engine.reset()
        controller.race_time = 0.0
        controller.telemetry = Telemetry(0)
        controller.status = 'ready'
        controller.last_tick = time.monotonic()
    return await get_calibration()


@app.get('/api/markers/{marker_id}')
async def marker(marker_id: int):
    if not 0 <= marker_id < 50:
        raise HTTPException(400, 'DICT_4X4_50 supports IDs 0–49.')
    tag = cv2.aruco.generateImageMarker(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), marker_id, 480)
    image = cv2.copyMakeBorder(tag, 60, 60, 60, 60, cv2.BORDER_CONSTANT, value=255)
    _, encoded = cv2.imencode('.png', image)
    return Response(encoded.tobytes(), media_type='image/png')


dist = ROOT.parent / 'frontend/dist'
if dist.exists():
    app.mount('/', StaticFiles(directory=dist, html=True), name='dashboard')
else:
    @app.get('/')
    async def root():
        return {'name': 'SmashKart Live', 'dashboard': 'http://localhost:5173', 'docs': '/docs'}
