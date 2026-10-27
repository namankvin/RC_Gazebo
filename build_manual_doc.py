import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from pathlib import Path

def create_document():
    doc = Document()
    
    # Page setup - 0.75 in margins
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.8)
        section.right_margin = Inches(0.8)
        
    # Styles
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = RGBColor(30, 30, 30)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4)
    
    NAVY = RGBColor(0x1B, 0x36, 0x5D)
    SLATE = RGBColor(0x40, 0x5A, 0x72)
    DARK_BLUE = RGBColor(0x00, 0x4B, 0x87)
    ALERT_RED = RGBColor(0xBA, 0x1A, 0x1A)
    CODE_COLOR = RGBColor(0x20, 0x20, 0x20)
    
    def add_title(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(22)
        run.bold = True
        run.font.color.rgb = NAVY
        return p

    def add_subtitle(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(8)
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(9.5)
        run.font.color.rgb = SLATE
        
        # Divider line
        p_hr = doc.add_paragraph()
        p_hr.paragraph_format.space_before = Pt(2)
        p_hr.paragraph_format.space_after = Pt(10)
        pBdr = parse_xml(r'<w:pBdr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                         r'<w:bottom w:val="single" w:sz="12" w:space="1" w:color="1B365D"/>'
                         r'</w:pBdr>')
        p_hr._p.get_or_add_pPr().append(pBdr)

    def add_heading_1(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(4)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(13)
        run.bold = True
        run.font.color.rgb = NAVY
        return p

    def add_file_title(filename):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(filename)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.bold = True
        run.font.color.rgb = DARK_BLUE
        return p

    def add_callout(title, text):
        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.8)
        
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFF8E7"/>')
        cell._tc.get_or_add_tcPr().append(shd)
        
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}>'
                            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="FFB300"/>'
                            f'<w:left w:val="single" w:sz="18" w:space="0" w:color="E65100"/>'
                            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="FFB300"/>'
                            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="FFB300"/>'
                            f'</w:tcBorders>')
        cell._tc.get_or_add_tcPr().append(borders)
        
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_before = Pt(4)
        cp.paragraph_format.space_after = Pt(4)
        cp.paragraph_format.left_indent = Inches(0.1)
        r_title = cp.add_run(f"⚠️ {title}\n")
        r_title.font.name = 'Calibri'
        r_title.font.size = Pt(10)
        r_title.font.bold = True
        r_title.font.color.rgb = RGBColor(0x99, 0x44, 0x00)
        
        r_text = cp.add_run(text)
        r_text.font.name = 'Calibri'
        r_text.font.size = Pt(9.5)
        r_text.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
        doc.add_paragraph().paragraph_format.space_after = Pt(4)

    def add_command(cmd_text):
        p_label = doc.add_paragraph()
        p_label.paragraph_format.space_before = Pt(4)
        p_label.paragraph_format.space_after = Pt(1)
        p_label.paragraph_format.keep_with_next = True
        run_l = p_label.add_run("Run from project root (PowerShell):")
        run_l.font.size = Pt(9.5)
        run_l.font.italic = True
        run_l.font.color.rgb = SLATE

        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.8)
        
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F4F6F8"/>')
        cell._tc.get_or_add_tcPr().append(shd)
        
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}>'
                            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
                            f'<w:left w:val="single" w:sz="12" w:space="0" w:color="004B87"/>'
                            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
                            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="D0D7DE"/>'
                            f'</w:tcBorders>')
        cell._tc.get_or_add_tcPr().append(borders)
        
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_before = Pt(3)
        cp.paragraph_format.space_after = Pt(3)
        cp.paragraph_format.left_indent = Inches(0.1)
        r = cp.add_run(cmd_text)
        r.font.name = 'Consolas'
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x00, 0x33, 0x66)
        
        doc.add_paragraph().paragraph_format.space_after = Pt(2)

    def add_code_block(title_label, code_str):
        p_label = doc.add_paragraph()
        p_label.paragraph_format.space_before = Pt(4)
        p_label.paragraph_format.space_after = Pt(2)
        p_label.paragraph_format.keep_with_next = True
        run_l = p_label.add_run(f"Complete code — {title_label}:")
        run_l.font.size = Pt(9.5)
        run_l.font.bold = True
        run_l.font.color.rgb = SLATE

        table = doc.add_table(rows=1, cols=1)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        cell = table.cell(0, 0)
        cell.width = Inches(6.8)
        
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8F9FA"/>')
        cell._tc.get_or_add_tcPr().append(shd)
        
        borders = parse_xml(f'<w:tcBorders {nsdecls("w")}>'
                            f'<w:top w:val="single" w:sz="4" w:space="0" w:color="E1E4E8"/>'
                            f'<w:left w:val="single" w:sz="8" w:space="0" w:color="1B365D"/>'
                            f'<w:bottom w:val="single" w:sz="4" w:space="0" w:color="E1E4E8"/>'
                            f'<w:right w:val="single" w:sz="4" w:space="0" w:color="E1E4E8"/>'
                            f'</w:tcBorders>')
        cell._tc.get_or_add_tcPr().append(borders)
        
        cp = cell.paragraphs[0]
        cp.paragraph_format.space_before = Pt(4)
        cp.paragraph_format.space_after = Pt(4)
        cp.paragraph_format.line_spacing = 1.05
        cp.paragraph_format.left_indent = Inches(0.08)
        
        r = cp.add_run(code_str.strip())
        r.font.name = 'Consolas'
        r.font.size = Pt(8.5)
        r.font.color.rgb = CODE_COLOR
        
        doc.add_paragraph().paragraph_format.space_after = Pt(6)

    # ---------------- DOCUMENT CONTENT ----------------
    add_title("SMASHKARTS — COMPLETE HYBRID TESTING MANUAL")
    add_subtitle("18 × 20 ft Full-Track Mosaic | 6 Stationary ArUco Markers | OpenCV Vision Node + ESP32 Kalman Filter + Next.js Live Website")

    # SECTION 0: Architecture & Replacement Checklist
    add_heading_1("0. System Architecture & Hardware Customization Checklist")
    doc.add_paragraph(
        "Feasibility: YES. Because a single 1080p camera covers an 18 × 10 ft ground footprint while the full racing track is 18 × 20 ft, the track is divided into two synchronized zones with an end-to-end 3-tier architecture:"
    )
    doc.add_paragraph(
        "• Tier 1 — OpenCV Vision Node (PC): Observes the Right Half (Live Zone, X in [900, 1800] px / [2.74, 5.49] m). When a car is in this zone, OpenCV tracks car color centroids, applies roof-height parallax correction, converts pixel coordinates (u, v) into physical coordinates (x_m, y_m), and sends UDP packets at 30 Hz to each car's ESP32.",
        style='List Bullet'
    )
    doc.add_paragraph(
        "• Tier 2 — Sensor Fusion & Kalman Filter Node (ESP32 on Car): Runs an Extended Kalman Filter (EKF) combining high-rate (100 Hz) IMU (BNO086) + Wheel Encoder (AMT103) dead-reckoning with the OpenCV absolute position packets. When in the Live Zone, OpenCV updates eliminate accumulated IMU drift. When the car enters the Left Half (Dead Zone, X in [0, 900] px), the filter seamlessly propagates position using pure odometry. The ESP32 sends a single, fused ground-truth coordinate (x_m, y_m) directly to the Next.js website endpoint.",
        style='List Bullet'
    )
    doc.add_paragraph(
        "• Tier 3 — Next.js Web Dashboard: Exposes /api/telemetry to receive the fused physical coordinates (x_m, y_m) from the ESP32. The website converts physical metres back to canvas pixels: x_px = x_m * PX_PER_M, y_px = y_m * PX_PER_M (PX_PER_M = 100 / 0.3048 = 328.084 px/m), renders cars live over track_reference.png, and evaluates race progress and laps from centerline.json.",
        style='List Bullet'
    )

    add_callout(
        "CRITICAL: HARDWARE & NETWORK VALUES YOU MUST CHANGE BEFORE LIVE RACING",
        "The following parameters are template placeholders in the code below and MUST be replaced with your actual physical setup values:\n\n"
        "1. NEXT.JS WEBSITE API ENDPOINT:\n"
        "   • In esp32/firmware/main.cpp: Change `nextjs_endpoint` from 'http://192.168.1.50:3000/api/telemetry' to your actual Next.js PC server IP.\n\n"
        "2. ESP32 CAR IP & MAC ADDRESSES (FOR ALL 3 CARS):\n"
        "   • In track/hybrid_tracking.py: Change `ESP_CAR_IPS` with the reserved static IP addresses of each car's ESP32 on your Wi-Fi router (e.g., Car 1 = 192.168.1.101, Car 2 = 192.168.1.102, Car 3 = 192.168.1.103).\n"
        "   • In esp32/firmware/main.cpp: Enter your local 2.4 GHz Wi-Fi SSID and password.\n\n"
        "3. ACTUAL MEASURED ARUCO TAG COORDINATES (TAG_XY):\n"
        "   • In track/hybrid_config.py: Measure the exact metric distances (in metres) of the six tag centers from your surveyed track origin (0, 0).\n\n"
        "4. CAMERA & CAR ROOF HEIGHTS (FOR PARALLAX CORRECTION):\n"
        "   • In track/hybrid_tracking.py: Measure exact lens height above the floor (`CAMERA_HEIGHT_M = 3.65`) and physical car roof height above the floor (`ROOF_HEIGHT_M = 0.10`).\n\n"
        "5. CAR HSV COLOR CALIBRATION:\n"
        "   • In track/hybrid_config.py: Run camera/pick_hsv_color.py under live ambient race lighting to update `CAR_CONFIGS` for Red, Blue, and Green."
    )

    # Summary Customization Table
    doc.add_paragraph("Summary Table of Parameters to Replace:", style='List Bullet')
    table = doc.add_table(rows=6, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Parameter / Setting", "File Location", "Placeholder / Default", "What You Must Replace It With"]
    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="1B365D"/>')
        cell._tc.get_or_add_tcPr().append(shd)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h)
        r.font.bold = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(255, 255, 255)

    data = [
        ("Next.js Website URL", "esp32/firmware/main.cpp", "http://192.168.1.50:3000/api/telemetry", "Local IP of PC running Next.js (find with ipconfig)"),
        ("3 Cars ESP32 IPs", "track/hybrid_tracking.py", "192.168.1.101, 102, 103", "Static DHCP IPs / MAC address reservations on router"),
        ("Wi-Fi SSID & Password", "esp32/firmware/main.cpp", "RaceTrack_WiFi / TrackPassword123", "Your race router 2.4 GHz credentials"),
        ("Marker Coordinates", "track/hybrid_config.py", "TAG_XY = {...}", "Tape-measured tag centers in metres from (0,0)"),
        ("Camera & Car Heights", "track/hybrid_tracking.py", "CAM_H=3.65m, ROOF_H=0.10m", "Tape-measured floor-to-lens and floor-to-roof heights")
    ]
    for row_idx, row_data in enumerate(data, start=1):
        for col_idx, text in enumerate(row_data):
            cell = table.cell(row_idx, col_idx)
            shd_col = "F8F9FA" if row_idx % 2 == 1 else "FFFFFF"
            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{shd_col}"/>')
            cell._tc.get_or_add_tcPr().append(shd)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(text)
            r.font.size = Pt(8)

    doc.add_paragraph().paragraph_format.space_after = Pt(8)

    # SECTION 1
    add_heading_1("1. Install Python Packages and Detect Camera")
    doc.add_paragraph("Create a .venv first if needed: py -m venv .venv. All commands run from the project root.")
    add_command(r".\.venv\Scripts\python.exe -m pip install --upgrade numpy opencv-contrib-python requests")
    
    add_file_title("camera/camera_detect.py")
    doc.add_paragraph("Scans video capture indices (0 to 4) to verify connected USB webcams and active frame resolutions.")
    add_command(r".\.venv\Scripts\python.exe camera\camera_detect.py")
    add_code_block("save as camera/camera_detect.py", """import cv2

found = []
for index in range(5):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if cap.isOpened():
        ret, frame = cap.read()
        if ret and frame is not None:
            height, width = frame.shape[:2]
            print(f"Camera index {index}: {width}x{height}")
            found.append(index)
    cap.release()

print("Available camera indices:", found)
""")

    # SECTION 2
    add_heading_1("2. Camera Test")
    add_file_title("camera/camera_test.py")
    doc.add_paragraph("Tests 1920×1080@30fps MJPG stream from the selected camera index and displays a live diagnostic feed.")
    add_command(r".\.venv\Scripts\python.exe camera\camera_test.py")
    add_code_block("save as camera/camera_test.py", """import cv2

# >>> TODO: REPLACE THIS <<< If camera_detect.py found your camera at index 1 or 2, update CAMERA_INDEX here
CAMERA_INDEX = 0

def open_camera(index):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened():
        raise RuntimeError("Camera could not open")
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_AUTO_WB, 0)
    cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 5500)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, 100)
    return cap

cap = open_camera(CAMERA_INDEX)
print("Testing 1920x1080@30fps MJPG stream. Press Q to exit.")

while True:
    ok, frame = cap.read()
    if not ok: break
    cv2.imshow("Camera Test 960x540", cv2.resize(frame, (960, 540)))
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()
""")

    # SECTION 3
    add_heading_1("3. Configure Six Markers and Full-Track Coordinates")
    add_file_title("track/hybrid_config.py")
    doc.add_paragraph("Defines global raster geometry (W=1800, H=1000 px, 100 px/ft), physical tag coordinates, clockwise corner sequences for both halves, HSV color profiles, and the homography generator make_H().")
    add_code_block("save as track/hybrid_config.py", """import cv2, numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent

# >>> TODO: REPLACE THIS <<< Match your working camera index from camera_test.py
CAMERA_INDEX = 0; CAM_W = 1920; CAM_H = 1080
W = 1800; H = 1000; PX_PER_M = 100 / 0.3048

# >>> TODO: REPLACE THIS <<< Measure exact physical tag center coordinates in metres on your floor
# Example coordinates for 18x10 ft per half (Tag 0 & 3 are the shared center seam markers)
TAG_XY = {
    0: (9 * 0.3048, 0.0),            # Center Seam Top
    1: (18 * 0.3048, 0.0),           # Right Top
    2: (18 * 0.3048, 10 * 0.3048),   # Right Bottom
    3: (9 * 0.3048, 10 * 0.3048),    # Center Seam Bottom
    4: (0.0, 0.0),                   # Left Top
    5: (0.0, 10 * 0.3048)            # Left Bottom
}

# Clockwise corners [TL, TR, BR, BL] matching physical board layout
HALVES = {
    'right': [0, 1, 2, 3],
    'left':  [4, 0, 3, 5]
}

# >>> TODO: REPLACE THIS <<< Run camera/pick_hsv_color.py to calibrate your actual car colors under track lighting
CAR_CONFIGS = {
    'Car 1 Red': [
        (np.array([0, 120, 50]), np.array([10, 255, 255])),
        (np.array([168, 120, 50]), np.array([179, 255, 255]))
    ],
    'Car 2 Blue': [
        (np.array([100, 120, 50]), np.array([128, 255, 255]))
    ],
    'Car 3 Green': [
        (np.array([42, 100, 50]), np.array([82, 255, 255]))
    ]
}
COLORS = {'Car 1 Red': (0, 0, 255), 'Car 2 Blue': (255, 0, 0), 'Car 3 Green': (0, 255, 0)}

def camera():
    cap = cv2.VideoCapture(CAMERA_INDEX, cv2.CAP_DSHOW)
    if not cap.isOpened(): raise RuntimeError('Webcam unavailable')
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_AUTO_WB, 0); cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 5500)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, 100)
    return cap

def detector():
    params = cv2.aruco.DetectorParameters()
    params.cornerRefinementMethod = cv2.aruco.CORNER_REFINE_SUBPIX
    return cv2.aruco.ArucoDetector(cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50), params)

def xy_to_pixel(x, y):
    return np.array([x * PX_PER_M, y * PX_PER_M], dtype=np.float32)

def pixel_to_xy(px_x, px_y):
    return float(px_x / PX_PER_M), float(px_y / PX_PER_M)

def make_H(frame, ids_needed):
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is None: return None
    found = {int(i): c[0].mean(axis=0) for c, i in zip(corners, ids.flatten())}
    if not all(i in found for i in ids_needed): return None

    src = np.float32([found[i] for i in ids_needed])
    half_W = W / 2.0

    # Left half maps to [0, half_W]; Right half maps to [half_W, W]
    if list(ids_needed) == list(HALVES['left']):
        dst = np.float32([
            [0, 0],             # Tag 4
            [half_W, 0],        # Tag 0 (seam)
            [half_W, H - 1],    # Tag 3 (seam)
            [0, H - 1]          # Tag 5
        ])
    else:
        dst = np.float32([
            [half_W, 0],        # Tag 0 (seam)
            [W - 1, 0],         # Tag 1
            [W - 1, H - 1],     # Tag 2
            [half_W, H - 1]     # Tag 3 (seam)
        ])
    return cv2.getPerspectiveTransform(src, dst)

def load_progress():
    line = np.load(P / 'dense_centerline.npy'); cum = np.load(P / 'cumulative_distance.npy')
    length = float(np.load(P / 'lap_length.npy'))
    mask = cv2.imread(str(P / 'track_mask.png'), 0)
    if mask is None: raise FileNotFoundError('track_mask.png')
    return line, cum, length, mask

def progress_at(x, y, line, cum, length, mask):
    ix, iy = round(x), round(y)
    if not (0 <= ix < mask.shape[1] and 0 <= iy < mask.shape[0]): return None
    if mask[iy, ix] != 255: return None
    idx = int(np.argmin(np.sum((line - np.array([x, y])) ** 2, axis=1)))
    return float(cum[idx] / length * 100.0)
""")

    # SECTION 4
    add_heading_1("4. Capture First Half, Then Second Half")
    add_file_title("track/capture_halves.py")
    doc.add_paragraph("Sequentially captures the Right half (tags 0, 1, 2, 3) and Left half (tags 4, 0, 3, 5). The camera is moved between captures; the track and tags on the ground must remain completely stationary. Press S to save homography and warped preview; Q to quit.")
    add_command(r".\.venv\Scripts\python.exe track\capture_halves.py right" + "\n" + r".\.venv\Scripts\python.exe track\capture_halves.py left")
    add_code_block("save as track/capture_halves.py", """import cv2, sys, numpy as np
from hybrid_config import *

side = sys.argv[1].lower() if len(sys.argv) > 1 else ""
if side not in HALVES:
    raise SystemExit("Usage: python capture_halves.py right OR left")

cap = camera()
if cap is None or not cap.isOpened():
    raise SystemExit("ERROR: Could not open camera")

aruco_detector = detector()
hom = None; saved = False

try:
    while True:
        ok, frame = cap.read()
        if not ok or frame is None: break
        fh, fw = frame.shape[:2]

        view = frame.copy()
        corners, ids, _ = aruco_detector.detectMarkers(frame)
        if ids is not None and len(ids):
            cv2.aruco.drawDetectedMarkers(view, corners, ids)
            ids_text = ",".join(map(str, ids.flatten()))
            cv2.putText(view, f"IDs: {ids_text}", (15, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        if hom is None:
            candidate = make_H(frame, HALVES[side])
            if candidate is not None:
                candidate = np.asarray(candidate, dtype=np.float64)
                if candidate.shape == (3, 3) and np.isfinite(candidate).all() and abs(np.linalg.det(candidate)) >= 1e-12:
                    hom = candidate
                    print(f"Homography acquired for {side}")

        if hom is not None:
            warped = cv2.warpPerspective(frame, hom, (int(W), int(H)), flags=cv2.INTER_LINEAR,
                                         borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0))
            source_mask = np.full((fh, fw), 255, dtype=np.uint8)
            valid = cv2.warpPerspective(source_mask, hom, (int(W), int(H)), flags=cv2.INTER_NEAREST)
            coverage = 100.0 * np.count_nonzero(valid) / valid.size
            preview = cv2.resize(warped, (900, 500), interpolation=cv2.INTER_AREA)
            cv2.putText(preview, f"Coverage: {coverage:.1f}%", (12, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
            cv2.imshow("Global warp preview", preview)
        else:
            waiting = np.zeros((400, 600, 3), dtype=np.uint8)
            cv2.putText(waiting, "Waiting for valid homography", (25, 190), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 200, 255), 2)
            cv2.imshow("Global warp preview", waiting)

        cv2.imshow("Camera", cv2.resize(view, (960, 540)))
        key = cv2.waitKey(1) & 0xFF
        if key == ord("s"):
            if hom is None: continue
            warped = cv2.warpPerspective(frame, hom, (int(W), int(H)))
            valid = cv2.warpPerspective(np.full((fh, fw), 255, dtype=np.uint8), hom, (int(W), int(H)), flags=cv2.INTER_NEAREST)
            np.save(P / f"H_{side}.npy", hom)
            cv2.imwrite(str(P / f"{side}_warped.png"), warped)
            cv2.imwrite(str(P / f"{side}_valid.png"), valid)
            saved = True
            print(f"Saved {side} homography, warp and mask")
        elif key == ord("r"):
            hom = None
            print("Homography reset; recalculating...")
        elif key == ord("q"):
            break
finally:
    cap.release()
    cv2.destroyAllWindows()

if not saved:
    print("WARNING: No capture saved")
""")

    # SECTION 5
    add_heading_1("5. Merge Left and Right Captures into Full-Track Map")
    add_file_title("track/merge_halves.py")
    doc.add_paragraph("Stitches right_warped.png and left_warped.png side-by-side into a single unified 1800×1000 px track reference (track_reference.png), applying an alpha blend across the central seam (half_W).")
    add_command(r".\.venv\Scripts\python.exe track\merge_halves.py")
    add_code_block("save as track/merge_halves.py", """import cv2, numpy as np
from pathlib import Path
from hybrid_config import W, H

P = Path(__file__).resolve().parent

right_img = cv2.imread(str(P / "right_warped.png"))
right_mask = cv2.imread(str(P / "right_valid.png"), 0)
left_img = cv2.imread(str(P / "left_warped.png"))
left_mask = cv2.imread(str(P / "left_valid.png"), 0)

if right_img is None or left_img is None:
    raise FileNotFoundError("Run capture_halves.py for both 'right' and 'left' before merging.")

full_track = np.zeros((H, W, 3), dtype=np.uint8)

m_right = (right_mask > 0)
m_left = (left_mask > 0)

half_W = int(W // 2)
seam_margin = 20

# Bound masks to their respective half zones with seam overlap
m_left[:, half_W + seam_margin:] = False
m_right[:, :half_W - seam_margin] = False

full_track[m_right] = right_img[m_right]
full_track[m_left] = left_img[m_left]

overlap = m_right & m_left
if np.any(overlap):
    blended = cv2.addWeighted(right_img, 0.5, left_img, 0.5, 0)
    full_track[overlap] = blended[overlap]

cv2.imwrite(str(P / "track_reference.png"), full_track)
print("Successfully generated and saved track_reference.png!")

cv2.imshow("Merged Full Track Reference", cv2.resize(full_track, (900, 500)))
cv2.waitKey(0)
cv2.destroyAllWindows()
""")

    # SECTION 6
    add_heading_1("6. Paint the Drivable Area Green and Save Binary Mask")
    add_file_title("track/create_mask.py")
    doc.add_paragraph("Interactive paint tool. Left-click/drag paints valid road green (value 255); right-click erases; '+' and '-' adjust brush size. Press S to save track_mask.png; Q exits.")
    add_command(r".\.venv\Scripts\python.exe track\create_mask.py")
    add_code_block("save as track/create_mask.py", """import cv2, numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent
image = cv2.imread(str(P / "track_reference.png"))
if image is None: raise FileNotFoundError("track_reference.png")

mask = np.zeros(image.shape[:2], np.uint8); brush = 15; mode = None

def mouse(event, x, y, flags, data):
    global mode
    if event == cv2.EVENT_LBUTTONDOWN: mode = 255
    if event == cv2.EVENT_RBUTTONDOWN: mode = 0
    if event in (cv2.EVENT_LBUTTONUP, cv2.EVENT_RBUTTONUP): mode = None
    if mode is not None and (0 <= x < mask.shape[1] and 0 <= y < mask.shape[0]):
        cv2.circle(mask, (x, y), brush, mode, -1)

cv2.namedWindow("Paint mask"); cv2.setMouseCallback("Paint mask", mouse)

while True:
    overlay = image.copy(); overlay[mask == 255] = (0, 255, 0)
    cv2.imshow("Paint mask", cv2.addWeighted(image, 0.6, overlay, 0.4, 0))
    key = cv2.waitKey(20) & 0xFF
    if key == ord("s"):
        cv2.imwrite(str(P / "track_mask.png"), mask); print("Mask saved as track_mask.png")
    elif key == ord("r"): mask[:] = 0
    elif key in (ord("+"), ord("=")): brush += 3
    elif key == ord("-"): brush = max(2, brush - 3)
    elif key == ord("q"): break

cv2.destroyAllWindows()
""")

    # SECTION 7
    add_heading_1("7. Extract All Valid Track Pixels")
    add_file_title("track/extract_pixels.py")
    doc.add_paragraph("Parses track_mask.png and exports the array of all valid (X, Y) pixel indices into track_pixels.npy for fast vectorized containment checking.")
    add_command(r".\.venv\Scripts\python.exe track\extract_pixels.py")
    add_code_block("save as track/extract_pixels.py", """import cv2, numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent
mask = cv2.imread(str(P / "track_mask.png"), 0)
if mask is None: raise FileNotFoundError("track_mask.png")

y, x = np.where(mask == 255)
pixels = np.column_stack((x, y))
np.save(P / "track_pixels.npy", pixels)
print("Valid pixels extracted:", len(pixels))
""")

    # SECTION 8
    add_heading_1("8. Draw One Closed Red Centreline Across Both Halves")
    add_file_title("track/draw_centerline.py")
    doc.add_paragraph("Interactive tool to define the ideal racing line. Click points in sequence along the centre of the drivable road, starting at the Finish Line and following the race direction. 'u' undoes last point; 's' saves centerline_points.npy and exports track_centerline_preview.png; 'q' exits.")
    add_command(r".\.venv\Scripts\python.exe track\draw_centerline.py")
    add_code_block("save as track/draw_centerline.py", """import cv2, numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent
image = cv2.imread(str(P / "track_reference.png"))
mask = cv2.imread(str(P / "track_mask.png"), 0)
if image is None or mask is None: raise FileNotFoundError("Track image/mask")

pts = []

def mouse(event, x, y, flags, data):
    if event == cv2.EVENT_LBUTTONDOWN:
        if mask[y, x] == 255:
            pts.append((x, y)); print("Added", x, y)
        else:
            print("Click strictly on white track area")

cv2.namedWindow("Centerline"); cv2.setMouseCallback("Centerline", mouse)

while True:
    view = image.copy()
    if pts:
        for pt in pts: cv2.circle(view, pt, 3, (0, 0, 255), -1)
        if len(pts) > 1: cv2.polylines(view, [np.array(pts, np.int32)], False, (0, 0, 255), 2)
        if len(pts) > 2: cv2.line(view, pts[-1], pts[0], (0, 0, 255), 2)
    cv2.imshow("Centerline", view)
    key = cv2.waitKey(20) & 0xFF
    if key == ord("u") and pts: pts.pop()
    elif key == ord("s") and len(pts) >= 3:
        np.save(P / "centerline_points.npy", np.array(pts + [pts[0]], np.float32))
        cv2.imwrite(str(P / "track_centerline_preview.png"), view)
        print("Centerline saved (centerline_points.npy & track_centerline_preview.png)")
    elif key == ord("q"): break

cv2.destroyAllWindows()
""")

    # SECTION 9
    add_heading_1("9. Calculate Centreline Distance and Click-Test Progress")
    add_file_title("track/calculate_progress.py")
    doc.add_paragraph("Resamples centerline_points.npy into 1-pixel dense intervals and computes cumulative path length in metres.")
    add_command(r".\.venv\Scripts\python.exe track\calculate_progress.py")
    add_code_block("save as track/calculate_progress.py", """import numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent
points = np.load(P / "centerline_points.npy")
if len(points) < 4: raise ValueError("Need closed centerline")

dense = [points[0]]; cum = [0.0]; total = 0.0

for a, b in zip(points[:-1], points[1:]):
    length = float(np.linalg.norm(b - a))
    n = max(1, int(np.ceil(length)))
    for j in range(1, n + 1):
        pt = a + (b - a) * (j / n)
        total += float(np.linalg.norm(pt - dense[-1]))
        dense.append(pt); cum.append(total)

if total <= 0: raise ValueError("Lap length is zero")

np.save(P / "dense_centerline.npy", np.array(dense[:-1]))
np.save(P / "cumulative_distance.npy", np.array(cum[:-1]))
np.save(P / "lap_length.npy", np.array(total))
print("Points:", len(dense) - 1, "Lap length (px):", round(total, 2))
""")

    add_file_title("track/test_progress.py")
    doc.add_paragraph("Interactive validation tool. Click anywhere on the track to test whether it registers as ON TRACK and verify that progress percentage smoothly increases from 0% to 100% along the driving line.")
    add_command(r".\.venv\Scripts\python.exe track\test_progress.py")
    add_code_block("save as track/test_progress.py", """import cv2, numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent
img = cv2.imread(str(P / "track_reference.png"))
mask = cv2.imread(str(P / "track_mask.png"), 0)
line = np.load(P / "dense_centerline.npy")
cum = np.load(P / "cumulative_distance.npy")
length = float(np.load(P / "lap_length.npy"))

def mouse(event, x, y, flags, data):
    if event != cv2.EVENT_LBUTTONDOWN: return
    if mask[y, x] != 255:
        print((x, y), "OFF TRACK")
        return
    idx = np.argmin(np.sum((line - np.array([x, y])) ** 2, axis=1))
    print(f"Clicked ({x}, {y}) -> ON TRACK, Progress: {cum[idx] / length * 100.0:.2f}%")

cv2.namedWindow("Test progress"); cv2.setMouseCallback("Test progress", mouse)

while True:
    view = img.copy()
    cv2.polylines(view, [line.astype(np.int32)], True, (0, 0, 255), 2)
    cv2.imshow("Test progress", view)
    if cv2.waitKey(20) & 0xFF == ord("q"): break

cv2.destroyAllWindows()
""")

    # SECTION 10
    add_heading_1("10. Move Camera to Permanent Right-Half Position and Recalibrate")
    add_file_title("track/recalibrate_right.py")
    doc.add_paragraph("Before racing, mount the live camera in its final fixed position facing the Right half. Recalibrates against the 4 markers [0, 1, 2, 3] and saves H_right_live.npy without disturbing the full reference mosaic.")
    add_command(r".\.venv\Scripts\python.exe track\recalibrate_right.py")
    add_code_block("save as track/recalibrate_right.py", """import cv2, numpy as np
from hybrid_config import *

cap = camera()
saved = False
print("Align camera to the Right half (tags 0, 1, 2, 3). Press S to save; Q to quit.")

while True:
    ok, frame = cap.read()
    if not ok: break
    hom = make_H(frame, HALVES['right'])
    view = frame.copy()
    corners, ids, _ = detector().detectMarkers(frame)
    if ids is not None:
        cv2.aruco.drawDetectedMarkers(view, corners, ids)
    if hom is not None:
        warp = cv2.warpPerspective(frame, hom, (W, H))
        cv2.imshow('Right Live Warp Preview', cv2.resize(warp, (900, 500)))
    cv2.imshow('Live Camera Feed', cv2.resize(view, (960, 540)))
    key = cv2.waitKey(1) & 0xFF
    if key == ord('s') and hom is not None:
        np.save(P / 'H_right_live.npy', hom)
        saved = True
        print('Saved H_right_live.npy successfully!')
    if key == ord('q'): break

cap.release()
cv2.destroyAllWindows()
if not saved: print('WARNING: No live calibration saved')
""")

    # SECTION 11
    add_heading_1("11. Calibrate HSV Colours in Sun and Shadow")
    add_file_title("camera/pick_hsv_color.py")
    doc.add_paragraph("Click on car roofs under live racing light and shadows to sample Hue/Saturation/Value and obtain suggested HSV bounds. Update CAR_CONFIGS in hybrid_config.py accordingly.")
    add_command(r".\.venv\Scripts\python.exe camera\pick_hsv_color.py")
    add_code_block("save as camera/pick_hsv_color.py", """import cv2, numpy as np

# >>> TODO: REPLACE THIS <<< Match your working camera index
CAMERA_INDEX = 0

def open_camera(index):
    cap = cv2.VideoCapture(index, cv2.CAP_DSHOW)
    if not cap.isOpened(): raise RuntimeError("Camera could not open")
    cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*'MJPG'))
    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1920); cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 1080)
    cap.set(cv2.CAP_PROP_FPS, 30)
    cap.set(cv2.CAP_PROP_AUTO_WB, 0); cap.set(cv2.CAP_PROP_WB_TEMPERATURE, 5500)
    cap.set(cv2.CAP_PROP_BRIGHTNESS, 100)
    return cap

cap = open_camera(CAMERA_INDEX); last = None
print("Click the centre of a matte car roof; Q exits")

def click(event, x, y, flags, param):
    global last
    if event == cv2.EVENT_LBUTTONDOWN and last is not None:
        hsv = cv2.cvtColor(last, cv2.COLOR_BGR2HSV)
        sx = min(last.shape[1] - 1, int(x * last.shape[1] / 960))
        sy = min(last.shape[0] - 1, int(y * last.shape[0] / 540))
        h, s, v = [int(z) for z in hsv[sy, sx]]
        if h <= 10 or h >= 168:
            ranges = [(0, max(10, h + 5)), (max(168, h - 5), 179)]
        else:
            ranges = [(max(0, h - 8), min(179, h + 8))]
        lo_s, hi_s = max(0, s - 50), min(255, s + 50)
        lo_v, hi_v = max(0, v - 60), min(255, v + 40)
        print(f"Clicked HSV: [{h}, {s}, {v}]")
        for lo_h, hi_h in ranges:
            print("lower = np.array([%d, %d, %d])" % (lo_h, lo_s, lo_v))
            print("upper = np.array([%d, %d, %d])" % (hi_h, hi_s, hi_v))

cv2.namedWindow("HSV picker 960x540")
cv2.setMouseCallback("HSV picker 960x540", click)

while True:
    ok, frame = cap.read()
    if not ok: break
    last = frame.copy()
    cv2.imshow("HSV picker 960x540", cv2.resize(frame, (960, 540)))
    if cv2.waitKey(1) & 0xFF == ord('q'): break

cap.release()
cv2.destroyAllWindows()
""")

    # SECTION 12
    add_heading_1("12. Tier 1: OpenCV Vision Node & UDP Dispatcher to ESP32")
    add_file_title("track/hybrid_tracking.py")
    doc.add_paragraph(
        "Runs on PC. Tracks car colors in the Right half (Live Zone), applies roof parallax correction, converts camera pixels into real physical coordinates in metres (x_m, y_m), and sends UDP packets directly to each car's ESP32 Kalman Filter."
    )
    add_command(r".\.venv\Scripts\python.exe track\hybrid_tracking.py")
    add_code_block("save as track/hybrid_tracking.py", """import cv2, numpy as np, socket, json, time
from hybrid_config import *

# Load assets
ref = cv2.imread(str(P / 'track_reference.png'))
if (P / 'H_right_live.npy').exists():
    Hlive = np.load(P / 'H_right_live.npy')
elif (P / 'H_right.npy').exists():
    Hlive = np.load(P / 'H_right.npy')
else:
    Hlive = np.load(P / 'perspective_matrix.npy')

centerline_path = P / 'dense_centerline.npy' if (P / 'dense_centerline.npy').exists() else (P / 'centerline_points.npy')
line = np.load(centerline_path) if centerline_path.exists() else None
cap = camera()

kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
SEAM_X_PX = int(W // 2)

# >>> TODO: REPLACE THIS <<< Measure exact physical heights on your setup:
ROOF_HEIGHT_M = 0.10      # Physical height of car roof/color patch in metres (e.g. 10 cm = 0.10)
CAMERA_HEIGHT_M = 3.65    # Vertical height from ground floor to camera lens in metres (e.g. 12 ft = 3.65)
PARALLAX = 1.0 - (ROOF_HEIGHT_M / CAMERA_HEIGHT_M)

# >>> TODO: REPLACE THIS <<< Assign static IP addresses (or Wi-Fi DHCP reservations) for each of your 3 cars:
ESP_CAR_IPS = {
    'Car 1 Red': ('192.168.1.101', 4210),   # Replace with Car 1 ESP32 IP
    'Car 2 Blue': ('192.168.1.102', 4210),  # Replace with Car 2 ESP32 IP
    'Car 3 Green': ('192.168.1.103', 4210)  # Replace with Car 3 ESP32 IP
}
udp_sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

# History dictionary to compute vx, vy, and omega (angular velocity) per car
car_history = {}

def normalize_angle(angle):
    while angle > np.pi: angle -= 2 * np.pi
    while angle < -np.pi: angle += 2 * np.pi
    return angle

def process_and_send_camera_frame(frame):
    hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
    active_cars = {}
    current_time = time.time()

    for name, ranges in CAR_CONFIGS.items():
        binary = np.zeros(hsv.shape[:2], np.uint8)
        for lo, hi in ranges:
            binary |= cv2.inRange(hsv, lo, hi)
        binary = cv2.morphologyEx(binary, cv2.MORPH_OPEN, kernel)
        binary = cv2.morphologyEx(binary, cv2.MORPH_CLOSE, kernel)
        cs, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        cs = [c for c in cs if 800 <= cv2.contourArea(c) <= 9000]
        if not cs: continue
        
        m = cv2.moments(max(cs, key=cv2.contourArea))
        if m['m00'] == 0: continue
        u = m['m10'] / m['m00']; v = m['m01'] / m['m00']
        
        # Parallax shift
        u = CAM_W / 2 + (u - CAM_W / 2) * PARALLAX
        v = CAM_H / 2 + (v - CAM_H / 2) * PARALLAX
        
        # Project through homography to full track pixel coords
        pts_in = np.float32([[[u, v]]])
        x_px, y_px = cv2.perspectiveTransform(pts_in, Hlive)[0, 0]
        
        # Live Zone Check (Right half: X >= SEAM_X_PX)
        if x_px >= SEAM_X_PX - 20:
            x_m, y_m = pixel_to_xy(x_px, y_px)
            
            # Compute 5 Values: x, y, vx, vy, omega
            vx, vy, omega = 0.0, 0.0, 0.0
            if name in car_history:
                prev_x, prev_y, prev_theta, prev_t = car_history[name]
                dt = current_time - prev_t
                if dt > 1e-4:
                    vx = (x_m - prev_x) / dt
                    vy = (y_m - prev_y) / dt
                    speed = np.hypot(vx, vy)
                    
                    # Compute heading and angular rate (omega) if car is moving
                    if speed > 0.08:
                        curr_theta = np.arctan2(vy, vx)
                        d_theta = normalize_angle(curr_theta - prev_theta)
                        omega = d_theta / dt
                        car_history[name] = (x_m, y_m, curr_theta, current_time)
                    else:
                        car_history[name] = (x_m, y_m, prev_theta, current_time)
            else:
                car_history[name] = (x_m, y_m, 0.0, current_time)

            active_cars[name] = (x_m, y_m, vx, vy, omega, x_px, y_px)
            
            # Send 5 values packet to ESP32 Kalman Filter via UDP
            if name in ESP_CAR_IPS:
                packet = json.dumps({
                    "car": name,
                    "x": round(x_m, 4),
                    "y": round(y_m, 4),
                    "vx": round(vx, 3),
                    "vy": round(vy, 3),
                    "omega": round(omega, 3),
                    "timestamp": current_time
                }).encode('utf-8')
                try:
                    udp_sock.sendto(packet, ESP_CAR_IPS[name])
                except Exception:
                    pass

    return active_cars

if __name__ == '__main__':
    print("OpenCV Vision Node active (Streaming 5 values: x, y, vx, vy, omega to ESP32)... Press Q to quit.")
    while True:
        ok, frame = cap.read()
        if not ok: break
        
        cars = process_and_send_camera_frame(frame)
        view = ref.copy()
        cv2.polylines(view, [line.astype(np.int32)], True, (0, 0, 255), 2)
        cv2.line(view, (SEAM_X_PX, 0), (SEAM_X_PX, H), (255, 255, 0), 2)
        
        for name, (xm, ym, vx, vy, omega, x_px, y_px) in cars.items():
            color = COLORS.get(name, (255, 255, 255))
            if 0 <= int(x_px) < W and 0 <= int(y_px) < H:
                cv2.circle(view, (int(x_px), int(y_px)), 9, color, -1)
                cv2.putText(view, f"{name}: pos({xm:.2f},{ym:.2f})m v({vx:.1f},{vy:.1f})m/s w={omega:.2f}", 
                            (int(x_px) + 12, int(y_px)), cv2.FONT_HERSHEY_SIMPLEX, 0.40, color, 1)
                            
        cv2.imshow("OpenCV Live Node View", cv2.resize(view, (900, 500)))
        if cv2.waitKey(1) & 0xFF == ord('q'): break

    cap.release()
    cv2.destroyAllWindows()
""")

    # SECTION 13
    add_heading_1("13. Tier 2: ESP32 Kalman Filter & Single-Stream Web Dispatcher")
    doc.add_paragraph(
        "Runs on each car's on-board ESP32. Fuses 100 Hz IMU (BNO086) + Wheel Encoder (AMT103) dead-reckoning with 30 Hz OpenCV camera packets containing 5 values: position (x, y), velocity (vx, vy), and angular velocity (omega). Automatically transitions into pure dead-reckoning in the Dead Zone without dropping tracking, and streams a single, unified physical coordinate (x_m, y_m) to the Next.js website endpoint."
    )
    add_file_title("esp32/firmware/main.cpp (Arduino / ESP-IDF)")
    add_code_block("save as esp32/firmware/main.cpp", """#include <WiFi.h>
#include <WiFiUdp.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>

// >>> TODO: REPLACE THIS <<< Enter your 2.4 GHz local race-track Wi-Fi router credentials
const char* ssid = "YOUR_WIFI_SSID";
const char* password = "YOUR_WIFI_PASSWORD";

// >>> TODO: REPLACE THIS <<< Enter the IP address and port of your PC hosting the Next.js website (e.g. 192.168.1.50)
const char* nextjs_endpoint = "http://192.168.1.50:3000/api/telemetry";

// >>> TODO: REPLACE THIS <<< Change car name for each firmware flash ("Car 1 Red", "Car 2 Blue", "Car 3 Green")
const char* CAR_NAME = "Car 1 Red";

WiFiUDP udp;
const int UDP_PORT = 4210;

// Vehicle State Vector: [x (m), y (m), vx (m/s), vy (m/s), omega (rad/s), theta (rad)]
float x_est = 0.0, y_est = 0.0, vx_est = 0.0, vy_est = 0.0, omega_est = 0.0, theta_est = 0.0;
float P[5][5] = {0}; // Covariance matrix
const float Q_pos = 0.04, Q_vel = 0.08, Q_omega = 0.02; // Process noise
const float R_pos = 0.01, R_vel = 0.05, R_omega = 0.03; // Measurement noise from OpenCV

unsigned long last_predict_time = 0;
unsigned long last_send_time = 0;

void setup() {
  Serial.begin(115200);
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) delay(100);
  udp.begin(UDP_PORT);
  
  // Initialize diagonal covariance
  for(int i=0; i<5; i++) P[i][i] = 1.0;
  last_predict_time = millis();
}

// 100 Hz Prediction step using Wheel Encoders + IMU Gyro
void predict(float dt, float delta_dist, float gyro_yaw_rate) {
  omega_est = gyro_yaw_rate;
  theta_est += omega_est * dt;
  float speed = delta_dist / dt;
  vx_est = speed * cos(theta_est);
  vy_est = speed * sin(theta_est);
  x_est += vx_est * dt;
  y_est += vy_est * dt;
  
  P[0][0] += Q_pos;
  P[1][1] += Q_pos;
  P[2][2] += Q_vel;
  P[3][3] += Q_vel;
  P[4][4] += Q_omega;
}

// 5-Value Update step when OpenCV Camera packet is received in Live Zone
void update_camera_5values(float x_cam, float y_cam, float vx_cam, float vy_cam, float omega_cam) {
  // Kalman gains
  float K_x = P[0][0] / (P[0][0] + R_pos);
  float K_y = P[1][1] / (P[1][1] + R_pos);
  float K_vx = P[2][2] / (P[2][2] + R_vel);
  float K_vy = P[3][3] / (P[3][3] + R_vel);
  float K_w = P[4][4] / (P[4][4] + R_omega);

  // Innovation update
  x_est += K_x * (x_cam - x_est);
  y_est += K_y * (y_cam - y_est);
  vx_est += K_vx * (vx_cam - vx_est);
  vy_est += K_vy * (vy_cam - vy_est);
  omega_est += K_w * (omega_cam - omega_est);

  // Covariance update
  P[0][0] *= (1.0 - K_x);
  P[1][1] *= (1.0 - K_y);
  P[2][2] *= (1.0 - K_vx);
  P[3][3] *= (1.0 - K_vy);
  P[4][4] *= (1.0 - K_w);
}

void loop() {
  unsigned long now = millis();
  float dt = (now - last_predict_time) / 1000.0;
  if (dt >= 0.01) { // 100 Hz
    float d_dist = 0.05;  // >>> Read AMT103 encoder tick distance in metres <<<
    float yaw_rate = 0.0; // >>> Read BNO086 gyro yaw rate in rad/s <<<
    predict(dt, d_dist, yaw_rate);
    last_predict_time = now;
  }

  // Check for incoming OpenCV Camera UDP packet (5 values: x, y, vx, vy, omega)
  int packetSize = udp.parsePacket();
  if (packetSize) {
    char packetBuffer[255];
    int len = udp.read(packetBuffer, 254);
    packetBuffer[len] = 0;
    StaticJsonDocument<300> doc;
    deserializeJson(doc, packetBuffer);
    
    float x_cam = doc["x"];
    float y_cam = doc["y"];
    float vx_cam = doc["vx"];
    float vy_cam = doc["vy"];
    float omega_cam = doc["omega"];
    
    update_camera_5values(x_cam, y_cam, vx_cam, vy_cam, omega_cam);
  }

  // Stream Single Fused Physical Coordinate to Next.js Website at 30 Hz
  if (now - last_send_time >= 33) {
    last_send_time = now;
    if (WiFi.status() == WL_CONNECTED) {
      HTTPClient http;
      http.begin(nextjs_endpoint);
      http.addHeader("Content-Type", "application/json");
      String payload = "{\"car\":\"" + String(CAR_NAME) +
                       "\",\"x_m\":" + String(x_est, 4) +
                       ",\"y_m\":" + String(y_est, 4) +
                       ",\"theta\":" + String(theta_est, 3) +
                       ",\"vx\":" + String(vx_est, 3) +
                       ",\"vy\":" + String(vy_est, 3) +
                       ",\"omega\":" + String(omega_est, 3) +
                       ",\"timestamp\":" + String(now) + "}";
      http.POST(payload);
      http.end();
    }
  }
}
""")

    # SECTION 14
    add_heading_1("14. Tier 3: Next.js Website API & Live Radar Canvas Component")
    doc.add_paragraph(
        "Website Architecture:\n"
        "• API Route (/api/telemetry): Receives single ground-truth physical coordinates (x_m, y_m) from each car's ESP32 Kalman Filter.\n"
        "• Coordinate Converter: Next.js converts physical metres to canvas pixels on the fly:\n"
        "     x_px = x_m * PX_PER_M\n"
        "     y_px = y_m * PX_PER_M\n"
        "  where PX_PER_M = 100 / 0.3048 = 328.084 px/m.\n"
        "• Live Radar Component: Draws cars smoothly over track_reference.png and calculates lap progress."
    )
    add_file_title("nextjs-app/app/api/telemetry/route.ts (Next.js App Router)")
    add_code_block("save as app/api/telemetry/route.ts", """import { NextResponse } from 'next/server';

let carStateStore: Record<string, any> = {};

export async function POST(request: Request) {
  try {
    const data = await request.json();
    const { car, x_m, y_m, theta, timestamp } = data;

    // Standard conversion factor: 100 pixels per foot = 328.084 px/m
    const PX_PER_M = 100 / 0.3048;

    // Convert physical metres to 1800x1000 canvas raster pixels
    const x_px = x_m * PX_PER_M;
    const y_px = y_m * PX_PER_M;

    carStateStore[car] = {
      car,
      x_m: Number(x_m),
      y_m: Number(y_m),
      x_px: Math.round(x_px * 10) / 10,
      y_px: Math.round(y_px * 10) / 10,
      theta: Number(theta || 0),
      timestamp: timestamp || Date.now()
    };

    return NextResponse.json({ status: 'ok', car: carStateStore[car] });
  } catch (err: any) {
    return NextResponse.json({ status: 'error', message: err.message }, { status: 400 });
  }
}

export async function GET() {
  return NextResponse.json(carStateStore);
}
""")

    add_file_title("nextjs-app/components/LiveTrackMap.tsx (Next.js Client Component)")
    add_code_block("save as components/LiveTrackMap.tsx", """'use client';
import { useEffect, useRef, useState } from 'react';

interface CarTelemetry {
  car: string;
  x_m: number;
  y_m: number;
  x_px: number;
  y_px: number;
  theta: number;
}

export default function LiveTrackMap() {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const [cars, setCars] = useState<Record<string, CarTelemetry>>({});

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const bg = new Image();
    bg.src = '/track_reference.png'; // Place your merged track_reference.png inside public/ folder

    const timer = setInterval(async () => {
      try {
        const res = await fetch('/api/telemetry', { cache: 'no-store' });
        const data = await res.json();
        setCars(data);

        // Render Background Map
        ctx.clearRect(0, 0, 1800, 1000);
        ctx.drawImage(bg, 0, 0, 1800, 1000);

        // Render Cars
        Object.values(data).forEach((c: any) => {
          ctx.save();
          ctx.translate(c.x_px, c.y_px);
          ctx.rotate(c.theta || 0);

          // Car Body
          ctx.beginPath();
          ctx.arc(0, 0, 14, 0, Math.PI * 2);
          ctx.fillStyle = c.car.includes('Red') ? '#FF2222' : c.car.includes('Blue') ? '#0066FF' : '#00DD44';
          ctx.fill();
          ctx.strokeStyle = '#FFFFFF';
          ctx.lineWidth = 3;
          ctx.stroke();

          // Heading direction pointer
          ctx.beginPath();
          ctx.moveTo(0, 0);
          ctx.lineTo(20, 0);
          ctx.strokeStyle = '#FFFF00';
          ctx.lineWidth = 3;
          ctx.stroke();

          ctx.restore();

          // Car Name Label
          ctx.font = 'bold 14px sans-serif';
          ctx.fillStyle = '#FFFFFF';
          ctx.fillText(c.car, c.x_px + 18, c.y_px + 5);
        });
      } catch (err) {}
    }, 33); // 30 FPS update

    return () => clearInterval(timer);
  }, []);

  return (
    <div className="flex flex-col items-center p-4 bg-slate-900 rounded-xl shadow-2xl">
      <h2 className="text-xl font-bold text-white mb-2">Live Race Radar (18 × 20 ft)</h2>
      <canvas ref={canvasRef} width={1800} height={1000} className="w-full max-w-5xl rounded-lg border border-slate-700 shadow-inner" />
    </div>
  );
}
""")

    # SECTION 15
    add_heading_1("15. Complete First-Time Command Sequence")
    seq_commands = (
        r".\.venv\Scripts\python.exe camera\camera_detect.py" + "\n" +
        r".\.venv\Scripts\python.exe camera\camera_test.py" + "\n" +
        r"# Verify TAG_XY in track/hybrid_config.py" + "\n" +
        r".\.venv\Scripts\python.exe track\capture_halves.py right" + "\n" +
        r"# Move camera to Left half WITHOUT moving ground track or tags" + "\n" +
        r".\.venv\Scripts\python.exe track\capture_halves.py left" + "\n" +
        r".\.venv\Scripts\python.exe track\merge_halves.py" + "\n" +
        r".\.venv\Scripts\python.exe track\create_mask.py" + "\n" +
        r".\.venv\Scripts\python.exe track\extract_pixels.py" + "\n" +
        r".\.venv\Scripts\python.exe track\draw_centerline.py" + "\n" +
        r".\.venv\Scripts\python.exe track\calculate_progress.py" + "\n" +
        r".\.venv\Scripts\python.exe track\test_progress.py" + "\n" +
        r"# Mount camera in permanent Right-half race position" + "\n" +
        r".\.venv\Scripts\python.exe track\recalibrate_right.py" + "\n" +
        r".\.venv\Scripts\python.exe camera\pick_hsv_color.py" + "\n" +
        r"# Start Next.js website (npm run dev), flash ESP32, then run OpenCV Vision Node:" + "\n" +
        r".\.venv\Scripts\python.exe track\hybrid_tracking.py"
    )
    add_command(seq_commands)

    # SECTION 16
    add_heading_1("16. Subsequent Test Days (Day-to-Day Workflow)")
    doc.add_paragraph("A. Same physical track, camera remounted:")
    add_command(
        r".\.venv\Scripts\python.exe track\recalibrate_right.py" + "\n" +
        r".\.venv\Scripts\python.exe camera\pick_hsv_color.py" + "\n" +
        r".\.venv\Scripts\python.exe track\hybrid_tracking.py"
    )
    doc.add_paragraph("B. Same setup, lighting changed (sun vs shadow):")
    add_command(
        r".\.venv\Scripts\python.exe camera\pick_hsv_color.py" + "\n" +
        r"# Update CAR_CONFIGS in track/hybrid_config.py if hue/saturation drifted"
    )

    out_path = Path(r"c:\Users\risha\OneDrive\Desktop\sk\SmashKarts_Complete_Hybrid_Manual_Updated.docx")
    doc.save(str(out_path))
    print(f"Document successfully created at: {out_path}")

if __name__ == '__main__':
    create_document()
