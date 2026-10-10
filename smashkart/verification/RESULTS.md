# Verification — 7 October 2026

## Completed

- Inspected the existing SDF, model metadata, launchers, mesh and prior overhead
  evidence. Preserved the track/world instead of rebuilding them.
- Independently parsed all 4,780 STL triangles: final footprint 6.7056 × 5.4864 m
  (22 × 18 ft), height 0.2924 m. Supplied STL and installed mesh are identical.
  Measurements: `geometry.json`.
- XML and SDF validation passed for model and complete world.
- Ran native Gazebo Sim 8.15.0 with Ogre2/Metal. Fixed local transport by using
  loopback instead of the VPN interface and one shared `smashkart` partition.
- Received actual 1280×720 images from `/overhead_camera/image` through the
  Python adapter and displayed them in the browser. Fresh frame:
  `gazebo-overhead.jpg`; topic evidence: `gazebo-topics.txt`; adapter results:
  `gazebo-results.json`.
- Inspected the fresh frame: complete track visible, centered, with crossover
  and margins. Camera SDF height 3.6576 m, pitch/yaw π/2, 30 Hz requested.
- Launched native Gazebo GUI; MinimalScene, ImageDisplay, EntityTree and world
  controls loaded. Nonfatal Qt layout and anti-aliasing warnings appeared.
- **9 Python tests passed**. Coverage includes lap validation, reverse jitter,
  timings, checkpoint and lapped gaps, deterministic crossover motion, visibility
  loss/reacquisition, four real ArUco markers, homography, encoded video, API,
  WebSocket reconnection, pause/resume/reset and missing-video errors.
  Output: `python-tests.txt`. A Starlette TestClient deprecation warning is
  nonfatal; the live browser tests exercise actual HTTP/WebSocket transport.
- Production frontend typecheck and build passed. Output: `frontend-build.txt`.
- **Browser end-to-end tests passed** for both separate development services
  (port 5173) and the final one-command combined deployment (port 8000).
  Checks: four moving cars, ordering, at least two completed laps per car,
  last/best laps, leader/ahead gaps, row/map selection, keyboard selection,
  pause/resume/reset, page-refresh reconnection, synthetic camera, Gazebo camera,
  missing-video recovery and mobile layout without horizontal overflow.
- Browser captured no JavaScript page errors. The latest production test result
  and a genuine backend race snapshot are in `browser-results.json`.
- Visually inspected `dashboard-desktop.png`, `dashboard-mobile.png` and
  `gazebo-camera.png`; layouts and labels are readable without clipping.
- Stopped Gazebo and exercised the running backend: it stayed healthy, marked
  cars not visible, reported source disconnected, and returned to a connected
  four-kart simulation. Result: `offline-results.json`.

## Scope boundaries

Simulation drives the demonstrated moving race. Gazebo currently provides the
static track camera; it has no moving tagged vehicle models. A physical camera
was unavailable. Its capture adapter, ArUco identification and homography are
implemented; physical-camera acquisition and optics remain untested. A planar
mapping cannot fully compensate the raised crossover. See the main README for
calibration instructions and complete limitations.

The final launcher is `../scripts/run_demo.sh`. It builds the dashboard and
serves it together with FastAPI at http://localhost:8000, independently of Gazebo.
