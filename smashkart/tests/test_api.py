import time
from fastapi.testclient import TestClient
from backend.main import app


def test_api_websocket_controls_and_missing_video():
    with TestClient(app) as client:
        assert client.get('/health').json()['status']=='ok'
        assert len(client.get('/api/cars').json())==4
        assert len(client.get('/api/track').json()['centreline'])>100
        with client.websocket_connect('/ws/race') as ws:
            assert ws.receive_json()['source']=='simulation'
            client.post('/api/race/start')
            time.sleep(.2)
            moving=client.get('/api/race').json()
            assert moving['race_time']>0
            assert len(moving['cars'])==4
            assert all(c['visible'] for c in moving['cars'])
            client.post('/api/race/pause')
            frozen=client.get('/api/race').json()
            time.sleep(.1)
            assert client.get('/api/race').json()['race_time']==frozen['race_time']
            client.post('/api/race/start')
            time.sleep(.1)
            assert client.get('/api/race').json()['race_time']>frozen['race_time']
            assert client.post('/api/race/speed',json={'multiplier':5}).status_code==200
            assert client.post('/api/race/speed',json={'multiplier':100}).status_code==422
            assert client.post('/api/source/invalid').status_code==400
            assert client.post('/api/source/video').status_code==503
            assert client.get('/api/race').json()['source']=='simulation'
            reset=client.post('/api/race/reset').json()
            assert reset['status']=='ready' and reset['race_time']==0
            assert all(c['lap']==0 and c['last_lap_ms'] is None for c in reset['cars'])
        # A fresh WebSocket receives the current state immediately.
        with client.websocket_connect('/ws/race') as ws:
            assert ws.receive_json()['status']=='ready'
        assert client.get('/api/camera/frame').headers['content-type']=='image/jpeg'
        assert client.get('/api/markers/1').headers['content-type']=='image/png'
        assert client.get('/api/markers/100').status_code==400
