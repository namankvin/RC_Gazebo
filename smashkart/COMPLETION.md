# Complete software workflow — 11 October 2026

The current track was replaced by Track 2 SK on 13 October. See
[TRACK_UPDATE.md](TRACK_UPDATE.md) for the new geometry, calibration and evidence.

The fixed map, mask, ordered centerline/coordinates, ArUco detection, calibration,
track validation, projection, progress limits, checkpoints, lap counting, timing,
leaderboard and live website are implemented. This update completes the review
fixes on top of Vedant's commit `b075b13` and adds a native moving-tag Gazebo demo.

## Start the website

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_demo.sh
```

Stop any old backend first. Open http://localhost:8000. Use Simulation at 5× to
show races quickly, or Synthetic camera (ArUco) to decode actual generated tag
images. Camera setup supports video paths, camera devices and per-input
calibration. Track map, mask & checkpoints exposes the images, manifest and
shareable coordinate CSV. All positions share one normalized map coordinate system.

## Safety and recovery rules

- Speed checks apply to both detected physical displacement and route progress.
  Projection may select another plausible crossover branch but cannot select a
  distant, worse match just to fit the allowed progress interval.
- Repeated/out-of-order timestamps do not advance progress. Nonfinite timestamps
  and positions/headings are ignored instead of corrupting the JSON stream.
- No accepted observation for more than the tracking gap enters recovery. Rejected
  detections cannot clear recovery. Leaving the mask also invalidates previous
  checkpoint/lap credit while retaining already completed laps.
- Recovery requires an unambiguous, continuity-compatible position. It re-arms
  route/checkpoint validation without counting an unseen finish crossing or time.
  If a car appears much farther along after a loss it stays withheld until a safe
  match is available; Reset starts a new race if the operator wants to reinitialize.
- Initial ambiguous crossover detections are withheld. A first partial circuit
  only arms the finish; a complete subsequent circuit earns a lap. Cars initialized
  in the first 2.5% start zone are treated as a standing grid near the finish.
- CP1 → CP2 → CP3 and a forward finite finish-segment crossing are required.
  Ranking is completed laps + accepted fractional progress, with car ID tie-breaks.

These environment settings are read at backend startup:

```sh
export SMASHKART_MAX_SPEED_MPS=8
export SMASHKART_POSITION_TOLERANCE_M=0.03
export SMASHKART_TRACKING_GAP_S=1
```

The tolerance is metres of camera/matching uncertainty, not permission to jump a
fixed percentage per frame. Measure real vehicle speed and calibration noise
before tuning. Excessive tolerances undermine jump protection. `.env.example`
documents the values; the launchers do not automatically source a `.env` file.

## Native moving-car Gazebo demonstration

**One-command launch:** `./scripts/run_simulation.sh` starts the website and
Gazebo, loads virtual calibration and opens a running camera race. See
[SIMULATION.md](SIMULATION.md) for the walkthrough. The two-terminal procedure
below remains available for manual setup.

The existing static world remains available. The new demo creates four kinematic
models carrying actual black/white `DICT_4X4_50` tags and moves them through native
Gazebo pose services. The Gazebo sensor renders the scene; the application receives
its real camera frames and detects the tags. Positions are not copied into race
processing from the motion generator.

Requires the matching `gz sim` and Python transport/message bindings installed
in this environment. Use two terminals:

```sh
# Terminal 1: website on the demo's isolated Gazebo transport partition.
cd ~/RC_Gazebo/smashkart
GZ_PARTITION=smashkart-race ./scripts/run_demo.sh
```

```sh
# Terminal 2: native world and motion synchronized with the website race clock.
cd ~/RC_Gazebo/smashkart
PYTHONPATH=. .venv/bin/python scripts/run_gazebo_race.py \
  --backend http://127.0.0.1:8000 --seconds 3600
```

Wait for “Gazebo race camera ready”. On the website select Gazebo camera, open
Camera setup & calibration, and import
`data/generated/gazebo-race/calibration.json`. Start race, then open Camera.
Pause/Reset synchronize the scripted motion through the backend race clock.
Ctrl+C stops the world and its pose worker. Do not run a second native race world
on the same partition. Ordinary simulation/video inputs still work independently.

Tags stay upright on a known 0.52 m plane above the bridge, with an analytically
computed virtual-camera calibration. They may occlude each other; missing tags
are reported and are not replaced with invented positions. This is a camera and
race-processing demonstration, not wheel physics, collisions, autonomous driving,
or a measured physical-track calibration.

Standalone verification (does not require the website):

```sh
PYTHONPATH=. .venv/bin/python scripts/run_gazebo_race.py --verify --seconds 65
```

This requires all four IDs to be detected moving and every car to complete at
least one validated lap. Evidence is saved in `verification/gazebo-race-results.json`,
`gazebo-race-camera.jpg` and the run output. The optional frontend `test:gazebo`
checks native camera display/calibration with a running world/backend.

## Reproduce the other verification

```sh
.venv/bin/python -m pytest -q
PYTHONPATH=. .venv/bin/python scripts/generate_vision_demo.py --seconds 8
cd frontend
npm run build
DEMO_URL=http://127.0.0.1:8000 npm run test:e2e
DEMO_URL=http://127.0.0.1:8000 npm run test:track
DEMO_URL=http://127.0.0.1:8000 npm run test:vision
DEMO_URL=http://127.0.0.1:8000 npm run test:video
```

Start a fresh backend before the dashboard test: its missing-video check expects
no previously configured video path. The video test sets one. The tests cover
normal races as well as invalid updates, recovery, calibration persistence,
recorded footage and responsive browser rendering. Saved real calibration profiles
and generated media remain local and are excluded from Git.

## Physical work still required

The physical track must supply its measured fixed map/mask/centerline, actual
camera calibration, tag placement and recorded footage. The sample mask is projected from CAD fitted to the requested footprint;
compare it against the physical road boundary. One planar transform cannot resolve arbitrary car/tag
heights at the raised bridge; validate height effects and branch ambiguity in the
real setup. Real camera permission, exposure and optics remain hardware checks.
Software test completion cannot substitute for those measurements.
