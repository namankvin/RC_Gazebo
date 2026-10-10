import asyncio
from contextlib import asynccontextmanager, suppress
import json
import os
from pathlib import Path
import time
import cv2
import numpy as np
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .inputs.simulator import SimulatorInput
from .inputs.gazebo_input import GazeboInput
from .inputs.video_input import VideoInput
from .inputs.camera_input import CameraInput
from .tracking.path import TrackPath
from .tracking.aruco_detector import ArucoDetector
from .models.schemas import Telemetry
from .race.race_engine import RaceEngine

ROOT = Path(__file__).resolve().parent
CARS = json.loads((ROOT / 'config/cars.json').read_text())
TRACK = json.loads((ROOT / 'config/track.json').read_text())
if os.getenv('SMASHKART_CALIBRATION'):
    TRACK['calibration'] = json.loads(Path(os.environ['SMASHKART_CALIBRATION']).read_text())
PATH = TrackPath(TRACK)


class SpeedRequest(BaseModel):
    multiplier: float = Field(ge=1, le=5)


class RaceController:
    def __init__(self):
        self.lock = asyncio.Lock()
        self.engine = RaceEngine(CARS, PATH)
        self.source_name = 'simulation'
        self.source = SimulatorInput(CARS, PATH)
        self.status = 'ready'
        self.race_time = 0.0
        self.multiplier = 1.0
        self.last_tick = time.monotonic()
        self.sequence = 0
        self.engine.update(self.source.read(0, 0))

    def make_source(self, name):
        if name == 'simulation':
            return SimulatorInput(CARS, PATH)
        if name == 'gazebo':
            return GazeboInput(CARS, TRACK['calibration'])
        if name == 'video':
            filename = os.getenv('SMASHKART_VIDEO')
            if not filename:
                raise ValueError('Set SMASHKART_VIDEO to a video file before starting the backend.')
            return VideoInput(filename, CARS, TRACK['calibration'])
        if name == 'camera':
            return CameraInput(int(os.getenv('SMASHKART_CAMERA', '0')), CARS, TRACK['calibration'])
        raise ValueError('Source must be simulation, gazebo, video or camera.')

    async def change_source(self, name):
        async with self.lock:
            source = await asyncio.to_thread(self.make_source, name)
            await asyncio.to_thread(self.source.close)
            self.source = source
            self.source_name = name
            self.engine.reset()
            self.race_time = 0.0
            self.status = 'ready'
            self.multiplier = 1.0
            self.last_tick = time.monotonic()
            self.engine.update(await asyncio.to_thread(source.read, 0, 0))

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
                            self.engine.update(data)
                        except Exception as exc:
                            self.source.error = str(exc)
                            self.source.connected = False
                            self.engine.update(Telemetry(self.race_time))
                        remaining -= step
                elif self.source_name in ('gazebo', 'camera'):
                    # Keep preview/connection live while race timing is paused.
                    try:
                        await asyncio.to_thread(self.source.read, self.race_time, 0)
                    except Exception as exc:
                        self.source.error = str(exc)
                        self.source.connected = False
                self.sequence += 1
            await asyncio.sleep(max(0.001, 0.05 - (time.monotonic() - started)))

    def snapshot(self):
        return dict(type='race_state', timestamp=time.time(), sequence=self.sequence,
            race_time=self.race_time, status=self.status, source=self.source_name,
            source_connected=self.source.connected, source_error=self.source.error,
            speed_multiplier=self.multiplier, cars=self.engine.snapshot(),
            detections=self.source.detections, track_length_m=PATH.length)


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
    return dict(TRACK, length_m=PATH.length)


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
async def source(source: str):
    if source not in ('simulation', 'gazebo', 'video', 'camera'):
        raise HTTPException(400, 'Unknown telemetry source.')
    try:
        await app.state.race.change_source(source)
    except (ValueError, OSError) as exc:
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
async def camera_frame():
    controller = app.state.race
    if controller.source_name != 'simulation':
        if not controller.source.frame_jpeg:
            raise HTTPException(503, controller.source.error or 'Waiting for camera frame.')
        return Response(controller.source.frame_jpeg, media_type='image/jpeg', headers={'Cache-Control': 'no-store'})
    # A clearly labelled synthetic view; live telemetry remains generated by SimulatorInput.
    frame = np.full((720, 1280, 3), (23, 28, 24), dtype=np.uint8)
    points = np.array([[300 + x * 680, 85 + y * 552] for x, y in TRACK['centreline']], dtype=np.int32)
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
