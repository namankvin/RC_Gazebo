# Fixed map, mask, centerline, lap counting and leaderboard

This is Naman's updated scope, superseding the earlier division of work. ArUco
detection and calibration are already implemented; this update adds fixed map
assets, mask enforcement, finish/checkpoint lap validation and explicit leaderboard
output. The projection/continuity code supplies progress. Vedant's pushed improvements
and subsequent safety fixes are integrated; see [COMPLETION.md](COMPLETION.md)
for recovery, timestamp and speed rules and the native moving-tag Gazebo demo.

## Show the completed workflow

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_demo.sh
```

Open http://localhost:8000. Expand **Track map, mask & checkpoints** to switch
between the fixed map, black/white mask and red centerline. The centerline image
shows FINISH and CP1, CP2, CP3. Open the manifest link for ordered points with
their index, normalized coordinates, distance in metres and fractional progress.

Start Simulation at 5× to demonstrate completed laps and ranking. Alternatively
select **Synthetic camera (ArUco)** at 1×, open Camera, and start the race to
exercise actual tag-image detection → calibration → mask → progress → laps →
leaderboard. Synthetic car headings remain upright; camera positions are recovered
from marker images. The original simulation source uses generated positions.

## Coordinate contract and rules

- All map assets use the full track footprint. X increases right, Y down;
  normalized (0,0) is the image's top-left and (1,1) its bottom-right. Calibration
  maps camera pixels into this coordinate system, not into a cropped preview.
- `map.png` is a fixed grayscale road image; `mask.png` is thresholded to exactly
  0/255. The red overlay and checkpoint labels are drawn only in `centerline.png`
  and never contaminate the mask.
- A black-mask observation is marked OFF_TRACK and does not advance accepted
  progress or laps. An accepted observation's position must also pass the existing
  projection/continuity checks. Unknown/duplicate ArUco IDs remain rejected upstream.
- CP1, CP2, CP3 are ordered progress gates at 25%, 50%, 75% of route distance.
  FINISH is a finite segment normal to the start tangent. A lap requires all three
  gates in order, sufficient accepted route travel, progress wrap, and a physical
  segment crossing in the forward direction. Reverse crossings, line oscillation,
  incomplete circuits and crossings beyond the segment do not count.
- A car first detected partway around the circuit must complete a full valid
  circuit before earning a lap. The first partial finish crossing arms timing.
  Signal loss longer than one second re-arms route validation without inventing
  unobserved laps. Race Reset clears lap/checkpoint history.
- Ranking sorts descending by `completed_laps + accepted_progress`, with car ID
  breaking exact ties. Progress is a fraction in [0,1), not a percentage or point
  index. Off-track/missing cars retain their last accepted race progress.

`GET /api/leaderboard` returns `car_id`, `lap_number`, `track_progress`,
`total_progress`, `position`, `status`. The dashboard continues receiving full
timing and position data through `/api/race` and `/ws/race`.

## Assets and physical-track replacement

The checked-in `backend/config/track_assets/` is derived from **Track 2 SK** CAD
display triangles, with variable road width and a reviewed bridge route. It is
marked as a sample because CAD fitted to 22 × 18 ft is not a surveyed physical
boundary. `track.json` points to the preserved CAD map; rebuilding assets uses
that image rather than drawing an approximate constant-width road. Reproduce it:

```sh
PYTHONPATH=. .venv/bin/python scripts/build_track_assets.py --width-m .35
```

For a physical map, prepare an overhead image rectified to the surveyed footprint:
light road on dark background, no cars/labels/shadows in the segmentation image.
Supply an ordered JSON array `[[x,y], ...]` in normalized coordinates. Start the
array at FINISH; list points once in the driving direction, without repeating
the first point at the end. Configure surveyed `dimensions_m` in `track.json`.

```sh
PYTHONPATH=. .venv/bin/python scripts/build_track_assets.py \
  --image /absolute/path/rectified-map.png \
  --centreline /absolute/path/ordered-points.json \
  --threshold 127 --width-m 0.4 \
  --output backend/config/physical_track
```

Set `assets_dir` in `backend/config/track.json` to `physical_track`, restart the
backend and recalibrate the real camera. `--width-m` sets the finish segment's
width for imported images; the imported image itself determines road width.
Inspect mask, centerline coverage, checkpoint placement and driving direction
before racing. This tool thresholds a prepared map; it does not infer a safe
route automatically from an arbitrary photograph. Keep the old sample directory
for repeatable demonstrations.

A single image cannot distinguish the bridge's two heights. Ordered projection
continuity helps an already tracked car, but initial/reacquired branch identity
and height-induced calibration error still need field validation.

## Verification

Run `.venv/bin/python -m pytest -q`. This includes actual synthetic marker frames
through the mask/lap/leaderboard pipeline, direction/finite-line checks, checkpoint
skipping, off-track rejection, asset integrity and API output. In `frontend`, run
`npm run build`, then with the backend running:

```sh
DEMO_URL=http://127.0.0.1:8000 npm run test:e2e
DEMO_URL=http://127.0.0.1:8000 npm run test:track
DEMO_URL=http://127.0.0.1:8000 npm run test:vision
```

Physical camera/track testing remains required; the verified camera hardware path
uses a mock, plus real OpenCV detection on generated images and recorded video.
