import cv2
import csv
import io
import numpy as np
import pytest
from fastapi.testclient import TestClient
from backend.main import app, CARS, PATH
from backend.models.schemas import Position, Telemetry
from backend.race.race_engine import RaceEngine
from backend.race.lap_detector import LapDetector
from backend.tracking.track_assets import crosses_gate
from backend.inputs.vision_demo import VisionDemoInput


def test_fixed_assets_binary_mask_and_ordered_centerline():
    assert set(np.unique(PATH.assets.mask)) == {0,255}
    assert not PATH.contains(0, 0)
    assert not PATH.contains(-.01, .5)
    assert not PATH.contains(float('nan'), .5)
    for progress in np.linspace(0,1,2000,endpoint=False):
        assert PATH.contains(*PATH.point_at(progress)[:2])
    points=PATH.asset_manifest['centreline']
    assert all(a['distance_m'] < b['distance_m'] for a,b in zip(points,points[1:]))
    image=cv2.imread(str(PATH.assets.directory/'centerline.png'))
    assert np.any((image[:,:,2]>200)&(image[:,:,1]<50)&(image[:,:,0]<50))


def test_finite_finish_segment_requires_correct_direction():
    gate=dict(a=[.5,.4],b=[.5,.6],forward=[1,0])
    assert crosses_gate([.49,.5],[.51,.5],gate,[6,5])
    assert not crosses_gate([.51,.5],[.49,.5],gate,[6,5])
    assert not crosses_gate([.49,.9],[.51,.9],gate,[6,5])
    assert not crosses_gate([.51,.5],[.52,.5],gate,[6,5])


def test_complete_route_without_finish_crossing_cannot_count_lap():
    detector=LapDetector(0)
    for progress in np.arange(.01,1,.01):
        assert not detector.advance(float(progress))[1]
    assert not detector.advance(.01,finish_crossed=False)[1]
    assert detector.next_checkpoint == 1


def test_skipping_checkpoint_cannot_count_lap():
    detector=LapDetector(.3)
    detector.travelled=1  # Even accumulated distance cannot replace ordered gates.
    for progress in np.arange(.31,1,.01):
        assert not detector.advance(float(progress))[1]
    assert not detector.advance(.01)[1]


def test_off_track_observation_preserves_accepted_progress():
    engine=RaceEngine(CARS[:1],PATH)
    engine.update(Telemetry(0,[Position(1,*PATH.point_at(.1)[:2])]))
    before=engine.snapshot()[0]
    engine.update(Telemetry(.05,[Position(1,0,0)]))
    after=engine.snapshot()[0]
    assert after['status']=='OFF_TRACK'
    assert after['progress']==before['progress']
    assert after['total_progress']==before['total_progress']
    assert after['lap']==0


def test_vision_frames_to_mask_laps_and_sorted_leaderboard():
    source=VisionDemoInput(CARS,PATH)
    engine=RaceEngine(CARS,PATH)
    # Actual rendered markers are decoded, calibrated and fed to race processing.
    for index in range(901):
        t=index*.05
        engine.update(source.read(t,0 if index==0 else .05))
    rows=engine.snapshot()
    assert all(row['lap']>=1 for row in rows)
    assert [row['total_progress'] for row in rows]==sorted((r['lap']+r['progress'] for r in rows),reverse=True)
    assert [row['position'] for row in rows]==[1,2,3,4]


def test_asset_and_compact_leaderboard_endpoints():
    with TestClient(app) as client:
        track=client.get('/api/track').json()
        assert track['map_sample']
        for filename,url in track['assets'].items():
            response=client.get(url)
            assert response.status_code==200
            if filename.endswith('.png'): assert response.content.startswith(b'\x89PNG')
            if filename.endswith('.csv'):
                coordinates = list(csv.DictReader(io.StringIO(response.text)))
                assert len(coordinates) == len(PATH.points)
                assert float(coordinates[0]['progress']) == 0
        assert client.get('/api/track/assets/not-a-file').status_code==404
        rows=client.get('/api/leaderboard').json()['cars']
        assert len(rows)==4
        assert all(row['total_progress']==pytest.approx(row['lap_number']+row['track_progress']) for row in rows)
