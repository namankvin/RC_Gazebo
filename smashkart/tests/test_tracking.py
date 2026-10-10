import json
from pathlib import Path
import cv2
import numpy as np
import pytest
from backend.models.schemas import Position, Telemetry
from backend.tracking.path import TrackPath
from backend.tracking.aruco_detector import ArucoDetector
from backend.tracking.coordinate_mapper import CoordinateMapper
from backend.tracking.tracker import ImageTracker
from backend.inputs.simulator import SimulatorInput
from backend.inputs.video_input import VideoInput
from backend.race.race_engine import RaceEngine
from backend.race.lap_detector import LapDetector

CONFIG = Path(__file__).resolve().parents[1] / 'backend/config'
CARS = json.loads((CONFIG / 'cars.json').read_text())
TRACK = json.loads((CONFIG / 'track.json').read_text())


def square():
    return TrackPath({'centreline': [[0,0],[1,0],[1,1],[0,1]], 'dimensions_m': [5,5]})


def test_laps_timings_checkpoint_gaps_and_visibility():
    path = square()
    engine = RaceEngine(CARS[:2], path)
    for i in range(1101):
        t = i / 20
        positions = [Position(1, *path.point_at(t / 20)[:2]),
                     Position(2, *path.point_at(max(0, t - 2) / 20)[:2])]
        engine.update(Telemetry(t, positions))
    first, second = engine.snapshot()
    assert [first['id'], second['id']] == [1,2]
    assert first['lap'] == second['lap'] == 2
    assert first['last_lap_ms'] == pytest.approx(20000, abs=2)
    assert first['best_lap_ms'] == pytest.approx(20000, abs=2)
    assert second['gap_to_leader_ms'] == pytest.approx(2000, abs=2)
    assert second['gap_to_ahead_ms'] == pytest.approx(2000, abs=2)
    assert second['gap_estimated'] is False
    engine.update(Telemetry(57, []))
    assert all(not c['visible'] for c in engine.snapshot())


def test_reverse_jitter_and_incomplete_lap_are_rejected():
    detector = LapDetector(.99)
    assert detector.advance(.01)[1] is False
    for p in [.995,.005,.998,.002,.99,.01]:
        assert detector.advance(p)[1] is False
    detector = LapDetector(0)
    laps=0
    for p in [i/100 % 1 for i in range(1,201)]:
        laps += detector.advance(p)[1]
    assert laps==2


def test_simulator_uses_actual_circuit_and_is_repeatable():
    path=TrackPath(TRACK)
    one,two=SimulatorInput(CARS,path),SimulatorInput(CARS,path)
    engine=RaceEngine(CARS,path)
    engine.update(one.read(0,0)); two.read(0,0)
    orders=set()
    for i in range(1,1801):
        t=i*.05
        a,b=one.read(t,.05),two.read(t,.05)
        assert a==b
        engine.update(a)
        orders.add(tuple(c['id'] for c in engine.snapshot()))
    states=engine.snapshot()
    assert len(orders)>2
    assert all(c['lap']>=3 for c in states)
    assert all(c['last_lap_ms'] and c['best_lap_ms'] for c in states)
    assert all(c['visible'] for c in states)
    assert 33<path.length<35
    assert states[-1]['gap_to_leader_ms']>0


def test_lapped_gap():
    path=square();engine=RaceEngine(CARS[:2],path)
    for i in range(1201):
        t=i/20
        engine.update(Telemetry(t,[Position(1,*path.point_at(t/20)[:2]),Position(2,*path.point_at(t/40)[:2])]))
    second=engine.snapshot()[1]
    assert second['gap_laps']>=1


def test_homography_and_heading():
    mapper=CoordinateMapper({'camera_points':[[100,100],[900,100],[900,700],[100,700]],'track_points':[[0,0],[1,0],[1,1],[0,1]]})
    assert mapper.map_points([[500,400]])[0]==pytest.approx([.5,.5])
    with pytest.raises(ValueError):
        CoordinateMapper({'camera_points':[[0,0]]*4,'track_points':[[0,0],[1,0],[1,1],[0,1]]})


def tag_frame():
    frame=np.full((720,1280,3),255,np.uint8)
    dictionary=cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
    for i in range(1,5):
        marker=cv2.aruco.generateImageMarker(dictionary,i,100)
        x=150+(i-1)*240
        frame[300:400,x:x+100]=cv2.cvtColor(marker,cv2.COLOR_GRAY2BGR)
    return frame


def test_real_aruco_image_pipeline(tmp_path):
    frame=tag_frame();detections=ArucoDetector().detect(frame)
    assert sorted(d['marker_id'] for d in detections)==[1,2,3,4]
    d=next(d for d in detections if d['marker_id']==1)
    assert d['pixel_x']==pytest.approx(199.5,abs=1)
    assert abs(d['heading'])<1
    tracker=ImageTracker(CARS,TRACK['calibration'])
    data=tracker.process(frame,2)
    assert len(data.cars)==4
    assert tracker.frame_jpeg.startswith(b'\xff\xd8')
    video=tmp_path/'tags.avi'
    writer=cv2.VideoWriter(str(video),cv2.VideoWriter_fourcc(*'MJPG'),10,(1280,720))
    assert writer.isOpened()
    for _ in range(10): writer.write(frame)
    writer.release()
    source=VideoInput(str(video),CARS,TRACK['calibration'])
    assert len(source.read(.2,.1).cars)==4
    assert source.read(5,.1).cars==[]
    assert not source.connected
    source.close()


def test_offtrack_and_timestamp_regression():
    path=square();engine=RaceEngine(CARS[:1],path)
    engine.update(Telemetry(1,[Position(1,0,0)]))
    engine.update(Telemetry(2,[Position(1,10,10)]))
    assert engine.snapshot()[0]['lap']==0
    engine.update(Telemetry(.5,[Position(1,1,1)]))
    assert engine.race_time==2


def test_reacquisition_does_not_invent_a_lap_or_best_time():
    path=square();engine=RaceEngine(CARS[:1],path)
    engine.update(Telemetry(0,[Position(1,*path.point_at(.9)[:2])]))
    engine.update(Telemetry(2,[]))
    engine.update(Telemetry(3,[Position(1,*path.point_at(.3)[:2])]))
    state=engine.snapshot()[0]
    assert state['visible'] and state['lap']==0 and state['best_lap_ms'] is None
    for i in range(1,401):
        t=3+i*.05
        engine.update(Telemetry(t,[Position(1,*path.point_at(.3+i*.05/20)[:2])]))
    # A partial lap after lost observations cannot become a personal best.
    assert engine.snapshot()[0]['best_lap_ms'] is None
