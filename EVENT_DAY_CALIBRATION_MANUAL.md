# SmashKart Event-Day Complete Physical Calibration & Operations Manual
**Zero-Assumption, End-to-End Physical Track Setup Guide**

---

## 1. System Philosophy & Ground Rules

This guide assumes **ZERO pre-existing data**. On event day, you will be calibrating on a brand new physical track at a new venue. 

### Core Architecture:
- **Right Half (900 px to 1800 px / 9 ft to 18 ft):** Directly observed by an overhead 1080p camera. Calibrated with 4 ArUco markers (Tags 0, 1, 2, 3).
- **Left Half (0 px to 900 px / 0 ft to 9 ft):** Unobserved area treated as an enclosed **Tunnel**. No camera required here.
- **OpenCV Role:** Pure physical sensor. When a car is detected by the camera, OpenCV sends its real-time coordinates. When a car enters the tunnel, OpenCV **sends nothing**.
- **Website Role:** When coordinates stop arriving (>350ms), the web dashboard automatically displays the car inside the tunnel (`[IN TUNNEL]` pulsing purple beacon). When the car re-emerges, it instantly snaps to the live exit position.
- **Masking Role:** The binary drivable mask (`track_mask.png`) ensures that spectator shoes, colorful clothes, floor tape, or ambient glare outside the track corridor are **100% ignored** by OpenCV.

---

## 2. Step-by-Step Event-Day Execution Sequence

Follow every step in this exact numerical order. Do not skip any step.

---

### STEP 0: Physical Hardware & Marker Placement

1. **Mount Camera Overhead:**
   - Mount your USB webcam securely **10 to 12 feet** above the ground.
   - Point the lens straight down at the **Right Half** of the track (from the center seam to the right outer edge).
   - Ensure the camera does not wobble or sway.

2. **Place 4 ArUco Markers (`DICT_4X4_50`):**
   Fix the 4 physical markers flat on the track corners bounding the right half:
   - **Tag 0 (Top-Left of Right Half):** Center Seam Top (`X = 9 ft, Y = 0 ft`)
   - **Tag 1 (Top-Right of Right Half):** Outer Top-Right Corner (`X = 18 ft, Y = 0 ft`)
   - **Tag 2 (Bottom-Right of Right Half):** Outer Bottom-Right Corner (`X = 18 ft, Y = 10 ft`)
   - **Tag 3 (Bottom-Left of Right Half):** Center Seam Bottom (`X = 9 ft, Y = 10 ft`)

3. **Place Start / Finish Line:**
   - Mark the physical Start / Finish line with white/checkered tape **on the Right Half** (recommended around `x = 1368 px`, on the straightaway directly visible to the camera).

---

### STEP 1: Verify Camera Connection & Index

Verify that your computer detects the camera and note which index it is assigned:

```powershell
python camera/camera_test.py
```

- If your camera view appears clearly in 1080p, you are using `CAMERA_INDEX = 0`.
- If an integrated laptop webcam opens instead, press **`Q`**, open [`track/hybrid_config.py`](file:///c:/Users/jarna/Desktop/rc%20club/RC_Gazebo/track/hybrid_config.py), and change line 4:
  ```python
  CAMERA_INDEX = 1
  ```
- Rerun `python camera/camera_test.py` to confirm.

---

### STEP 2: 4-ArUco Homography Calibration & Live Reference Capture

Align the camera perspective and capture the live physical track image:

```powershell
python track/recalibrate_right.py
```

1. Two windows will open:
   - **`Live Camera Feed`**: Shows the raw camera image with detected ArUco tags.
   - **`Right Half Warp Preview`**: Shows the undistorted, perspective-corrected road canvas.
2. Ensure all 4 tags are in frame. When all 4 markers are detected, the status banner turns **GREEN**:
   ```text
   ALL 4 TAGS DETECTED: [0, 1, 2, 3] -> READY TO SAVE [PRESS S]
   ```
3. Check the warp preview to verify that the track edges are straight and square.
4. Press **`S`** on your keyboard to save.
5. The terminal confirms:
   - Saved `H_right_live.npy`, `H_right.npy`, and `perspective_matrix.npy`
   - Generated live `track_reference.png` (merges the live right half with the tunnel left half)
6. Press **`Q`** to close the window.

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
   - **`+` / `-` Keys:** Increase or decrease brush size (displayed in HUD).
   - **`R` Key:** Clear the entire mask if you want to start over.
3. Trace smoothly over the entire road loop (both the right live half and the left tunnel section).
4. When finished, press **`S`** to save.
   - Output saved to: `track/track_mask.png`.
5. Press **`Q`** to exit.

---

### STEP 4: Trace Track Centerline & Generate Progress Geometry

```powershell
python track/draw_centerline.py
```

1. An interactive window opens displaying `track_reference.png` with your painted green track corridor clearly visible.
2. **Click sequential waypoints along the center of the road:**
   - **CRITICAL RULE:** **Start clicking at the physical START / FINISH line on the Right Half!**
     *(Point #0 becomes 0.0% Lap Progress).*
   - Click sequentially along the center of the track (spacing ~30–50 px apart), following the driving direction.
   - Trace through the right live half, across the seam into the tunnel half, and loop back to the start line.
3. Useful keys while tracing:
   - **`Left Click`**: Add next point.
   - **`U`**: Undo last point.
   - **`R`**: Reset and clear all points.
4. When your loop connects back to the start line, press **`S`** to save.
5. The system automatically runs `calculate_progress.py` and generates:
   - `centerline_points.npy` (raw waypoints)
   - `dense_centerline.npy` (6,000+ points at 1px resolution)
   - `cumulative_distance.npy` (distance array in pixels)
   - `lap_length.npy` (exact circuit length)
   - Automatically extracts vectorized road corridor SVG from `track_mask.png` and updates both `track/track_geometry.json` and `web/track_geometry.json` so the web dashboard road and red dots are always 100% aligned.
6. The terminal outputs:
   ```text
   >>> DENSE CENTERLINE & GEOMETRY GENERATED! <<<
   Points in dense centerline : ~6000+
   Total Circuit Lap Length   : ~6400 px (~19.5 m)
   ```

---

### STEP 5: Fast HSV Roof Color Calibration (Venue Lighting)

*Venue lighting (gym lights, outdoor sun, LEDs) shifts colors. Calibrate your 3 car roofs in 1 minute:*

```powershell
python camera/pick_hsv_color.py
```

1. Place **Car 1 (Red)** under the overhead camera on the track.
2. Click directly on the center of the red car roof in the window.
3. The terminal prints the calibrated bounds:
   ```python
   lower = np.array([H_low, S_low, V_low])
   upper = np.array([H_high, S_high, V_high])
   ```
4. Repeat for **Car 2 (Blue)** and **Car 3 (Orange)**.
5. Open [`track/hybrid_config.py`](file:///c:/Users/jarna/Desktop/rc%20club/RC_Gazebo/track/hybrid_config.py) and update the numbers in `CAR_CONFIGS`:
   ```python
   CAR_CONFIGS = {
       'Car 1 Red': [
           (np.array([0, 80, 70]), np.array([12, 255, 255])),
           (np.array([166, 80, 70]), np.array([179, 255, 255]))
       ],
       'Car 2 Blue': [
           (np.array([85, 80, 90]), np.array([115, 255, 255]))
       ],
       'Car 3 Orange': [
           (np.array([12, 120, 95]), np.array([26, 255, 255]))
       ]
   }
   ```
6. Press **`Q`** to exit.

---

### STEP 6: Pre-Race Sanity Check

Verify the entire calibration without running motors:

```powershell
python track/test_progress.py
```

1. Click anywhere on the track:
   - On the white/green road corridor, it prints: `ON TRACK, Progress: XX.XX%`.
   - Outside the road, it prints: `OFF TRACK` (proving mask boundary filtering is working).
2. Verify that clicking at the Start/Finish line gives `Progress: ~0.0%`, and clicking halfway gives `Progress: ~50.0%`.
3. Press **`Q`** to exit.

---

### STEP 7: Launch Web Server & Broadcaster

Open **Terminal 1**:

```powershell
python run_web.py
```

- Serves the 60 FPS HTML5/SVG racing dashboard at: **`http://localhost:3000`**
- Starts the zero-lag WebSocket broadcaster at: **`ws://127.0.0.1:8080`**
- Automatically opens your browser.

---

### STEP 8: Launch OpenCV Pure-Sensor Live Tracking & ESP-NOW Broadcast

Open **Terminal 2**:

```powershell
python track/hybrid_tracking.py
# Optional: specify COM port if not auto-detected:
# python track/hybrid_tracking.py --serial-port COM3
```

1. Two live diagnostic windows will open:
   - **`Live Camera Feed (Diagnostics 960x540)`**: Shows detected cars with bounding boxes and color labels.
   - **`SmashKart Track Radar (900x500)`**: Displays the track with cars plotted at their snapped centerline positions, along with the live **ESP-NOW Serial status line**.
2. **Leaderboard & Power-Ups transmitted to Desk ESP32:**
   - Automatically computes 1st, 2nd, and 3rd rank based on `lap` and `progress`.
   - Generates random power-ups (1 to 4) for each car, broadcasting the 9-byte packet at 30 Hz with < 1 ms latency over USB.
   - Press **`P`** on the OpenCV window at any time to re-roll random power-ups on demand!
3. **Drive a car on the physical track:**
   - On the **Right Half**: Car appears on the dashboard with speed (m/s), heading arrow, and lap progress.
   - Enters **Left Half (Tunnel)**: OpenCV stops detecting it and sends no coordinates. The web dashboard automatically shows **`[IN TUNNEL]`** with a pulsing purple radar ring.
   - Re-emerges on **Right Half**: OpenCV immediately detects it, and the dashboard car snaps to the exit point and continues tracking.
   - Crosses **Finish Line**: Lap counter increments with a 3.0-second debounce.
4. Press **`Q`** on the OpenCV window when the race is finished.

---

## 3. Quick-Command Cheatsheet (Copy & Paste)

| Stage | Command | Purpose | Key Shortcut |
| :--- | :--- | :--- | :--- |
| **1. Camera Check** | `python camera/camera_test.py` | Verify video index and 1080p focus | `Q` to quit |
| **2. 4-ArUco Homography** | `python track/recalibrate_right.py` | Calibrate 4 corner tags & capture reference | `S` to save, `Q` to quit |
| **3. Paint Track Mask** | `python track/create_mask.py` | Paint drivable road boundary corridor | Left-drag: paint, Right-drag: erase, `S` to save |
| **4. Trace Centerline** | `python track/draw_centerline.py` | Click road center (start at Finish line!) | Left-click: point, `U`: undo, `S`: save |
| **5. Roof Color Tune** | `python camera/pick_hsv_color.py` | Click car roofs to get venue HSV values | `Q` to quit |
| **6. ESP Test (Optional)**| `python track/test_esp_serial.py` | Test USB Serial to Desk ESP32 | `Ctrl+C` to stop |
| **7. Web Server** | `python run_web.py` *(Terminal 1)* | Starts dashboard (`:3000`) & WS (`:8080`) | `Ctrl+C` to stop |
| **8. OpenCV Tracking** | `python track/hybrid_tracking.py` *(Terminal 2)* | 60 FPS tracking & ESP-NOW broadcast | `P`: roll power-up, `Q`: stop |

---

## 4. Reliability Analysis: "Is It Reliable?"

### Yes. This pure-sensor architecture is the most robust way to run this event.

1. **Why Pure Sensor Mode Prevents Glitches:**
   - Previous versions tried to calculate "tunnel entry portals", "tunnel exit portals", and "dead-reckoning speeds" inside OpenCV.
   - When a car swerved or overtook another car near `x = 900`, OpenCV frequently misidentified the portal or got stuck in dead-reckoning.
   - Now, OpenCV only ever reports **ground-truth visible detections**. It never guesses.

2. **Why Masking Protects You on Event Day:**
   - Event halls have spectators, colorful shoes, camera cables, and arena banners.
   - `track_mask.png` acts as a hard filter: **any color blob detected outside the white corridor is immediately discarded**.
   - Even if someone wearing bright red shoes stands right beside the track, Car 1 Red will not jump to their feet!

3. **Emergency Quick Fixes on Event Day:**
   - **Camera bumped by a cable?** Run `python track/recalibrate_right.py`, wait for green text, press `S`. Takes **10 seconds**. (No need to repaint mask or redraw centerline unless the track physically moved).
   - **Car color lost under stadium glare?** Run `python camera/pick_hsv_color.py`, click roof, paste into `CAR_CONFIGS`. Takes **30 seconds**.
   - **A car stops/crashes in the tunnel?** The system will not pretend it's moving; it honestly holds the `[IN TUNNEL]` badge until the car re-emerges or marshals retrieve it.
