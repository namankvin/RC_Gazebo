# Verification — 4 October 2026

## STL measurements

Binary STL, 4,780 triangles. Assimp and direct binary vertex inspection agree:

| Axis | Minimum | Maximum | Dimension |
|---|---:|---:|---:|
| X | 191.756393 | 15098.430664 | 14906.674271 |
| Y | approximately 0 | 650.000000 | 650.000000 |
| Z | -7529.650879 | -100.468513 | 7429.182365 |

Units are not stored in STL. At millimetre scale, the original footprint is
approximately 48.906 × 24.374 ft, consistent with the supplied approximate
50 × 25 ft dimensions. The requested final dimensions are 22 × 18 ft.

## Final track transformation

CAD vertical axis is Y. Scale in CAD XYZ order:
`0.000449838768746146 0.000449838768746146 0.000738493111373730`.
These values derive from 6.7056 / original X dimension and 5.4864 / original
Z dimension. Height is scaled by the same factor as length.

Visual pose:
`-3.43905945992093 -2.81739530512142 0.02 1.5707963267948966 0 0`.
World bounds: X ±3.3528 m, Y ±2.7432 m, Z 0.02–0.3123952 m.
Footprint: **6.7056 × 5.4864 m = 22 × 18 ft**.

## Camera calculation

Pose: `0 0 3.6576 0 1.5707963267948966 1.5707963267948966`.
Height is **12 ft above ground**. Local +X points down; image width aligns
with world X. HFOV 2.1 rad (120.32°), aspect 1280/720.
At the highest vertex, clearance is 3.6576 − 0.3123952 = 3.3452048 m.
Conservative visible footprint at that height:

- Width = 2 × 3.3452048 × tan(1.05) = 11.6634935 m.
- Height = width × 720/1280 = 6.5607151 m.

This exceeds the full 6.7056 × 5.4864 m track bounds, including about 19.6%
margin on the limiting image-height dimension. Clip range 0.1–50 m.
The wide horizontal FOV is needed because the track's new aspect ratio is
closer to square while the image remains 16:9.

## Checks completed

- XML validation passed for all three original configuration files.
- SDF validation passed for model and complete world, with SDF_PATH set for includes.
- Gazebo Sim 8.15.0 loaded the world, Physics, UserCommands, SceneBroadcaster,
  and Sensors with Ogre2/Metal rendering.
- `/overhead_camera/image` was listed and advertised as `gz.msgs.Image`.
- Captured a real message: 1280×720 RGB_INT8, step 3840.
- Visually inspected `overhead.png`: complete track visible, centred, correctly
  oriented, including the raised crossover, with clear margins and lighting.
- Track mesh collision is absent; no DART mesh collision warning in successful run.
- Restarted the server and captured a fresh image after resizing and lowering the camera.
- GUI loaded ImageDisplay, EntityTree, and 3D View. User-provided screenshots
  subsequently confirmed the complete overhead feed is visible in Image Display
  and the track is visible in the main viewport. Initial Qt warnings did not
  prevent the displayed feed.
- The successful server logs contain no missing-resource, missing-mesh,
  sensor-plugin, or rendering failure. Ogre2's reserved visibility-mask warning
  does not prevent image output.
- SDF/model files and launch scripts contain no user-specific absolute paths.

The first sandboxed launch could not bind transport sockets; successful runtime
checks used an approved unsandboxed process. This restriction belongs to the
agent environment and does not require a project configuration change.

Linux and Windows are documented but not runtime-tested here. Requested sensor
update rate is 30 Hz of simulation time; no sustained wall-clock performance
claim is made.
