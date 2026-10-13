# Verification

## Track 2 SK full migration — 13 October 2026

- Imported the supplied `track 2 SK.f3d` and preserved its source SHA/archive.
  Used 3,258 visible embedded display triangles, including bridge pieces,
  rather than the thumbnail or the reader's partial solid reconstruction.
  Baked a centered Z-up mesh in metres: footprint **22 × 18 ft**, bottom/top
  **0.020 / 0.407 m**. Source and scale: `../../data/track-v2/provenance.json`.
- Rebuilt the CAD-projected map/mask, **1,244** reviewed ordered route points,
  approximately **43.503 m** route, finish/checkpoints, coordinate CSV and UI.
  Removed isolated support specks from the connected road mask. The bridge
  route goes straight across each branch instead of turning at the crossing.
- **50 Python tests passed**: `track-v2-python-tests.txt`. New coverage checks
  source SHA, every transformed STL triangle, exact footprint, tag/bridge
  clearance, route containment, two crossing visits and camera coverage.
  Recovery test fixture timings were scaled to route length; tracking safety
  limits were not relaxed.
- Production TypeScript/Vite build passed: `track-v2-build.txt`. Dashboard,
  asset viewer, calibration, recorded video and responsive browser suites passed.
  Regenerated sample video uses the current CAD mask. Generic browser reports
  and screenshots were refreshed to the current track.
- Native moving camera passed all four detections, movement, valid timed laps,
  ranking, pause/resume/reset/restart and final browser display checks. Native
  overtaking changed the leader and produced multiple leaderboard orders.
  Reports: `track-v2-summary.json`, `track-v2-native-results.json`,
  `track-v2-overtakes-results.json`, `track-v2-camera-results.json`.
  Previews: `track-v2-camera.png`, `track-v2-camera-laps.png`, `track-v2-overtakes.png`.
- The generated demo uses a 40 m narrow-angle virtual sensor to reduce parallax
  between its fixed 0.52 m tag plane and the raised CAD road. The original static
  world keeps its 12 ft camera. Both SDF files validated with the model resource
  path configured. That static world also produced a real 1280×720 image:
  `track-v2-static-camera.txt`, `gazebo-overhead.jpg`.
- Rebuild instructions and limits: `../TRACK_UPDATE.md`. CAD display geometry
  fitted to a requested footprint is not a physical survey. Motion remains
  kinematic; physical calibration and bridge-height effects require field work.

## Visible overtaking scenario — 13 October 2026

- The one-command Gazebo launcher now defaults to `--scenario overtakes`.
  Four cars alternate pace with lateral offsets ±0.14 m. Smaller tags and a
  1600×1280 camera make side-by-side passes detectable without changing the
  sample mask or race-validation settings. `--scenario steady` preserves the
  previous widely spaced motion.
- **47 Python tests passed**, including deterministic reset/pause behavior,
  mask-valid overtaking motion, different orders/leaders and valid timed laps.
  Evidence: `overtakes-python-tests.txt`. Production typecheck/build passed:
  `overtakes-build.txt`.
- Native camera/browser verification observed Kart 3 passing Kart 4 at 7.63 s
  and Kart 2 passing Kart 4 at 14.25 s, with three different leaderboard orders
  and two leaders. Checked rendered ranking, the Recent overtakes panel and its
  clearing on Reset: `overtakes-browser-results.json`, `overtakes-before.png`,
  `overtakes-after.png`, `overtakes-feed.png`.
- The pass panel reports nearby, forward, continuously tracked rank reversals.
  It does not alter race ordering or announce partial-lap resets/reacquisition.
- Full native browser regression passed: all four cars earned valid laps and
  positive last/best timing by 57.83 s; ranking, pause/resume and reset/restart
  passed. Evidence: `overtakes-native-laps.json`, `overtakes-laps.png`.
- Existing dashboard end-to-end checks passed, including responsive rendering
  and normal simulated races. No JavaScript page errors were captured.
- Test services were stopped to free port 8000 for the user's own launch.
  See `../SIMULATION.md` for the commands and demo limitations.

## Repeatable live simulation — 12 October 2026

- Added and ran `scripts/run_simulation.sh`: native ARM Node selection, frontend
  build, isolated transport, native world, generated calibration, four detected
  tags, automatic race start and a camera-view URL. The generated calibration
  does not replace saved local input profiles.
- **46 Python tests passed again**: `simulation-python-tests.txt`.
- New live browser verification passed on the one-command launcher. Every car
  earned a validated lap with positive last/best timing; ranking, four moving
  detections, pause/resume, reset and tracking after reset passed. No page errors.
  Evidence: `simulation-live-results.json`, `simulation-camera-laps.png`,
  `simulation-map-laps.png`. This run reached all four validated laps in about
  44 seconds. Reproduce with `npm run test:simulation`.
- Stopping the launcher shut down its own backend, pose driver and native world.
  Restart succeeded; the optional native GUI process was also launched. A second
  launcher safely rejected the occupied port: `simulation-port-conflict.txt`.
- See `../SIMULATION.md` for the single-command walkthrough. Motion is kinematic;
  real vehicle physics and physical-camera measurements remain outside the demo.

## Completion and tracking safety — 11 October 2026

- **46 Python tests passed**, covering mask/geometry, ArUco/calibration, APIs,
  lap/checkpoint sequencing, timing and ranking, impossible jumps, invalid or
  duplicate timestamps, off-track recovery and disappearance across the finish.
  Evidence: `completion-python-tests.txt`.
- TypeScript typecheck and production build passed: `completion-build.txt`.
- Dashboard, track assets, calibration and video browser suites passed. The
  dashboard requires at least two validated laps for every simulated car.
  Existing browser JSON reports and desktop/mobile screenshots were refreshed.
- A **65-second native Gazebo run** rendered four moving ArUco-tagged models.
  All four were detected moving and each completed at least one validated lap
  through camera detection and race processing. Evidence:
  `completion-gazebo.txt`, `gazebo-race-results.json`, `gazebo-race-camera.jpg`.
- The native browser test passed calibration import, connection, four actual
  moving detections, advancing race time, camera display and pause, with no page
  errors: `native-browser-results.json`, `native-race-browser.png`.
- Fixed the review findings from Vedant's commit `b075b13`: a constrained
  projection could disguise impossible speed, and rejected observations could
  clear tracking-loss recovery and count an unseen lap. Recovery now resets
  checkpoint/timing credit and requires safe reacquisition. A partial first
  circuit cannot earn a lap. CSV centerline coordinates are served by the API.
- Native Gazebo motion is kinematic, not vehicle physics. Physical camera/track
  calibration, road width and raised-crossing height effects remain field work.
  See `../COMPLETION.md` for startup commands and the exact tested scope.

Earlier sections record historical verification and scope at their stated dates.

## Updated track assignment — 10 October 2026

- **26 Python tests passed**, including fixed asset/mask integrity, ordered
  centerline distance, finite finish-line geometry, forward/reverse direction,
  skipped checkpoints, off-track progress freeze and leaderboard API output.
  An integration test decodes 901 rendered camera frames through calibration,
  mask validation, lap counting and leaderboard sorting; all four cars complete
  at least one validated lap. Evidence: `track-python-tests.txt`.
- Frontend typecheck/production build passed: `track-build.txt`.
- Existing race dashboard regression passed with updated lap rules: two or more
  laps per car, times/gaps, controls, visibility and responsive rendering.
- New browser tests passed for fixed map, mask, red centerline/checkpoint views,
  asset links and the compact leaderboard contract: `track-browser-results.json`.
  Desktop/mobile screenshots are `track-assets-desktop.png` and
  `track-assets-mobile.png`; previews were visually inspected.
- Calibration/vision browser tests passed after the integration changes.
- The checked-in road width is approximate and the assets are explicitly marked
  as a sample. Physical map/camera verification and the raised crossover remain
  field checks. The baseline projection method remains replaceable separately
  from the newly completed map/lap/leaderboard modules.

## Camera and integration update — 10 October 2026

- **19 Python tests passed**, including the original race tests and new
  perspective-warped ArUco, unknown/duplicate IDs, calibration persistence,
  source isolation, raw WebSocket handoff, resolution-change recovery,
  mocked camera capture/staleness and replaceable processor tests.
  Evidence: `vision-python-tests.txt`.
- Production TypeScript/Vite build passed on native ARM Node 24.14.0.
  Evidence: `vision-build.txt`.
- Browser calibration tests passed: synthetic images through actual detection,
  four reference clicks, save/import persistence, independent point mapping,
  live observations, save disabled during racing, preview and mobile layout.
  Evidence: `vision-browser-results.json`, `vision-calibration-desktop.png`
  and `vision-calibration-mobile.png` (both screenshots visually inspected).
- Generated an 8-second MJPEG clip and ground-truth coordinate samples.
  Browser video tests passed for file opening, calibration JSON import,
  four detected IDs, invalid file recovery, end-of-video and reset/replay.
  Evidence: `video-browser-results.json`. Reproduce with the generator script;
  generated media and local calibration profiles are intentionally ignored.
- Existing dashboard browser regression passed on the isolated port 8010:
  live ranking/laps/timing, selection, pause/resume/reset, refresh, camera view,
  missing-video recovery and mobile layout. Updated `browser-results.json`.
- No JavaScript page errors were captured. Physical capture used a mock device;
  real camera permissions, optics and calibration still need field validation.
  Gazebo results below are from the earlier verification, not a new native run.

## Original verification — 7 October 2026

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
