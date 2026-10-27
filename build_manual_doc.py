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
    # ---------------- DOCUMENT CONTENT ----------------
    add_title("SMASHKARTS — RIGHT-HALF CAMERA TRACKING & TUNNEL SYSTEM MANUAL")
    add_subtitle("18 × 10 ft Live Overhead Camera Zone | Left-Half Tunnel Model | Direct Website API Telemetry Streaming")

    # SECTION 0: Architecture & Replacement Checklist
    add_heading_1("0. System Architecture, Coordinate System & Customization Checklist")
    doc.add_paragraph(
        "Backup Architecture Overview:\n"
        "The full racing track footprint is 18 × 10 ft (1800 × 1000 px, 100 px/ft), divided into two distinct functional zones at the center seam (X = 900 px):\n"
        "• Right Half (Live Camera Zone, X in [900, 1800] px / [2.74, 5.49] m): Observed directly by a stationary 1080p overhead camera mounted 3.65 m above the track. OpenCV tracks car color centroids, applies roof parallax correction, maps pixels to real-world coordinates, computes velocity, speed, heading (theta), angular velocity (omega), centerline progress (%), and completed laps.\n"
        "• Left Half (Tunnel Zone, X in [0, 900] px / [0.0, 2.74] m): Enclosed tunnel. The camera cannot see cars inside the tunnel. The tracking node runs a tunnel state machine detecting when cars are VISIBLE on the right half, ENTERING_TUNNEL (approaching seam heading left), IN_TUNNEL (inside the left half), and EXITING_TUNNEL (re-emerging onto the right half).\n"
        "• Direct Website Telemetry Streamer: An asynchronous background thread in OpenCV streams real-time JSON packets via HTTP POST at 30 Hz directly to the website API endpoint (/api/telemetry). On-car ESP32 dead-reckoning is not required."
    )
    doc.add_paragraph(
        "Coordinate System & Origin Specification:\n"
        "• Global Origin (0, 0): The top-left corner of the full track canvas / floor boundary (the outer corner of the Left Half / Tunnel).\n"
        "• Axis Directions: +X points RIGHT (from Tunnel toward Camera Zone); +Y points DOWN (from top track edge to bottom track edge).\n"
        "• Center Seam Boundary (X = 900 px / 2.74 m): Divides the Tunnel from the Live Camera Zone.\n"
        "• Dual Coordinates Sent: Every telemetry packet sends both physical metric coordinates (x_m, y_m in metres) and track canvas pixels (x_px, y_px in [0, 1800] x [0, 1000]), plus normalized coordinates (x_norm, y_norm in [0, 1])."
    )

    add_callout(
        "CRITICAL: HARDWARE & NETWORK VALUES YOU MUST CONFIGURE",
        "The following parameters are template placeholders in the code below and can be configured for your physical setup:\n\n"
        "1. WEBSITE API ENDPOINT:\n"
        "   • Set via CLI `--endpoint http://<IP>:3000/api/telemetry`, `API_ENDPOINT` environment variable, or in track/hybrid_config.py (default: http://localhost:3000/api/telemetry).\n\n"
        "2. CAMERA INDEX & RESOLUTION:\n"
        "   • In track/hybrid_config.py: Match `CAMERA_INDEX` (e.g. 0, 1, or 2) found with camera/camera_detect.py.\n\n"
        "3. FOUR RIGHT-HALF ARUCO MARKERS (TAGS 0, 1, 2, 3):\n"
        "   • In track/recalibrate_right.py: Align the camera to the 4 Right-Half corner markers (Tag 0: top seam, Tag 1: top right, Tag 2: bottom right, Tag 3: bottom seam) and press S to save H_right_live.npy.\n\n"
        "4. CAMERA & CAR ROOF HEIGHTS (FOR PARALLAX CORRECTION):\n"
        "   • In track/hybrid_tracking.py: Measure exact lens height above the floor (`CAMERA_HEIGHT_M = 3.65`) and physical car roof height above the floor (`ROOF_HEIGHT_M = 0.10`).\n\n"
        "5. CAR HSV COLOR CALIBRATION:\n"
        "   • In track/hybrid_config.py: Run camera/pick_hsv_color.py under live ambient race lighting to update `CAR_CONFIGS` for Red, Blue, and Green."
    )

    # Summary Customization Table
    doc.add_paragraph("Summary Table of Parameters to Replace / Configure:", style='List Bullet')
    table = doc.add_table(rows=6, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Parameter / Setting", "File Location", "Placeholder / Default", "What You Configure"]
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
        ("Website API Endpoint", "track/hybrid_config.py / CLI", "http://localhost:3000/api/telemetry", "Target HTTP POST URL of website telemetry endpoint"),
        ("Camera Index", "track/hybrid_config.py / CLI", "CAMERA_INDEX = 0", "Webcam index from camera/camera_detect.py"),
        ("Center Seam Boundary", "track/hybrid_config.py", "SEAM_X_PX = 900", "Pixel boundary dividing Tunnel (X<900) and Camera (X>=900)"),
        ("Right-Half Homography", "track/recalibrate_right.py", "H_right_live.npy", "4 Right-Half tags [0, 1, 2, 3] auto-saved on pressing S"),
        ("Camera & Car Heights", "track/hybrid_tracking.py", "CAM_H=3.65m, ROOF_H=0.10m", "Tape-measured lens-to-floor and roof-to-floor heights")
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
    add_heading_1("3. Configure Four Right-Half Markers and Full-Track Coordinates (Tags 0, 1, 2, 3)")
    add_file_title("track/hybrid_config.py")
    doc.add_paragraph(
        "Defines global raster geometry (W=1800, H=1000 px, 100 px/ft), physical Right-Half tag coordinates (Origin at full-track Top-Left / outer corner of Tunnel), HSV color profiles, Tunnel portal boundary coordinates, and the homography generator make_H().\n\n"
        "NOTE: Only 4 markers are needed on the track floor (Tags 0, 1, 2, 3 on the Right Half). The Left Half is an enclosed tunnel on the website SVG and requires NO camera and NO physical markers."
    )
    hybrid_config_code = (Path(__file__).resolve().parent / "track" / "hybrid_config.py").read_text(encoding="utf-8")
    add_code_block("save as track/hybrid_config.py", hybrid_config_code)

    # SECTION 4
    add_heading_1("4. Align Camera to Right Half and Calibrate (Tags 0, 1, 2, 3)")
    add_file_title("track/recalibrate_right.py")
    doc.add_paragraph(
        "NO TWO-HALF CAPTURE NEEDED:\n"
        "Because the Left Half is modeled as an enclosed tunnel on the website SVG and is NOT filmed by any camera, you DO NOT need to move the camera or capture the Left Half. The camera is mounted in a single permanent overhead position observing ONLY the Right Half.\n\n"
        "Align the camera to view the four corner tags of the Right Half:\n"
        "• Tag 0: Center Seam Top (X = 900 px / 2.74 m, Y = 0 m)\n"
        "• Tag 1: Top-Right Corner (X = 1800 px / 5.49 m, Y = 0 m)\n"
        "• Tag 2: Bottom-Right Corner (X = 1800 px / 5.49 m, Y = 3.05 m)\n"
        "• Tag 3: Center Seam Bottom (X = 900 px / 2.74 m, Y = 3.05 m)\n\n"
        "When all four markers are detected in green, press 'S' to save H_right_live.npy. Press 'Q' to exit."
    )
    add_command(r".\.venv\Scripts\python.exe track\recalibrate_right.py")
    recalibrate_code = (Path(__file__).resolve().parent / "track" / "recalibrate_right.py").read_text(encoding="utf-8")
    add_code_block("save as track/recalibrate_right.py", recalibrate_code)

    # Pre-built Assets Notice
    doc.add_paragraph(
        "Pre-Built Assets Notice:\n"
        "The track reference image (track_reference.png), drivable road mask (track_mask.png), and dense centerline path (dense_centerline.npy, cumulative_distance.npy, lap_length.npy) are already pre-generated and included in the repository. You do NOT need to paint masks or re-stitch track halves."
    )

    # SECTION 5
    add_heading_1("5. Calibrate HSV Colours in Sun and Shadow")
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

    # SECTION 6
    add_heading_1("6. Tier 1: OpenCV Vision Node & Website API Telemetry Streamer")
    add_file_title("track/hybrid_tracking.py")
    doc.add_paragraph(
        "Runs on PC. Tracks car colors in the Right half (Live Zone), applies roof parallax correction, converts camera pixels into real physical coordinates in metres (x_m, y_m), canvas pixels (x_px, y_px), and normalized SVG coordinates (x_norm, y_norm). Computes speed, heading (theta), angular velocity (omega), track progress (%), and completed laps. Runs an integrated tunnel state machine (VISIBLE, ENTERING_TUNNEL, IN_TUNNEL, EXITING_TUNNEL) and streams non-blocking HTTP POST telemetry directly to the website API endpoint at 30 Hz."
    )
    add_command(r".\.venv\Scripts\python.exe track\hybrid_tracking.py --endpoint http://localhost:3000/api/telemetry")
    hybrid_tracking_code = (Path(__file__).resolve().parent / "track" / "hybrid_tracking.py").read_text(encoding="utf-8")
    add_code_block("save as track/hybrid_tracking.py", hybrid_tracking_code)

    # SECTION 7
    add_heading_1("7. Tier 2: ESP32 Kalman Filter (Optional / Legacy Backup)")
    doc.add_paragraph(
        "NOTE: In the updated backup architecture, on-board ESP32 sensor fusion is OPTIONAL because the Left Half is modeled as an enclosed tunnel on the website SVG and the OpenCV camera node streams coordinates, velocities, and tunnel states directly to the API endpoint.\n\n"
        "If you still wish to run on-car ESP32 dead-reckoning, this firmware fuses 100 Hz IMU (BNO086) + Wheel Encoder (AMT103) with 30 Hz camera packets when the `--udp` flag is passed to hybrid_tracking.py. It automatically dead-reckons through the tunnel and streams fused coordinates to the website."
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

    # SECTION 8
    add_heading_1("8. Tier 3: Website Telemetry API, Coordinate Systems & Standalone Test Server")
    doc.add_paragraph(
        "Website Architecture & Telemetry Contract:\n"
        "• API Route (/api/telemetry): Receives real-time JSON telemetry directly from OpenCV hybrid_tracking.py at 30 Hz.\n"
        "• Global Origin (0, 0): Located at the Top-Left corner of the full track canvas / floor boundary (outer corner of the Tunnel). +X points RIGHT, +Y points DOWN.\n"
        "• Dual Coordinates Sent in Every Packet:\n"
        "     1. Metric Coordinates: (x_m, y_m) in physical metres from the origin (0, 0).\n"
        "     2. Canvas Pixels: (x_px, y_px) on the 1800 × 1000 px raster grid (100 px/ft = 328.084 px/m).\n"
        "     3. Normalized Coordinates: (x_norm, y_norm) in [0.0, 1.0] for responsive SVG scaling.\n"
        "• Tunnel State Indicators:\n"
        "     - status: 'VISIBLE', 'ENTERING_TUNNEL', 'IN_TUNNEL', 'EXITING_TUNNEL'\n"
        "     - in_tunnel: true / false (convenient boolean flag to show/hide car in tunnel)\n"
        "     - tunnel_event: 'none', 'enter', 'inside', 'exit'\n"
        "     - tunnel_id: 1 (short loop) or 2 (main tunnel loop)"
    )

    add_file_title("JSON Telemetry Payload Structure (sent to POST /api/telemetry)")
    doc.add_paragraph(
        "{\n"
        '  "car": "Car 1 Red",\n'
        '  "x_m": 3.4502,\n'
        '  "y_m": 2.1199,\n'
        '  "x_px": 1132.0,\n'
        '  "y_px": 695.5,\n'
        '  "x_norm": 0.6289,\n'
        '  "y_norm": 0.6955,\n'
        '  "theta": 1.253,\n'
        '  "theta_deg": 71.8,\n'
        '  "vx": 0.521,\n'
        '  "vy": 0.184,\n'
        '  "speed": 0.553,\n'
        '  "omega": 0.042,\n'
        '  "status": "VISIBLE",\n'
        '  "in_tunnel": false,\n'
        '  "tunnel_event": "none",\n'
        '  "tunnel_id": null,\n'
        '  "progress": 14.8,\n'
        '  "lap": 1,\n'
        '  "timestamp": 1714200000.123\n'
        "}"
    )

    add_file_title("track/test_api_server.py (Standalone Zero-Dependency Mock Receiver)")
    doc.add_paragraph(
        "A lightweight Python HTTP server (using standard library http.server) matching the website API route. Developers can use this to immediately verify telemetry packets and tunnel state transitions without waiting for the full frontend build."
    )
    add_command(r".\.venv\Scripts\python.exe track\test_api_server.py --port 3000")
    test_server_code = (Path(__file__).resolve().parent / "track" / "test_api_server.py").read_text(encoding="utf-8")
    add_code_block("save as track/test_api_server.py", test_server_code)

    add_file_title("nextjs-app/app/api/telemetry/route.ts (Next.js App Router)")
    add_code_block("save as app/api/telemetry/route.ts", """import { NextResponse } from 'next/server';

let carStateStore: Record<string, any> = {};

export async function POST(request: Request) {
  try {
    const data = await request.json();
    const { car, x_m, y_m, x_px, y_px, theta, status, in_tunnel, progress, lap, timestamp } = data;

    carStateStore[car] = {
      car,
      x_m: Number(x_m),
      y_m: Number(y_m),
      x_px: Number(x_px),
      y_px: Number(y_px),
      theta: Number(theta || 0),
      status: status || 'VISIBLE',
      in_tunnel: Boolean(in_tunnel),
      progress: Number(progress || 0),
      lap: Number(lap || 0),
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
  status: string;
  in_tunnel: boolean;
  progress: number;
  lap: number;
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
    bg.src = '/track_reference.png';

    const timer = setInterval(async () => {
      try {
        const res = await fetch('/api/telemetry', { cache: 'no-store' });
        const data = await res.json();
        setCars(data);

        // Render Background Map
        ctx.clearRect(0, 0, 1800, 1000);
        ctx.drawImage(bg, 0, 0, 1800, 1000);

        // Darken Left Half (Tunnel Zone)
        ctx.fillStyle = 'rgba(20, 20, 30, 0.75)';
        ctx.fillRect(0, 0, 900, 1000);

        // Seam divider line
        ctx.strokeStyle = '#00E5FF';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(900, 0);
        ctx.lineTo(900, 1000);
        ctx.stroke();

        // Render Cars
        Object.values(data).forEach((c: any) => {
          if (c.in_tunnel) {
            // Draw dimmed indicator inside tunnel
            ctx.fillStyle = '#8888AA';
            ctx.font = 'bold 12px sans-serif';
            ctx.fillText(`${c.car} (IN TUNNEL)`, 720, c.y_px || 500);
            return;
          }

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

          // Car Name & Status Label
          ctx.font = 'bold 13px sans-serif';
          ctx.fillStyle = '#FFFFFF';
          ctx.fillText(`${c.car} [${c.status}]`, c.x_px + 18, c.y_px + 5);
        });
      } catch (err) {}
    }, 33); // 30 FPS update

    return () => clearInterval(timer);
  }, []);

  return (
    <div className="flex flex-col items-center p-4 bg-slate-900 rounded-xl shadow-2xl">
      <h2 className="text-xl font-bold text-white mb-2">Live Race Radar & Tunnel Monitor (18 × 10 ft)</h2>
      <canvas ref={canvasRef} width={1800} height={1000} className="w-full max-w-5xl rounded-lg border border-slate-700 shadow-inner" />
    </div>
  );
}
""")

    # SECTION 9
    add_heading_1("9. Complete First-Time Command Sequence")
    seq_commands = (
        r".\.venv\Scripts\python.exe camera\camera_detect.py" + "\n" +
        r".\.venv\Scripts\python.exe camera\camera_test.py" + "\n" +
        r"# Mount camera permanently above Right Half (facing Tags 0, 1, 2, 3)" + "\n" +
        r".\.venv\Scripts\python.exe track\recalibrate_right.py" + "\n" +
        r"# Sample car roof HSV colors under live ambient race lighting" + "\n" +
        r".\.venv\Scripts\python.exe camera\pick_hsv_color.py" + "\n" +
        r"# Optional: Launch test telemetry API receiver (port 3000):" + "\n" +
        r".\.venv\Scripts\python.exe track\test_api_server.py --port 3000" + "\n" +
        r"# Run Right-Half Camera Tracker & Website Telemetry Streamer:" + "\n" +
        r".\.venv\Scripts\python.exe track\hybrid_tracking.py --endpoint http://localhost:3000/api/telemetry"
    )
    add_command(seq_commands)

    # SECTION 10
    add_heading_1("10. Subsequent Test Days (Day-to-Day Workflow)")
    doc.add_paragraph("A. Same physical track, camera remounted:")
    add_command(
        r".\.venv\Scripts\python.exe track\recalibrate_right.py" + "\n" +
        r".\.venv\Scripts\python.exe camera\pick_hsv_color.py" + "\n" +
        r".\.venv\Scripts\python.exe track\hybrid_tracking.py --endpoint http://localhost:3000/api/telemetry"
    )
    doc.add_paragraph("B. Same setup, lighting changed (sun vs shadow):")
    add_command(
        r".\.venv\Scripts\python.exe camera\pick_hsv_color.py" + "\n" +
        r"# Update CAR_CONFIGS in track/hybrid_config.py if hue/saturation drifted"
    )

    local_out = Path(__file__).resolve().parent / "SmashKarts_Complete_Hybrid_Manual_Updated.docx"
    try:
        doc.save(str(local_out))
        print(f"Document successfully created at: {local_out}")
    except PermissionError:
        fallback_out = Path(__file__).resolve().parent / "SmashKarts_Complete_Hybrid_Manual_Updated_Latest.docx"
        doc.save(str(fallback_out))
        print(f"NOTICE: {local_out.name} is currently open in Word. Saved updated manual to: {fallback_out.name}")

    # Also attempt secondary save to Rishabh's path if available
    risha_out = Path(r"c:\Users\risha\OneDrive\Desktop\sk\SmashKarts_Complete_Hybrid_Manual_Updated.docx")
    try:
        risha_out.parent.mkdir(parents=True, exist_ok=True)
        doc.save(str(risha_out))
        print(f"Also saved secondary copy at: {risha_out}")
    except Exception:
        pass

if __name__ == '__main__':
    create_document()
