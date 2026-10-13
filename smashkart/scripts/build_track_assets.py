"""Build reproducible sample track assets from the existing traced circuit.

For the physical track use --image and --centreline with a surveyed map and a
JSON list of ordered normalized points. The image must show a light road on
a dark background; --threshold controls segmentation. Output is reviewed before
deployment, never extracted automatically from a live camera.
"""
import argparse
import csv
import json
from pathlib import Path
import cv2
import numpy as np
from backend.tracking.path import TrackPath
from backend.tracking.track_assets import finish_gate

root = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--image', type=Path)
parser.add_argument('--centreline', type=Path)
parser.add_argument('--threshold', type=int, default=127)
parser.add_argument('--width-m', type=float, default=.35)
parser.add_argument('--output', type=Path, default=root / 'backend/config/track_assets')
args = parser.parse_args()
if bool(args.image) != bool(args.centreline):
    parser.error('--image and --centreline must be provided together.')
if not 0 <= args.threshold <= 255 or not 0 < args.width_m < 2:
    parser.error('Use a threshold in 0–255 and width in (0,2) metres.')
config = json.loads((root / 'backend/config/track.json').read_text())
config.pop('assets_dir', None)
if not args.image and config.get('asset_source_image'):
    args.image = root.parent / config['asset_source_image']
if args.centreline:
    config['centreline'] = json.loads(args.centreline.read_text())
path = TrackPath(config)
if args.image:
    image = cv2.imread(str(args.image))
    if image is None: parser.error('Cannot read the fixed image.')
else:
    image = np.full((1047, 1280, 3), 25, np.uint8)
height, width = image.shape[:2]
pixels = np.round(path.points * [width-1, height-1]).astype(np.int32)
if not args.image:
    thickness = round(args.width_m / path.dimensions[0] * (width-1))
    cv2.polylines(image, [pixels], True, (220, 220, 220), thickness, cv2.LINE_8)
_, mask = cv2.threshold(cv2.cvtColor(image, cv2.COLOR_BGR2GRAY), args.threshold, 255, cv2.THRESH_BINARY)
if any(mask[y, x] == 0 for x, y in pixels):
    parser.error('Some centerline points fall outside the white road. Correct image/threshold/points.')
overlay = image.copy()
cv2.polylines(overlay, [pixels], True, (0, 0, 255), 3, cv2.LINE_AA)
gate = finish_gate(path.points, path.dimensions, args.width_m * 1.2)
checkpoints = []
for progress in [0, .25, .5, .75]:
    x, y, _ = path.point_at(progress)
    checkpoints.append(dict(progress=progress, x=x, y=y))
    location = tuple(np.round(np.array([x,y])*[width-1,height-1]).astype(int))
    cv2.circle(overlay, location, 8, (0,255,255), -1)
    cv2.putText(overlay, 'FINISH' if progress == 0 else f'CP{len(checkpoints)-1}',
                (location[0]+12,location[1]+20), cv2.FONT_HERSHEY_SIMPLEX, .55, (0,255,255), 2)
cv2.line(overlay, tuple(np.round(np.array(gate['a'])*[width-1,height-1]).astype(int)),
         tuple(np.round(np.array(gate['b'])*[width-1,height-1]).astype(int)), (255,255,0), 4)
manifest = dict(name=config['name'], dimensions_m=config['dimensions_m'], image_size=[width,height],
    provenance=config.get('asset_provenance') if config.get('asset_source_image') and args.image == root.parent/config['asset_source_image'] else ('Physical map supplied by operator' if args.image else 'Sample map rendered from existing traced Gazebo centreline; road width is approximate.'),
    sample=not bool(args.image) or bool(config.get('asset_source_image') and args.image == root.parent/config['asset_source_image']), threshold=args.threshold, road_width_m=args.width_m,
    finish_line=gate, checkpoints=checkpoints,
    centreline=[dict(index=i,x=float(p[0]),y=float(p[1]),progress=float(path.cumulative[i]),
                    distance_m=float(path.cumulative[i]*path.length)) for i,p in enumerate(path.points)])
args.output.mkdir(parents=True, exist_ok=True)
for name, data in [('map.png',image),('mask.png',mask),('centerline.png',overlay)]:
    if not cv2.imwrite(str(args.output/name),data): raise RuntimeError(f'Cannot write {name}')
(args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
with (args.output/'centerline_coordinates.csv').open('w',newline='') as stream:
    writer = csv.writer(stream, lineterminator='\n')
    writer.writerow(['index','x_normalized','y_normalized','pixel_x','pixel_y','distance_m','progress'])
    for point in manifest['centreline']:
        writer.writerow([point['index'],point['x'],point['y'],round(point['x']*(width-1),3),
            round(point['y']*(height-1),3),point['distance_m'],point['progress']])
print(f'Wrote fixed map, binary mask, red centerline and ordered checkpoints to {args.output}')
