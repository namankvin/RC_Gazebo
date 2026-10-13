# RC Gazebo track

Updated launch scripts default to `GZ_IP=127.0.0.1` and `GZ_PARTITION=smashkart`
to connect to the new tracker reliably on this Mac. For the complete software,
see [smashkart/README.md](smashkart/README.md). Set those same variables in manual
Gazebo/topic commands below, or use the launch scripts.

Requires Gazebo Harmonic (Gazebo Sim 8), including Ogre2 rendering, Sensors,
and the Gazebo GUI. No ROS required.

## Files

- `models/track/model.config`: model metadata.
- `models/track/model.sdf`: static, visual-only track.
- `models/track/meshes/track.stl`: Track 2 SK display mesh, converted to metres and fitted to 22 × 18 ft.
- `worlds/track_world.sdf`: ground, lighting, overhead camera, GUI layout.
- `scripts/run_server.sh`, `scripts/run_gui.sh`: launch from any directory.
- `verification/overhead.png`: actual captured camera frame.
- `verification/results.md`: measurements and runtime verification.

## Launch on macOS / Linux

From the project root, start the server in one terminal:

```sh
./scripts/run_server.sh
```

Start the GUI in a second terminal:

```sh
./scripts/run_gui.sh
```

The server starts unpaused (`-r`) so the camera produces images immediately.
Stop it with Ctrl+C in its terminal; close the GUI separately. Avoid running
multiple servers in the same Gazebo transport partition.

Equivalent manual commands from the project root:

```sh
export GZ_SIM_RESOURCE_PATH="$PWD/models${GZ_SIM_RESOURCE_PATH:+:$GZ_SIM_RESOURCE_PATH}"
export GZ_IP=127.0.0.1
export GZ_PARTITION=smashkart
gz sim -v 4 -r -s worlds/track_world.sdf
# In another terminal with the same resource path:
gz sim -v 4 -g
```

## Camera feed

The world automatically opens **Image Display**, configured for
`/overhead_camera/image`. If the panel is closed, open the GUI plugin menu
(top right), add **Image Display**, and select `/overhead_camera/image`.
The sensor is fixed at `(0, 0, 3.6576)` metres (12 ft), looking downward, and requests
1280×720 RGB at 30 Hz of simulation time. Wall-clock rate depends on hardware.

Check the transport topic:

```sh
GZ_IP=127.0.0.1 GZ_PARTITION=smashkart gz topic -l
GZ_IP=127.0.0.1 GZ_PARTITION=smashkart gz topic -i -t /overhead_camera/image
```

Expected message type: `gz.msgs.Image`. The server feed was verified by receiving
and inspecting an image; the user-provided Gazebo screenshots also confirm
that Image Display shows the complete overhead view.

The camera is a sensor without visible housing. Its location appears in the
entity tree as `overhead_camera` → `camera_link`. The main 3D viewport uses a
separate viewing camera. The track and overhead sensor are static, so the
image stays still until something moves in the scene. No car or driving
controls are included in this setup.

## Scale and positioning

The active mesh comes from `data/track-v2/track 2 SK.f3d`. Its embedded visible
Fusion display triangles were recovered, fitted to **22 × 18 ft
(6.7056 × 5.4864 m)** and baked into a Z-up STL in metres. The SDF uses unit scale
and no rotation/offset. Lowest/highest vertices are **0.020 / 0.407 m** above
world ground; the geometry includes the bridge and supports.

The original archive, derived triangles, fixed map, centerline and exact scale
provenance are preserved under `data/track-v2/`. The previous track remains in Git
history. See [the track update guide](smashkart/TRACK_UPDATE.md) for rebuilding,
coordinate conventions and validation. This is CAD display tessellation, not a
newly reconstructed solid or a physically surveyed road boundary.

The camera is **12 ft (3.6576 m) above the ground**, looking straight down.
Its horizontal FOV is 2.1 rad (approximately 120.3°), with the wide image axis
along world X. This fits the whole track at the specified height, including
its raised crossover. See `verification/results.md` for the calculation.

Track collision is deliberately absent: this task is for visual perception.
The ground has plane collision. Cars added later will need suitable track
collision geometry to drive on the elevated crossover.

## Portability

SDF files use `model://track` and relative mesh paths. The launch scripts derive
the models directory from their own location and preserve existing resource
paths. The same SDF/model files can be copied to Windows or Linux with Gazebo
Harmonic and the relevant plugins installed. Linux/Windows runtime has not
been tested here; the shell scripts require a POSIX shell.

For Windows PowerShell, from the project root:

```powershell
$models = (Resolve-Path ./models).Path
$env:GZ_SIM_RESOURCE_PATH = $models + $(if ($env:GZ_SIM_RESOURCE_PATH) { ';' + $env:GZ_SIM_RESOURCE_PATH } else { '' })
gz sim -v 4 -r -s worlds/track_world.sdf
# In a second PowerShell terminal, repeat the resource-path setup, then:
gz sim -v 4 -g
```

## Validation

```sh
xmllint --noout models/track/model.config models/track/model.sdf worlds/track_world.sdf
# Standalone SDF checker uses SDF_PATH to resolve model:// includes:
SDF_PATH="$PWD/models" gz sdf -k worlds/track_world.sdf
gz sdf -k models/track/model.sdf
```
