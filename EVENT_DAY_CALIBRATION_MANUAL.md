# SmashKart Event-Day Complete Physical Calibration & Operations Manual
**Single Track 4-ArUco Vision Setup Guide**

---


python -m venv .venv

python track/test_esp_serial.py

## 1. System Philosophy & Ground Rules

This guide outlines calibrating on a physical track using **4 ArUco markers (`DICT_4X4_50`)** placed at the four outer corners of the track.

### Core Architecture:
- **Full Track Observed by Camera:** A single overhead 1080p camera covers the entire 18 ft × 10 ft track.
- **4-Corner Homography:** Calibrated via 4 ArUco markers (Tags 0, 1, 2, 3) placed at the outer corners.
- **OpenCV Role:** Pure physical sensor. Tracks car roofs (Red, Blue, Orange) in real-time across the entire loop at 60 FPS and streams coordinates to the dashboard and Desk ESP32.
- **Masking Role:** The binary drivable mask (`track_mask.png`) ensures that spectator shoes, colorful clothes, floor tape, or ambient glare outside the track corridor are **100% ignored** by OpenCV.

---

## 2. Step-by-Step Event-Day Execution Sequence

Follow every step in this exact numerical order.

---

### STEP 0: Physical Hardware & Marker Placement

1. **Mount Camera Overhead:**
   - Mount your USB webcam securely above the center of the track (recommended **11 to 14 feet** high or with a wide-angle lens).
   - Point the lens straight down so all four outer corners of the track are visible.
   - Ensure the camera does not wobble or sway.

2. **Place 4 ArUco Markers (`DICT_4X4_50`):**
   Fix the 4 physical markers flat on the 4 outer corners of the full track:
   - **Tag 0 (Top-Left):** Outer Top-Left Corner (`X = 0 ft, Y = 0 ft`)
   - **Tag 1 (Top-Right):** Outer Top-Right Corner (`X = 18 ft, Y = 0 ft`)
   - **Tag 2 (Bottom-Right):** Outer Bottom-Right Corner (`X = 18 ft, Y = 10 ft`)
   - **Tag 3 (Bottom-Left):** Outer Bottom-Left Corner (`X = 0 ft, Y = 10 ft`)

3. **Place Start / Finish Line:**
   - Mark the physical Start / Finish line with white/checkered tape on a straight section.

---

### STEP 1: Verify Camera Connection & Index

```powershell
python camera/camera_test.py
```

- If your camera view appears clearly in 1080p, you are using `CAMERA_INDEX = 0` (or `1`).
- If needed, adjust in `track/hybrid_config.py` or pass via environment variable / flag.

---

### STEP 2: 4-ArUco Homography Calibration & Track Reference Capture

Align the camera perspective and capture the live physical track image:

```powershell
python track/recalibrate_track.py
```
*(Note: `python track/recalibrate_right.py` also works as an alias).*

1. Two windows will open:
   - **`Live Camera Feed (Align 4 Tags)`**: Shows the raw camera image with detected ArUco tags.
   - **`Track Warp Preview (900x500)`**: Shows the undistorted, perspective-corrected full road canvas.
2. Ensure all 4 tags are in frame. When all 4 markers are detected, the status banner turns **GREEN**:
   ```text
   ALL 4 TAGS DETECTED: [0, 1, 2, 3] -> READY TO SAVE [PRESS S]
   ```
3. Check the warp preview to verify that track edges are straight and square.
4. Press **`S`** on your keyboard to save:
   - Saves `perspective_matrix.npy`
   - Generates live `track_reference.png`
5. Press **`Q`** to close the window.

---

### STEP 3: Paint Drivable Road Mask (`track_mask.png`)

*This step eliminates false detections from spectator shoes, reflections, and non-track objects.*

```powershell
python track/create_mask.py
```

1. An auto-scaled window opens displaying your live `track_reference.png`.
2. **Paint the drivable road corridor:**
   - **Hold Left Click & Drag:** Paints the drivable surface in a bright green overlay (White `255`).
   - **Hold Right Click & Drag:** Erases any accidental paint outside the road borders (Black `0`).
   - **`+` / `-` Keys:** Increase or decrease brush size.
   - **`R` Key:** Clear the entire mask if you want to start over.
3. Trace smoothly over the full circuit loop.
4. When finished, press **`S`** to save (`track/track_mask.png`).
5. Press **`Q`** to exit.

---

### STEP 4: Trace Track Centerline & Generate Progress Geometry

```powershell
python track/draw_centerline.py
```

1. An interactive window opens displaying `track_reference.png` with your green track corridor overlay.
2. **Click sequential waypoints along the center of the road:**
   - **CRITICAL RULE:** **Start clicking at the physical START / FINISH line!**
     *(Point #0 becomes 0.0% Lap Progress).*
   - Click sequentially along the center of the track (spacing ~30–50 px apart), following the driving direction.
   - Trace through the entire loop back to the start line.
3. Useful keys while tracing:
   - **`Left Click`**: Add next point.
   - **`U`**: Undo last point.
   - **`R`**: Reset and clear all points.
4. When your loop connects back to the start line, press **`S`** to save.
5. The system automatically runs `calculate_progress.py` and generates:
   - `centerline_points.npy` (raw waypoints)
   - `dense_centerline.npy` (high-density centerline points)
   - `cumulative_distance.npy` (distance array in pixels)
   - `lap_length.npy` (exact circuit length)
   - Synchronizes `track/track_geometry.json` and `web/track_geometry.json`.

---

### STEP 5: Fast HSV Roof Color Calibration (Venue Lighting)

```powershell
python camera/pick_hsv_color.py
```

1. Place **Car 1 (Red)** under the overhead camera on the track.
2. Click directly on the center of the red car roof in the window.
3. Copy the calibrated bounds into `track/hybrid_config.py` under `CAR_CONFIGS`.
4. Repeat for **Car 2 (Blue)** and **Car 3 (Orange)**.
5. Press **`Q`** to exit.

---

### STEP 6: Pre-Race Sanity Check

```powershell
python track/test_progress.py
```

1. Click anywhere on the track:
   - Inside the road: prints `ON TRACK, Progress: XX.XX%`.
   - Outside the road: prints `OFF TRACK`.
2. Verify that clicking at the Start/Finish line gives `Progress: ~0.0%`, and clicking halfway gives `Progress: ~50.0%`.
3. Press **`Q`** to exit.

---

### STEP 7: Launch Web Server & Broadcaster

Open **Terminal 1**:

```powershell
python run_web.py
```

- Serves the HTML5/SVG racing dashboard at: **`http://localhost:3000`**
- Starts the WebSocket broadcaster at: **`ws://127.0.0.1:8080`**

---

### STEP 8: Launch OpenCV Full-Track Live Tracking & ESP-NOW Broadcast

Open **Terminal 2**:

```powershell
python track/hybrid_tracking.py
# Optional: specify COM port if not auto-detected:
# python track/hybrid_tracking.py --serial-port COM3
```

1. Two live diagnostic windows will open:
   - **`Live Camera Feed (Diagnostics 960x540)`**: Shows detected cars with bounding boxes and color labels.
   - **`SmashKart Track Radar (900x500)`**: Displays the entire track with cars plotted at their snapped centerline positions, along with the live ESP-NOW Serial status line.
2. Press **`P`** to re-roll power-ups on demand.
3. Press **`Q`** to stop tracking.

---

## 3. Quick-Command Cheatsheet

| Stage | Command | Purpose | Key Shortcut |
| :--- | :--- | :--- | :--- |
| **1. Camera Check** | `python camera/camera_test.py` | Verify video index and focus | `Q` to quit |
| **2. 4-ArUco Homography** | `python track/recalibrate_track.py` | Calibrate 4 outer corner tags & capture reference | `S` to save, `Q` to quit |
| **3. Paint Track Mask** | `python track/create_mask.py` | Paint drivable road boundary corridor | Left-drag: paint, Right-drag: erase, `S` to save |
| **4. Trace Centerline** | `python track/draw_centerline.py` | Click road center (start at Finish line!) | Left-click: point, `U`: undo, `S`: save |
| **5. Roof Color Tune** | `python camera/pick_hsv_color.py` | Click car roofs to get venue HSV values | `Q` to quit |
| **6. ESP Test (Optional)**| `python track/test_esp_serial.py` | Test USB Serial to Desk ESP32 | `Ctrl+C` to stop |
| **7. Web Server** | `python run_web.py` *(Terminal 1)* | Starts dashboard (`:3000`) & WS (`:8080`) | `Ctrl+C` to stop |
| **8. OpenCV Tracking** | `python track/hybrid_tracking.py` *(Terminal 2)* | 60 FPS full-track tracking & ESP-NOW broadcast | `P`: roll power-up, `Q`: stop |
