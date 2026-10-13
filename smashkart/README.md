# SmashKart Live Tracker

**Watch the complete native camera simulation:** run `./scripts/run_simulation.sh`.
It opens a calibrated Gazebo race automatically. See [SIMULATION.md](SIMULATION.md)
for controls, optional 3D view and verification.
The default scenario now includes repeatable overtakes and live pass messages
beside the changing leaderboard; use `--scenario steady` for the previous demo.

A working local race-control prototype for the existing RC_Gazebo circuit. Four
deterministic simulated karts feed the same position interface used by Gazebo,
video and physical-camera inputs. All leaderboard values come from the backend.

The completed camera/calibration/integration workflow is documented in
[CAMERA_SETUP.md](CAMERA_SETUP.md), including the image-based **Synthetic camera
(ArUco)** source, browser calibration, reproducible video fixtures, and Vedant's
processor handoff. The updated assignment adds fixed map/mask/centerline assets, checkpoint laps and
leaderboard output: see [TRACK_WORKFLOW.md](TRACK_WORKFLOW.md). Projection, jump validation and marker recovery are now hardened and tested.
See [COMPLETION.md](COMPLETION.md) for the complete workflow and native moving-tag Gazebo demo.

## Run tomorrow's demonstration

Dependencies are installed in this checkout. From a terminal:

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_demo.sh
```

Open **http://localhost:8000**. This command builds the React dashboard and serves
it with FastAPI in one process. Gazebo is optional. Stop with Ctrl+C. If a server
is already using port 8000, stop that server before launching another copy.

1. Confirm **SIMULATION CONNECTED**.
2. Press **Start race**. Four uniquely colored karts move around the traced track.
3. Select **5×** to show completed laps in about six real seconds; use **1×** for
   normal motion. Simulated laps take roughly 22–28 seconds of race time.
4. Watch changing order, last/best laps, gaps to the leader and interval ahead.
5. Click a timing row or kart marker to select it. Keyboard Enter also selects.
6. **Pause**, **Resume race** and **Reset** control the shared backend session.
7. **Camera** shows a clearly labelled synthetic ArUco view in simulation.
8. For the actual Gazebo camera, launch the Gazebo server below, choose
   **Gazebo camera**, then open **Camera**. Switching source resets the race.

Simulation remains available when Gazebo or a real camera is absent. Refreshing
the browser reconnects to the existing session without resetting it.

## Architecture

```text
                  Gazebo overhead / physical camera / video
                                    |
                             OpenCV ArUco detector
                                    |
                            Four-point homography
                                    |
 Simulator -----------------> Telemetry(timestamp, positions)
                                    |
                       Track projection + race engine
                          order / laps / checkpoints
                                    |
                            FastAPI REST + WebSocket
                                    |
                      React dashboard: map + timing tower
```

The race engine accepts `Telemetry` containing only timestamped IDs, normalized
positions, headings and visibility. It imports neither OpenCV nor Gazebo nor
the simulator. Replacing the source preserves the race engine and dashboard.

```text
smashkart/
  backend/
    main.py                 FastAPI and session controller
    config/                 car identities, circuit, calibration
    models/schemas.py       shared telemetry dataclasses
    inputs/                 simulator, native Gazebo, video, physical camera
    tracking/               ArUco, homography, image pipeline, track projection
    race/                   laps, checkpoint history, ordering and time gaps
  frontend/                 React + TypeScript + Vite
  scripts/                  demo, backend, frontend, Gazebo verification
  tests/                    race, vision, video and API tests
  verification/             browser results, measurements and captured images
```

The original SDF, mesh and Gazebo launch scripts remain one directory above.
The mesh is unchanged and is byte-identical to the supplied `Tracl PPT.stl`.

## Requirements

- macOS with the existing Gazebo Harmonic / Sim 8 installation for Gazebo mode.
- Python 3.11+; this checkout was tested with Homebrew Python 3.14.8.
- Node.js 20.19+ or 22.12+, npm, and a modern browser.
- `gz.transport13` and `gz.msgs10` Python bindings only for Gazebo mode. They
  must match the Python interpreter used by the virtual environment.
- No ROS, database, cloud service or physical camera is needed for the demo.

## Installation on a fresh checkout

```sh
cd ~/RC_Gazebo/smashkart
# Homebrew's installed Gazebo Python bindings are visible through system packages.
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install -r requirements.lock.txt
cd frontend
npm ci
cd ..
./scripts/run_demo.sh
```

`requirements.lock.txt` records the tested Python versions; `requirements.txt`
lists supported dependency ranges. `frontend/package-lock.json` locks frontend
dependencies. For simulation on a machine without Gazebo, an ordinary virtual
environment also works. Gazebo imports are isolated and optional.

## Run backend and frontend separately

If frontend startup reports a missing `@rollup/rollup-darwin-arm64` package,
check `node -p process.arch` in the terminal you use to launch the demo. Native
Apple Silicon Node needs arm64 packages; dependencies installed using Intel
Node may contain only x64 binaries. Reinstall using that same terminal:

```sh
cd ~/RC_Gazebo/smashkart/frontend
npm ci --include=optional
```

The lockfile contains both Mac architectures and should be preserved. Use the
same Node architecture for installing dependencies and launching/building the
frontend. The frontend was additionally verified with native arm64 Node 24.14.0.

Terminal 1:

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_backend.sh
```

Terminal 2:

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_frontend.sh
```

Open **http://localhost:5173**. Vite proxies `/api`, `/health` and `/ws` to the
backend on port 8000. Backend API documentation is at **http://localhost:8000/docs**.
The backend also serves a previously built dashboard at port 8000.

## Run Gazebo

Terminal 3, from the original project root:

```sh
cd ~/RC_Gazebo
./scripts/run_server.sh
```

Optional GUI in another terminal:

```sh
cd ~/RC_Gazebo
./scripts/run_gui.sh
```

The scripts default to `GZ_IP=127.0.0.1` and `GZ_PARTITION=smashkart`. This avoids
the VPN-interface issue encountered on this Mac. Backend and server must use
the same partition. Explicit environment overrides are preserved.

Verify the publisher in another terminal:

```sh
GZ_IP=127.0.0.1 GZ_PARTITION=smashkart gz topic -l
GZ_IP=127.0.0.1 GZ_PARTITION=smashkart gz topic -i -t /overhead_camera/image
cd ~/RC_Gazebo/smashkart
PYTHONPATH=. .venv/bin/python scripts/verify_gazebo.py
```

Actual verification: `gz.msgs.Image`, 1280×720 RGB frames received through native
Python transport, decoded and shown in the dashboard. No ROS or shell parsing
of large image messages is involved. The adapter throttles reception to 20 Hz
and uses the latest frame so processing cannot accumulate a frame queue.

### Track and camera geometry

- Independent STL inspection: 4,780 triangles, raw X/Y/Z dimensions
  14906.6743 / 650 / 7429.1824.
- Non-uniform CAD scale: 0.000449838768746146 / 0.000449838768746146 /
  0.000738493111373730.
- CAD Y-up rotated +90° about X. Track bounds are centered in world XY.
- Final world footprint: **6.7056 × 5.4864 m = 22 × 18 ft**.
- Track bottom is 0.02 m above the collision plane; top is about 0.3124 m.
- Fixed camera pose: `(0, 0, 3.6576)` m, pitch +π/2, yaw +π/2, downward.
- Horizontal FOV 2.1 rad, 1280×720, requested 30 FPS. The complete track,
  including the raised crossover, fits with margin. Actual wall-clock FPS
  depends on hardware; 30 FPS is a sensor setting, not a measured guarantee.
- Track is visual-only to avoid mesh-collision issues; ground has plane collision.

Full Gazebo context is in [../GAZEBO.md](../GAZEBO.md). The new independent
measurement is in `verification/geometry.json`; fresh capture is
`verification/gazebo-overhead.jpg`.

## Camera integration

1. Mount the global-shutter camera rigidly at about 12 ft, vertically downward,
   and ensure the entire footprint is visible. Set exposure short enough to
   avoid marker motion blur. OpenCV capture does not configure global-shutter
   hardware or vendor-specific exposure controls.
2. Print distinct `DICT_4X4_50` markers 1–4, retaining the white margin. PNGs are
   available at `/api/markers/1` through `/api/markers/4`. Mount flat on each kart,
   with the same marker edge pointing toward the front of every car.
3. Calibrate lens distortion if necessary, then calibrate the four-point mapping
   described below. Test marker size/readability across the entire circuit.
4. Set the capture device and calibration before launching the backend:

```sh
cd ~/RC_Gazebo/smashkart
export SMASHKART_CAMERA=0
export SMASHKART_CALIBRATION="$PWD/backend/config/my_calibration.json"
./scripts/run_demo.sh
```

5. Choose **Physical camera**, open **Camera** to inspect detections, then start
   the race. Grant macOS camera permission to the running terminal/Python if
   requested. Failed input changes return a useful error and preserve the
   previous source. Missing detections become `NOT_VISIBLE` after one race
   second; stale Gazebo streams become disconnected after two real seconds.

`CameraInput` uses `cv2.VideoCapture`. For a camera requiring a vendor SDK, change
only the capture adapter; keep `ImageTracker`, telemetry and race logic intact.
Each marker's four corners determine its centre and orientation. The homography
transforms the centre and orientation edge, so heading follows track axes.

Camera/Gazebo previews continue while timing is paused; video playback freezes
with the race clock. Simulation Camera is a synthetic drawing with real ArUco
detection overlays; it is not a Gazebo image and does not drive race state.

## ArUco configuration

`backend/config/cars.json` is the single mapping for simulation, detection and UI:

| Marker ID | Kart ID | Name | Color |
|---|---|---|---|
| 1 | 1 | K01 | Lime |
| 2 | 2 | K02 | Blue |
| 3 | 3 | K03 | Coral |
| 4 | 4 | K04 | Violet |

Unknown marker IDs are ignored. Detection is separate from timing. Four actual
generated markers were detected in a test image and in an encoded video fixture.

## Calibration

Calibration can now be captured, saved, exported and imported directly in the
dashboard's **Camera setup & calibration** panel. Per-input profiles persist
locally across restarts. See [CAMERA_SETUP.md](CAMERA_SETUP.md) for the workflow.

The default points are approximate alignment of the existing 1280×720 Gazebo
preview, not measured physical-camera calibration. For a new camera:

1. Pick four surveyed points around the circuit on the same plane, with a large
   quadrilateral encompassing the drivable area.
2. Record their camera pixel locations and corresponding normalized map
   locations in matching perimeter order: top-left, top-right, bottom-right,
   bottom-left. Correspondences matter more than those labels if the image is rotated.
3. Save JSON like the following, substituting measured coordinates:

```json
{
  "camera_points": [[300,85], [980,85], [980,637], [300,637]],
  "track_points": [[0,0], [1,0], [1,1], [0,1]]
}
```

4. Export `SMASHKART_CALIBRATION` to this file before starting the backend.
5. Move one known tag to surveyed locations and check that the mapped point
   follows the track. Check finish-line crossing direction and lap completion.

`cv2.getPerspectiveTransform` creates the homography. Singular calibration is
rejected. Coordinates use x rightward, y downward, and a normalized footprint
of 0–1. Heading is degrees from the positive x axis, positive toward image y.

The raised crossover is not coplanar. One homography cannot remove its parallax;
a physical system needs height-aware mapping or separate bridge calibration.
Lens undistortion is another pre-processing step to add for a wide-angle lens.

## Video mode

```sh
cd ~/RC_Gazebo/smashkart
export SMASHKART_VIDEO="/path/to/overhead_recording.mp4"
export SMASHKART_CALIBRATION="$PWD/backend/config/my_calibration.json"
./scripts/run_demo.sh
```

Choose **Video file**, then **Start race**. The source seeks using race time,
processes decoded frames through ArUco/homography and sends the same telemetry.
Pause freezes playback; reset reopens it. End-of-file displays a disconnected
message; there is no automatic loop that could create false race laps.

## Timing logic

The centreline was manually traced from the actual overhead image, including
the serpentine sections and crossover, then smoothed and densely sampled. Its
scaled length is approximately 34 m. It is a prototype route, not a surveyed
racing line. Simulation assigns distinct base paces and deterministic sine-wave
variation to create gains, losses and occasional overtakes. Simulator data
contains positions only; the engine computes every displayed lap and gap.

- **Progress:** Project onto the closest line segment using physical dimensions
  for distance. Accumulated segment length gives progress 0–1. Recent progress
  restricts candidate segments and disambiguates crossover branches.
- **Noise:** Reject reverse jitter and forward jumps above 0.12 lap. Observations
  more than 0.55 m from an eligible segment are rejected. These thresholds are
  prototype settings and should be tuned for real speeds and detection rates.
- **Order:** Sort by accumulated forward track distance, with ID as a stable tie
  breaker. Completed laps and within-lap progress determine race order.
- **Laps:** Accept the positive 1→0 finish wrap only after at least 0.8 lap of
  observed forward travel. Interpolate the exact crossing between observations.
  Reverse movements cannot create a lap. The UI displays completed laps (zero
  on the grid), current lap time, last lap and personal best.
- **Timing validity:** Simulation uses a compact rolling grid beside the start
  line. A camera acquisition away from that grid arms timing at the next finish;
  a partial acquired lap cannot become a personal best. After lost visibility,
  re-anchor without inventing missed laps or including an incomplete lap in best.
- **Checkpoints:** 40 progress checkpoints per lap, indexed by absolute race
  distance. Record interpolated timestamps, retaining the latest 400 per kart.
- **Gaps:** Compare the most recent checkpoint shared by front and trailing kart.
  Gap equals the trailing crossing timestamp minus the front crossing timestamp.
  Until a common checkpoint exists, estimate along-track distance over reference
  speed and display **≈**. Actual timed gaps display **+**. A full lap of distance
  separation displays **+1 LAP**, **+2 LAPS**, etc.
- **Pause:** All race timestamps use elapsed race time, excluding pauses.
  Speed multipliers change simulation time only. Resets clear all timing history.

## API

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service health |
| GET | `/api/race` | Current race state |
| GET | `/api/cars` | Car identities and tag mappings |
| GET | `/api/track` | Centreline, dimensions, calibration |
| POST | `/api/race/start` | Start or resume |
| POST | `/api/race/pause` | Freeze race clock |
| POST | `/api/race/reset` | Reset selected source and race |
| POST | `/api/race/speed` | JSON `{"multiplier": 1}`; range 1–5, simulation only |
| POST | `/api/source/{source}` | simulation / gazebo / video / camera |
| WS | `/ws/race` | Race snapshots at approximately 20 Hz |
| GET | `/api/camera/frame` | Latest annotated JPEG / synthetic view |
| GET | `/api/markers/{id}` | Printable marker PNG, IDs 0–49 |

WebSocket messages include race status/time, source status/errors, normalized
car positions, headings, ranks, completed laps, lap timings, leader/ahead gaps,
gap estimation flags and detection metadata. Snapshots contain no internal
checkpoint objects. API controls operate the shared session for all clients.

## Hostability

For a single local or LAN deployment, build the frontend and serve it through
FastAPI. For a trusted LAN demo, pass `--host 0.0.0.0` to `run_demo.sh` and open
the Mac's LAN address on port 8000. There is no authentication in this prototype.

For separate hosts, set `VITE_API_URL` before building the frontend, and set
`SMASHKART_CORS` to the exact frontend origin on the backend. Serve both over
HTTPS/WSS through a reverse proxy. Run one backend worker: the race lives in
memory, and multiple workers would produce independent races. Restarting the
backend loses race history.

The physical camera and Gazebo adapter belong on a **local edge processor**.
Today the easiest option is to keep FastAPI at that edge and remotely expose
its HTTP/WebSocket service. A future hosted relay can accept this same telemetry
schema from the edge; that upload endpoint is not implemented yet. A cloud
backend alone cannot access the Mac's camera or Gazebo topic.

## Testing and recorded evidence

```sh
cd ~/RC_Gazebo/smashkart
.venv/bin/python -m pytest -q
cd frontend
npm run build
# One-time install for browser testing:
npx playwright install chromium
# With backend + frontend running:
npm run test:e2e
# Also verify native Gazebo camera in the browser, with Gazebo server running:
TEST_GAZEBO=1 npm run test:e2e
# Test the combined production deployment instead:
DEMO_URL=http://127.0.0.1:8000 TEST_GAZEBO=1 npm run test:e2e
```

Python tests cover lap crossing, jitter, checkpoint gaps, lapped gaps, crossover
projection, deterministic motion, missing visibility/reacquisition, homography,
real marker detection, encoded video playback, REST, WebSockets and controls.
Browser checks cover moving cars, completed laps, last/best times, order, both
gaps, row/map selection, pause/resume/reset, refresh reconnection, camera views,
mobile layout and unavailable-source recovery. Evidence is saved in
`verification/`, including actual dashboard screenshots and fresh Gazebo frames.

The optional native transport check validates reception and a nonexistent topic.
Gazebo SDF and XML validation passed. See `verification/RESULTS.md` for the
completed verification summary and any remaining limits.

## Current limitations

- Real physical camera hardware was unavailable; its capture adapter is
  implemented, but hardware exposure, optical calibration and moving physical
  markers have not been tested.
- Gazebo shows the existing static track. No moving Gazebo cars or ArUco-bearing
  vehicle models were added. Gazebo camera viewing/decoding is working; Gazebo
  car-to-detection race timing requires those models or a recorded marker scene.
- No vehicle physics, pit logic, race finish distance, official sector timing,
  persistence or race export. S1/S2/S3 labels are map references, not sector times.
- Timing is a prototype, not certified scoring. Brief checkpoint gaps represent
  recent split comparisons; they update when comparable crossings are available.
- The underpass can occlude markers. Long losses deliberately do not count unseen
  laps; a production system needs a defined missing-car/reacquisition policy.
- One planar homography and approximate preview calibration do not compensate
  bridge height, lens distortion or changing camera placement.
- Simulation Camera draws upright tags for a detector preview. The separate
  Synthetic camera source actually uses detected image positions as race input. Its visual
  orientation is synthetic; real marker headings are calculated from corners.
- Gazebo mesh collision remains intentionally absent; car physics would need
  separate collision geometry. The previous zip archive is unchanged and does
  not include the new software; use the actual folder for the demo.

## 60-second explanation

“SmashKart Live turns car positions into a live race-control dashboard. Today,
four simulated karts follow a route traced from our actual Gazebo track. Their
positions go into a Python race engine that determines order, detects valid
finish-line crossings, and records lap times. Forty checkpoints around the lap
let us compare when cars reached the same place, producing time gaps similar
to live motorsport timing. FastAPI streams those results to the website, where
we can follow each kart, pause the race and inspect its statistics. We also
receive the Gazebo overhead camera. When the physical global-shutter camera
arrives, ArUco tags identify the cars and calibrated image coordinates feed the
same engine, so the dashboard and timing logic stay in place.”

## Implementation references

- [Gazebo Transport 13 Python subscriptions](https://gazebosim.org/api/transport/13/python.html)
- [Gazebo transport environment variables](https://gazebosim.org/api/transport/13/envvars.html)
- [OpenCV ArUco detector](https://docs.opencv.org/4.13.0/d2/d1a/classcv_1_1aruco_1_1ArucoDetector.html)

[Complete software and moving-tag Gazebo guide](smashkart/COMPLETION.md) includes
tracking safety fixes, reproducible verification and physical-test requirements.
