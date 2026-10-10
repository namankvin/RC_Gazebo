"""Optional native Gazebo check. Run from smashkart with PYTHONPATH=."""
import json
import os
from pathlib import Path
import time
import cv2
import numpy as np
os.environ.setdefault('GZ_IP', '127.0.0.1')
os.environ.setdefault('GZ_PARTITION', 'smashkart')
from backend.inputs.gazebo_input import GazeboInput

root=Path(__file__).resolve().parents[1]
cars=json.loads((root/'backend/config/cars.json').read_text())
track=json.loads((root/'backend/config/track.json').read_text())
source=GazeboInput(cars,track['calibration'])
deadline=time.monotonic()+12
while time.monotonic()<deadline:
    source.read(0,0)
    if source.connected and source.frame_jpeg:
        break
    time.sleep(.1)
assert source.connected and source.frame_jpeg, source.error
frame=cv2.imdecode(np.frombuffer(source.frame_jpeg,np.uint8),cv2.IMREAD_COLOR)
assert frame.shape==(720,1280,3)
(root/'verification/gazebo-overhead.jpg').write_bytes(source.frame_jpeg)
result={'connected':True,'topic':source.topic,'shape':list(frame.shape),'detections':source.detections}
source.close()
unavailable=GazeboInput(cars,track['calibration'],topic='/smashkart/nonexistent_camera')
assert unavailable.read(0,0).cars==[]
assert not unavailable.connected and unavailable.error
result['missing_topic_returns_disconnected_without_crash']=True
unavailable.close()
(root/'verification/gazebo-results.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
