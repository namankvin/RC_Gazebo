# Naman's camera and integration work

This deliverable owns camera/video/Gazebo acquisition, ArUco IDs and pixel
centres, camera-to-map calibration, diagnostics, and the backend/browser
handoff. The updated assignment also includes fixed map/mask/red-centerline
assets, checkpoint/finish lap validation and leaderboard output, now implemented
in [TRACK_WORKFLOW.md](TRACK_WORKFLOW.md). That assignment supersedes the earlier
split. Vedant's projection/progress/jump improvements and follow-up safety fixes
are integrated. See [COMPLETION.md](COMPLETION.md) for the final workflow.

## Demonstrate without hardware

```sh
cd ~/RC_Gazebo/smashkart
./scripts/run_demo.sh
```

Open http://localhost:8000 and select **Synthetic camera (ArUco)**. Unlike the
original position simulator, this source draws actual tag images, detects them
with OpenCV, maps the detected pixel centres, and sends those recovered
positions into the current race processor. Open **Camera**, then **Camera setup
& calibration** to see the tag IDs, mapped observations, processing time and
frame resolution. Start the race to see those detections move.

Tags are deliberately spaced out on the initial demo frame. This is a rolling
demonstration, not a standing-grid start. Tags remain upright in this synthetic
input; real heading is obtained from each marker's corner orientation. Tag
overlap can cause missing detections, just as it can in a real camera.

## Four-point calibration

1. Select an input, pause the race, and open **Camera setup & calibration**.
2. Press **Capture reference**. This freezes one image for clicking; the source
   itself can continue acquiring frames. The calibration image excludes detection
   annotations for image inputs and is undistorted if intrinsics were supplied.
3. Click four surveyed points in perimeter order. They must form a convex
   quadrilateral. Do not click four arbitrary bends or collinear points.
4. Enter the corresponding normalized map X/Y for each point. The defaults are
   footprint corners `(0,0), (1,0), (1,1), (0,1)`. Only use those defaults when the
   clicked points actually correspond to those four corners.
5. Press **Save calibration**. Race timing is cleared to avoid mixing coordinate
   systems. Start a fresh race after verification.
6. Click another surveyed point on the reference image. Its mapped X/Y appears
   below the image. Check several independent locations, not just the four fitted
   points. Export JSON to share or back up the calibration.

For practice in Synthetic camera mode, use the known image coordinates:

| Point | Pixel X | Pixel Y | Map X | Map Y |
|---|---:|---:|---:|---:|
| 1 | 300 | 85 | 0 | 0 |
| 2 | 980 | 85 | 1 | 0 |
| 3 | 980 | 637 | 1 | 1 |
| 4 | 300 | 637 | 0 | 1 |

Pixel `(640,361)` should map to `(0.5,0.5)`. These numbers describe the synthetic
image, not a future physical-camera calibration.

Default profiles are stored separately for simulation, synthetic vision, video,
Gazebo and physical camera as `backend/config/calibration.<source>.local.json`.
They survive backend restarts and are ignored by Git. Calibrating a synthetic
input does not overwrite the physical-camera profile. If explicitly set,
`SMASHKART_CALIBRATION` supplies a shared file for the real image inputs; saving
calibration updates that file. Use the per-source defaults unless sharing is
intentional.

Saved profiles include `[width,height]`. A changed camera resolution blocks
mapped positions with an actionable error until calibration is updated. Acquisition
and reference capture remain available so you can recalibrate. That reference is
unrectified, and the browser drops the old intrinsics; import matching intrinsics
for the new resolution if lens correction is required.
Repeated/collinear/crossed/nonfinite points and wrong-source saves are rejected.
Changing calibration during a running race returns a conflict; pause first.
Saving is atomic, so invalid updates cannot overwrite the previous good profile.

## Physical camera and video

Use the Camera device field (usually 0) and **Connect camera**. macOS may require
permission for Terminal/Python. The capture worker keeps only the latest frame;
the backend does not wait for each blocking device read. A stream with no recent
frames becomes disconnected. No physical camera was available for hardware
verification, so device permissions, exposure and tag readability remain field
checks.

For video, type a path readable by the machine running the backend and choose
**Open video**. This is a local file path, not a browser upload or URL. Existing
`SMASHKART_VIDEO` / `SMASHKART_CAMERA` environment defaults still work. Video
follows the race clock, pauses with it, and reports end-of-file without looping.
Use Reset to replay.

Generate repeatable test footage and known coordinate samples:

```sh
cd ~/RC_Gazebo/smashkart
PYTHONPATH=. .venv/bin/python scripts/generate_vision_demo.py
```

This writes `data/generated/vision-demo.avi`, `.calibration.json` and `.jsonl`.
Enter the full `.avi` path in Camera setup, then import its calibration JSON.
The JSONL is ground-truth sample input for Vedant's algorithm. Generated files
are ignored by Git; teammates can reproduce them using the script.

## Lens distortion and raised track sections

An imported calibration may optionally include `camera_matrix` (3×3) and
`distortion_coefficients` (OpenCV format). Frames are undistorted before marker
detection, preview and homography mapping, so the reference clicks must be in
that same undistorted image. Intrinsic estimation from a checkerboard and
hardware-specific global-shutter/exposure setup are not automated here.

One planar homography cannot compensate the raised bridge or tag height above
the track. Those need physical validation and possibly height-specific mapping.
Moving the camera, changing its crop/resolution, or changing undistortion settings
requires verifying/repeating calibration.

## ArUco identity and orientation

Use `DICT_4X4_50`, IDs in `backend/config/cars.json`. Print `/api/markers/1`
through `/api/markers/4` with their white margin. Unknown IDs are displayed in
diagnostics but not forwarded as cars. Duplicate occurrences of the same ID in
one frame are treated as ambiguous and not forwarded. Missing cars are omitted
from that observation packet; no predicted positions are silently fabricated.

Heading follows the transformed top marker edge from corner 0 to corner 1,
positive from map +X toward map +Y. Align that reference consistently on cars,
or have the downstream adapter apply a known mounting offset.

## Coordinate handoff and optional processor replacement

`GET /api/telemetry` and `WS /ws/telemetry` expose mapped observations **before**
the race engine performs track validation, progress, laps or ranking:

```json
{
  "source": "vision_demo",
  "connected": true,
  "telemetry": {
    "timestamp": 12.35,
    "cars": [{"id": 1, "x": 0.42, "y": 0.63, "heading": 35.0, "visible": true}]
  }
}
```

- Positions use normalized map coordinates; out-of-map positions are not clamped.
  The default processor applies the fixed map mask and acceptance policy.
- Timestamp is seconds on the race clock, excluding pauses. Source switches,
  resets and calibration changes reset the clock and processor. Packets while
  paused can have equal timestamps. The processor must not divide by zero or
  treat a reset as forward time.
- Unknown and ambiguous marker IDs never become valid car IDs.
- Missing tags yield an empty/reduced observation set. Handling loss, rejection,
  reacquisition, jumps and laps belongs to the race processor.
- Race output for the website remains on `GET /api/race` / `WS /ws/race`.

The default processor now owns map-mask and checkpoint/lap/leaderboard behavior.
A whole-processor replacement must preserve those rules and the dashboard contract.
For Vedant’s narrower progress work, replace/adapt `TrackPath.project` instead.
An optional whole-processor replacement without editing capture/frontend code:

```sh
export SMASHKART_RACE_PROCESSOR=backend.vedant.adapter:RaceProcessor
./scripts/run_demo.sh
```

The class receives `(cars, path)` and implements:

```python
def update(self, telemetry): ...  # backend.models.schemas.Telemetry
def reset(self): ...
def snapshot(self): ...          # list of dashboard car dictionaries
```

`backend/integration.py` defines this boundary. Vedant can wrap his own modules
in that small adapter. Use the existing engine's `snapshot()` output as the
dashboard contract: identity/color/name, x/y/heading/visibility/status, position,
completed lap/progress, lap timings in milliseconds, speed in m/s, leader/ahead
gap milliseconds, lap-gap counts and estimation flags. Do not put camera or
calibration logic inside his race processor.

## New endpoints

| Endpoint | Purpose |
|---|---|
| GET `/api/telemetry` | Raw mapped observations and vision diagnostics |
| WS `/ws/telemetry` | Live observation handoff |
| GET `/api/calibration` | Selected input's current profile and persistence status |
| POST `/api/calibration` | Validate, persist and apply a profile while paused |
| POST `/api/calibration/map` | Map independent test pixels using the active profile |
| GET `/api/camera/frame?raw=true` | Unannotated reference image |
| POST `/api/source/vision_demo` | Start image-based synthetic ArUco input |
| POST `/api/source/video` | Optional JSON `{"video_path":"/path/clip.avi"}` |
| POST `/api/source/camera` | Optional JSON `{"camera_device":0}` |

## Verification

Run `.venv/bin/python -m pytest -q`, then `npm run build` in `frontend`.
With the server running, run `DEMO_URL=http://127.0.0.1:8000 npm run test:vision`
from `frontend`. After generating the sample clip above, run
`DEMO_URL=http://127.0.0.1:8000 npm run test:video` for import, detection, video
end/reset and invalid-input recovery. Existing `npm run test:e2e` verifies the race
dashboard (run it before the video test, which sets a valid video source path).
Vision tests exercise perspective-warped ArUco images, unknown/duplicate IDs,
calibration validation/persistence, raw telemetry, replaceable processor loading,
and a mocked physical capture device. Physical camera hardware remains untested.
