# RC_Gazebo — SmashKarts Live Track, Vision, Firmware & Simulation

**SmashKarts** is an interactive mixed-reality RC kart racing system combining real physical RC cars, **custom force-feedback steering**, onboard FPV video with live Mario-Kart-style power-up OSD overlays, overhead OpenCV ArUco/HSV tracking, an ESP-NOW wireless mesh, a live web radar/leaderboard, RFID check-in integration, and a Gazebo Harmonic track simulation.

![SmashKarts Live Arena](assets/arena_live.jpg)

---

## Project Architecture

1. **Overhead Vision & Race Engine (`camera/`, `track/`)**
   - Uses a 1080p overhead camera calibrated via corner ArUco markers (`DICT_4X4_50`) over the physical track (`19 × 11 ft` in event-day config).
   - Segments Car 1 (Red) and Car 2 (Blue) in HSV space (`track/hybrid_tracking.py`), snaps positions to the traced centerline, calculates lap progress/speed/rankings, and triggers power-up boxes at `30%` and `70%` lap progress (`track/powerup_manager.py`).
   - Streams telemetry over WebSocket (`ws://127.0.0.1:8080`) and relays race state over USB Serial (`0xAA 0x55` packet) to the Desk ESP32 transmitter.

   ![Track Layout & ArUco Markers](assets/track_aruco_layout.jpg)

2. **Live Web Dashboard & Leaderboard (`run_web.py`, `web/`)**
   - Serves the live HTML5/SVG Full-Track Radar UI (`http://localhost:3000`) and WebSocket telemetry hub (`ws://localhost:8080`).
   - Includes an offline-ready All-Day Championship Leaderboard (`web/leaderboard.html`) backed by SQLite (`web/races_leaderboard.db`) with optional MongoDB support.

3. **Custom Force-Feedback Steering, ESP-NOW Mesh & Onboard FPV Firmware (`esp/`)**
   - **Custom Force-Feedback Steering (`esp/Car_Firmware/ESP32HWEncoderLib/` & `esp/Wheel_base_1.ino`):** Custom force-feedback steering was implemented using a standalone ESP32 hardware pulse counter (`PCNT`) quadrature encoder library (`ESP32HWEncoderLib`) for high-rate steering angle/velocity sensing and ESP-NOW feedback with the Wheel Base (`MAC 02:A1:B2:C3:D4:04`).
   - `esp/Desk_Transmitter/Desk_Transmitter.ino` & `esp/CAMERA_esp_broadcast.ino` — USB Serial-to-ESP-NOW bridge (Channel `1`, `MAC 02:A1:B2:C3:D4:07`) broadcasting leaderboard & power-up assignments and forwarding `USE`/`HIT` events back to the tracker.
   - `esp/Car_1.ino` — Car 1 ESP32-C6 node (`MAC 02:A1:B2:C3:D4:01`) managing ESP-NOW power-ups (`GREEN SHELL`, `BLUE SHELL`, `STEERING LOCK`, `SHIELD`) and driving MSP DisplayPort OSD overlays over UART to the FPV camera module.
   - `esp/Car_2.ino` — Car 2 ESP32 node (`MAC 02:A1:B2:C3:D4:02`).
   - `esp/S3_Sense_FPV/` — Compiled **Seeed Studio XIAO ESP32-S3 Sense** FPV Air Unit firmware binaries (`SmashKart1` SoftAP, Channel `1`, OV3660 camera support, APFPV UDP stream + MSP DisplayPort OSD). See [esp/S3_Sense_FPV/README.md](esp/S3_Sense_FPV/README.md) for flashing instructions.

   | SmashKart RC Car | 3S2P Battery Pack & 40A BMS Schematic |
   | :---: | :---: |
   | ![SmashKart RC Car](assets/smashkart_car.jpg) | ![3S2P Battery Schematic](assets/battery_3s2p_schematic.jpg) |

4. **Embedded Team RFID Arcade API**
   - Integrates student RFID tap check-ins with the arcade backend (`POST /api/arcade/scan` / `/api/rfid/scan` with `x-api-key`).

   ![Embedded Team RFID API Specifications](assets/rfid_api_specs.jpg)

5. **Gazebo Simulation & FastAPI/React Tracker (`smashkart/`, `models/`, `worlds/`, `data/`, `scripts/`)**
   - Gazebo Harmonic world (`worlds/track_world.sdf`), STL track mesh (`models/track/meshes/track.stl`), CAD geometry (`data/track-v2/`), and a standalone FastAPI + React/Vite tracker & simulation suite inside [smashkart/](smashkart/README.md).

---

## Quick Start (Event-Day Live System)

1. **Install Python dependencies:**
   ```bash
   python -m venv .venv
   # Windows: .\.venv\Scripts\Activate.ps1
   # Linux/macOS: source .venv/bin/activate
   pip install -r requirements.txt
   ```

2. **Calibrate track & colors** (first time or when track/lighting changes — see [EVENT_DAY_CALIBRATION_MANUAL.md](EVENT_DAY_CALIBRATION_MANUAL.md)):
   ```bash
   python camera/camera_detect.py
   python track/recalibrate_track.py --camera 1
   python track/create_mask.py
   python track/draw_centerline.py
   python camera/pick_hsv_color.py
   ```

3. **Start the web dashboard & live tracker:**
   ```bash
   # Terminal 1 — Web UI (:3000) & WebSocket hub (:8080)
   python run_web.py

   # Terminal 2 — OpenCV tracker & ESP-NOW serial bridge
   python track/hybrid_tracking.py
   ```

## Gazebo / Simulation Prototype

See [smashkart/README.md](smashkart/README.md) and [smashkart/SIMULATION.md](smashkart/SIMULATION.md) for running the FastAPI + React simulation and Gazebo Harmonic world (`./scripts/run_server.sh`).
