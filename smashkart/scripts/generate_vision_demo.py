"""Create repeatable camera footage, calibration and raw-position samples."""
import argparse
import json
from pathlib import Path
import cv2
from backend.main import CARS, PATH
from backend.inputs.vision_demo import DEMO_CALIBRATION, VisionDemoInput, render_demo
from dataclasses import asdict

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--seconds', type=float, default=20)
parser.add_argument('--fps', type=int, default=20)
parser.add_argument('--output', type=Path, default=Path('data/generated/vision-demo.avi'))
args = parser.parse_args()
if not 0 < args.seconds <= 300 or not 1 <= args.fps <= 60:
    parser.error('Use seconds in (0, 300] and FPS in [1, 60].')
args.output.parent.mkdir(parents=True, exist_ok=True)
writer = cv2.VideoWriter(str(args.output), cv2.VideoWriter_fourcc(*'MJPG'), args.fps, (1280, 720))
if not writer.isOpened():
    raise SystemExit('OpenCV could not create the requested video.')
source = VisionDemoInput(CARS, PATH)
try:
    with args.output.with_suffix('.jsonl').open('w') as samples:
        for index in range(round(args.seconds * args.fps)):
            time = index / args.fps
            telemetry = source.simulator.read(time, 0 if index == 0 else 1 / args.fps)
            writer.write(render_demo(telemetry.cars, CARS, PATH))
            samples.write(json.dumps(asdict(telemetry)) + '\n')
finally:
    writer.release()
args.output.with_suffix('.calibration.json').write_text(json.dumps(DEMO_CALIBRATION, indent=2) + '\n')
print(f'Created {args.output.resolve()} and matching calibration/coordinate samples.')
