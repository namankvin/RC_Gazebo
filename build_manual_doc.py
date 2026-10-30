"""
build_manual_doc.py - Generates the Complete Event-Day & Testing Manual (.docx)
==============================================================================
Creates a professional, fully styled Microsoft Word (.docx) manual covering:
  1. Full-Track 4-ArUco Vision Architecture & Ground Rules
  2. Physical Hardware Setup & Marker Positioning
  3. Step-by-Step Event-Day Calibration Sequence (Zero Assumption)
  4. Quick Re-Testing & Emergency Recovery Sequences
  5. Complete Python Code Listings for all OpenCV Tools
  6. Command Cheatsheet & Operational Troubleshooting
"""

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
    _DIR = Path(__file__).resolve().parent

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

    def add_heading_2(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        run = p.add_run(text)
        run.font.name = 'Calibri'
        run.font.size = Pt(11)
        run.bold = True
        run.font.color.rgb = DARK_BLUE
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

    def load_code(rel_path, fallback=""):
        p = _DIR / rel_path
        if p.exists():
            return p.read_text(encoding="utf-8")
        return fallback

    # =========================================================================
    # DOCUMENT CONTENT
    # =========================================================================
    add_title("SMASHKARTS — COMPLETE FULL-TRACK 4-ARUCO VISION & EVENT-DAY MANUAL")
    add_subtitle("19 × 11 ft Full Circuit Detection | 4-Corner Homography | 60 FPS OpenCV Tracker & Desk ESP-NOW Broadcaster")

    # -------------------------------------------------------------------------
    # SECTION 0: Architecture & Ground Rules
    # -------------------------------------------------------------------------
    add_heading_1("0. System Philosophy & Single-Track Architecture")
    doc.add_paragraph(
        "Single-Track Vision Architecture Overview:\n"
        "The SmashKart racing track footprint is 19 × 11 ft (1900 × 1100 px, 100 px/ft = 328.084 px/m). "
        "The track is observed by a single stationary overhead 1080p camera mounted 11 to 14 ft above the floor, "
        "capturing the entire circuit in real-time.\n\n"
        "Core Technical Principles:\n"
        "• 4 Outer Corner ArUco Markers (DICT_4X4_50): Tags 0, 1, 2, and 3 are fixed flat to the four outer corners of the physical circuit. "
        "The perspective homography transforms the camera perspective directly to a standardized 1900 × 1100 px canvas.\n"
        "• Zero Hardcoded Track Shapes: The tracking system and web frontend are 100% parametric. The track can be an oval, chicane, hairpin, 90° turn, or complex GP loop.\n"
        "• Pure Physical Sensor Philosophy: OpenCV never guesses, extrapolates, or dead-reckons. When a car is detected by its HSV color roof, OpenCV sends exact ground-truth coordinates. When obscured or absent, OpenCV sends nothing.\n"
        "• Drivable Road Mask (track_mask.png): A binary corridor mask guarantees that spectator shoes, colorful clothes, arena tape, and floor glare are 100% filtered out.\n"
        "• Automatic Web Frontend Calibration Sync: The web dashboard polls track_geometry.json every 2 seconds. Any recalibration or track layout redesign updates the road corridor, red centerline, waypoint dots, and Start/Finish line orientation automatically without browser refreshes.\n"
        "• Dual High-Speed Outputs: Broadcasts 60 FPS JSON telemetry to the HTML5 web dashboard over WebSocket (ws://127.0.0.1:8080) and transmits a 9-byte binary packet at 30 Hz via USB Serial to the Desk ESP32 transmitter for wireless ESP-NOW controller feedback."
    )

    doc.add_paragraph(
        "Coordinate System & Canvas Dimensions:\n"
        "• Origin (0, 0): Outer Top-Left corner of the full track canvas.\n"
        "• Width & Height: W = 1900 px (19 ft / 5.7912 m), H = 1100 px (11 ft / 3.3528 m).\n"
        "• Axis Directions: +X points RIGHT; +Y points DOWN.\n"
        "• Marker Locations (TAG_XY):\n"
        "    - Tag 0: Outer Top-Left Corner (0.0 m, 0.0 m) -> Canvas (0, 0)\n"
        "    - Tag 1: Outer Top-Right Corner (5.791 m, 0.0 m) -> Canvas (1900, 0)\n"
        "    - Tag 2: Outer Bottom-Right Corner (5.791 m, 3.353 m) -> Canvas (1900, 1100)\n"
        "    - Tag 3: Outer Bottom-Left Corner (0.0 m, 3.353 m) -> Canvas (0, 1100)"
    )

    # -------------------------------------------------------------------------
    # SECTION 1: Environment Setup & Python Configuration
    # -------------------------------------------------------------------------
    add_heading_1("1. Environment Setup & Python Configuration (Fixing ModuleNotFoundError)")
    doc.add_paragraph(
        "Why 'ModuleNotFoundError: No module named cv2' Occurs on Windows:\n"
        "Windows defaults the global 'python' command to an empty Windows Store app stub or a system Python that does not have "
        "OpenCV installed. The SmashKart codebase includes a complete Python 3.12 virtual environment (.venv) containing OpenCV 5.0.0, "
        "NumPy, WebSockets, PySerial, and python-docx."
    )

    add_heading_2("Environment Activation Options (Run in Project Root):")
    doc.add_paragraph("Option A: PowerShell Virtual Environment (Recommended):")
    add_command(r".\.venv\Scripts\Activate.ps1")

    doc.add_paragraph("Option B: PowerShell Quick Execution Alias:")
    add_command(r"Set-Alias python .\.venv\Scripts\python.exe")

    doc.add_paragraph("Option C: Command Prompt (cmd.exe):")
    add_command(r".\.venv\Scripts\activate.bat")

    doc.add_paragraph("Option D: Root Batch Helper (py.bat):")
    add_command(r".\py.bat camera\camera_test.py")

    add_heading_2("Verify Loaded Packages One-Liner:")
    add_command(r'python -c "import cv2, numpy, websockets, serial, docx; print(\"SUCCESS: All packages loaded! OpenCV:\", cv2.__version__)"')

    add_heading_2("USB Camera Detection & Index Scanning:")
    doc.add_paragraph(
        "Laptops assign Index 0 to the front integrated webcam. External USB overhead cameras are assigned Index 1 or 2.\n"
        "Run the scanner to discover all connected video capture devices:"
    )
    add_command("python camera/camera_detect.py")
    doc.add_paragraph("Test the external overhead camera feed directly:")
    add_command("python camera/camera_test.py 1")

    add_callout(
        "EVENT-DAY SETUP CONFIGURATION CHECKLIST",
        "Configure these key parameters when setting up at a new physical venue:\n\n"
        "1. ENVIRONMENT ACTIVATION:\n"
        "   • Run `Set-Alias python .\\.venv\\Scripts\\python.exe` or `.\\.venv\\Scripts\\Activate.ps1`.\n\n"
        "2. CAMERA MOUNT HEIGHT & FOCUS:\n"
        "   • Mount overhead 11 to 14 ft high so all 4 outer corner markers are clearly visible inside the 1080p frame.\n\n"
        "3. CAMERA INDEX:\n"
        "   • Verify index with `python camera/camera_detect.py`. Use Index 1 for external USB webcam.\n\n"
        "4. FOUR ARUCO MARKERS (TAGS 0, 1, 2, 3):\n"
        "   • Place flat on the 4 outer track corners (TL: 0, TR: 1, BR: 2, BL: 3). Run `python track/recalibrate_track.py --camera 1`.\n\n"
        "5. CAR HSV ROOF TUNING:\n"
        "   • Under venue lighting (gym lights, outdoor sun, LEDs), run `python camera/pick_hsv_color.py` to tune Red, Blue, and Orange.\n\n"
        "6. START / FINISH LINE:\n"
        "   • Mark with white tape on a straight section. Centerline waypoint #0 MUST start here!"
    )

    # Summary Parameter Table
    table = doc.add_table(rows=6, cols=4)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    headers = ["Parameter / Asset", "File Location", "Default Value", "Purpose"]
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
        ("Homography Matrix", "track/perspective_matrix.npy", "1900x1100 Canvas", "Perspective correction from 4 corner markers (Tag 0, 1, 2, 3)"),
        ("Track Reference", "track/track_reference.png", "1900x1100 BGR Image", "Live background reference captured during calibration"),
        ("Drivable Road Mask", "track/track_mask.png", "Binary (0 or 255)", "Boundary corridor rejecting spectator shoes & non-track objects"),
        ("Dense Centerline", "track/dense_centerline.npy", "6000+ points @ 1px", "Snaps raw car coordinates, computes heading and progress (%)"),
        ("HSV Color Profiles", "track/hybrid_config.py", "CAR_CONFIGS dict", "Hue, Saturation, Value bounds for Red, Blue, Orange roofs")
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

    # -------------------------------------------------------------------------
    # SECTION 2: Event-Day Step-by-Step Execution Sequence
    # -------------------------------------------------------------------------
    add_heading_1("2. Step-by-Step Event-Day Execution Sequence (Brand New Venue)")
    doc.add_paragraph(
        "Follow this exact numerical sequence on event day when setting up at a new physical venue with zero pre-existing data. "
        "Total execution time is approximately 6 to 8 minutes."
    )

    add_heading_2("STEP 0: Physical Hardware & Marker Placement")
    doc.add_paragraph(
        "1. Mount USB Camera Overhead:\n"
        "   • Secure the camera 11 to 14 feet directly above the center of the track.\n"
        "   • Point the lens straight down so all 4 outer track corners are in frame.\n\n"
        "2. Position 4 ArUco Markers (DICT_4X4_50):\n"
        "   • Fix the 4 physical markers flat to the track floor at the 4 outer corners:\n"
        "     - Tag 0: Outer Top-Left Corner (X = 0 ft, Y = 0 ft) — Origin\n"
        "     - Tag 1: Outer Top-Right Corner (X = 19 ft, Y = 0 ft)\n"
        "     - Tag 2: Outer Bottom-Right Corner (X = 19 ft, Y = 11 ft)\n"
        "     - Tag 3: Outer Bottom-Left Corner (X = 0 ft, Y = 11 ft)\n\n"
        "3. Place Start / Finish Line:\n"
        "   • Mark the physical Start / Finish line with white/checkered tape on a straight section."
    )

    add_heading_2("STEP 1: Verify Camera Connection & Index")
    doc.add_paragraph("Confirm that your computer detects the camera and note which index is assigned:")
    add_command("python camera/camera_test.py 1")
    doc.add_paragraph(
        "• If the 1080p feed displays your track clearly, you are using Camera Index 1 (external webcam).\n"
        "• If an integrated laptop webcam opens instead, use Index 0 or test both using camera_detect.py."
    )

    add_heading_2("STEP 2: 4-ArUco Homography Calibration & Track Reference Capture")
    doc.add_paragraph(
        "Align camera perspective and generate the live physical track reference image:"
    )
    add_command("python track/recalibrate_track.py --camera 1")
    doc.add_paragraph(
        "1. Two windows will open:\n"
        "   • 'Live Camera Feed (Align 4 Tags)': Shows the raw camera feed with detected ArUco corners.\n"
        "   • 'Track Warp Preview (900x500)': Displays the perspective-corrected, undistorted track canvas.\n"
        "2. When all 4 tags [0, 1, 2, 3] are detected, the status banner turns GREEN:\n"
        "   >>> ALL 4 TAGS DETECTED: [0, 1, 2, 3] -> READY TO SAVE [PRESS S] <<<\n"
        "3. Press 'S' on your keyboard to save. The script generates:\n"
        "   - perspective_matrix.npy (homography transform matrix)\n"
        "   - track_reference.png (saved in track/ and auto-synced directly to web/track_reference.png)\n"
        "4. Press 'Q' to exit."
    )

    add_heading_2("STEP 3: Paint Drivable Road Mask (track_mask.png)")
    doc.add_paragraph(
        "Eliminates false detections from spectator shoes, reflections, cables, and background objects:"
    )
    add_command("python track/create_mask.py")
    doc.add_paragraph(
        "1. An auto-scaled window opens displaying your live track_reference.png.\n"
        "2. Paint the drivable corridor:\n"
        "   • Hold Left Click & Drag: Paints the road surface in bright green (White 255).\n"
        "   • Hold Right Click & Drag: Erases any accidental paint outside track borders (Black 0).\n"
        "   • '+' / '-' Keys: Increase or decrease brush radius.\n"
        "   • 'R' Key: Reset canvas if you want to start fresh (essential if track layout changed!).\n"
        "3. Paint smoothly around the full circuit loop.\n"
        "4. Press 'S' to save track/track_mask.png, then press 'Q' to quit.\n"
        "(Automatic Fallback: If you skip this, calculate_progress.py auto-generates a clean 75px corridor mask along your drawn centerline!)."
    )

    add_heading_2("STEP 4: Trace Centerline & Generate Lap Geometry")
    doc.add_paragraph(
        "Trace waypoints along the center of the road to define progress (0.0% to 100.0%) and lap counting:"
    )
    add_command("python track/draw_centerline.py")
    doc.add_paragraph(
        "1. An interactive window opens showing track_reference.png.\n"
        "2. CRITICAL RULE: Click your very FIRST waypoint directly on the physical START / FINISH line!\n"
        "   (Point #0 is assigned 0.0% progress; crossing back increments the lap counter).\n"
        "3. Click sequential waypoints ~30 to 50 px apart along the center of the road following the driving direction.\n"
        "4. Controls: Left-Click = Add point, 'M' = Toggle green mask overlay, 'U' = Undo last point, 'R' = Reset.\n"
        "5. Complete the loop back to the start line and press 'S' to save.\n"
        "6. The tool automatically invokes calculate_progress.py, which:\n"
        "   • Automatically verifies mask alignment: If track layout changed, generates a fresh 75px road mask!\n"
        "   • Densifies waypoints into 1px spacing (dense_centerline.npy).\n"
        "   • Computes exact total lap distance in meters and pixels (lap_length.npy).\n"
        "   • Extracts vectorized SVG road corridor and centerline paths.\n"
        "   • Writes directly to BOTH track/track_geometry.json AND web/track_geometry.json for the live dashboard!"
    )

    add_heading_2("STEP 5: Fast HSV Roof Color Calibration")
    doc.add_paragraph(
        "Venue lighting shifts color hues. Calibrate your 3 car roofs in 1 minute:"
    )
    add_command("python camera/pick_hsv_color.py")
    doc.add_paragraph(
        "1. Place Car 1 (Red) on the track under the overhead camera.\n"
        "2. Click directly on the center of the red car roof in the window.\n"
        "3. Copy the suggested lower/upper HSV bounds from the terminal into CAR_CONFIGS in track/hybrid_config.py.\n"
        "4. Repeat for Car 2 (Blue) and Car 3 (Orange), then press 'Q' to exit."
    )

    add_heading_2("STEP 6: Pre-Race Sanity Check")
    doc.add_paragraph(
        "Verify complete geometry, mask filtering, and lap progress before turning on car motors:"
    )
    add_command("python track/test_progress.py")
    doc.add_paragraph(
        "1. Click anywhere on the track window:\n"
        "   • Clicking inside the road corridor prints: ON TRACK, Progress: XX.XX%\n"
        "   • Clicking outside the road corridor prints: OFF TRACK (proving mask boundary filtering works!)\n"
        "2. Verify clicking near the Start/Finish line shows Progress ~0.0%, and halfway shows ~50.0%.\n"
        "3. Press 'Q' to exit."
    )

    add_heading_2("STEP 7: Launch Web Server & WebSocket Bridge")
    doc.add_paragraph("Open Terminal 1:")
    add_command("python run_web.py")
    doc.add_paragraph(
        "• Serves the HTML5/SVG racing dashboard at: http://localhost:3000 (or :8000)\n"
        "• Starts the zero-lag WebSocket broadcaster at: ws://127.0.0.1:8080"
    )

    add_heading_2("STEP 8: Launch Live Full-Track OpenCV Tracking & ESP Broadcast")
    doc.add_paragraph("Open Terminal 2:")
    add_command("python track/hybrid_tracking.py")
    doc.add_paragraph(
        "1. Two diagnostic windows open:\n"
        "   • 'Live Camera Feed (Diagnostics 960x540)': Shows detected cars with bounding boxes and color labels.\n"
        "   • 'SmashKart Track Radar (900x500)': Displays full track radar with cars snapped to centerline.\n"
        "2. Leaderboard & Power-Ups:\n"
        "   • Auto-ranks 1st, 2nd, and 3rd place based on (lap * 100 + progress).\n"
        "   • Sends 9-byte packet to Desk ESP32 via USB Serial at 30 Hz for instant ESP-NOW controller feedback.\n"
        "   • Press 'P' on the OpenCV window at any time to re-roll random power-ups.\n"
        "3. Press 'Q' to stop tracking."
    )

    # -------------------------------------------------------------------------
    # SECTION 3: Dynamic Track Design Adaptation & Real-Time Web Sync
    # -------------------------------------------------------------------------
    add_heading_1("3. Dynamic Track Design Adaptation & Real-Time Web Frontend Sync")
    doc.add_paragraph(
        "Will the system handle track design changes?\n"
        "YES, 100%. The entire pipeline is completely parametric and layout-agnostic — there are ZERO hardcoded track shapes.\n\n"
        "How the System Dynamically Adapts to Any New Circuit Layout:\n"
        "• Bounding Box Homography: The 4 corner ArUco markers establish the 19 × 11 ft coordinate frame. Whatever track design is laid inside that box (oval, hairpins, chicanes, 90° bends) is accurately flattened.\n"
        "• Automatic Mask Realignment: If you redesign the track and draw a new centerline, calculate_progress.py tests whether your new path is covered by the existing mask. If coverage is <70%, it automatically generates a fresh 75px road corridor mask!\n"
        "• Perpendicular Start / Finish Line Auto-Rotation: Waypoint #0 is the finish line. The web dashboard computes the heading tangent between Waypoint 0 and Waypoint 1 (theta = atan2(dy, dx)) and automatically tilts the checkered banner perpendicular (theta + 90 deg).\n"
        "• Real-Time 2-Second Web Polling: The dashboard (web/app.js) polls track_geometry.json every 2 seconds with cache-busting. The road corridor, red dashed centerline, and all red waypoint dots update on screen without refreshing the browser!\n"
        "• CAM OVERLAY Button: The web toolbar includes a 'CAM OVERLAY' button that projects the actual warped camera reference photo beneath the vector road, allowing instant 1:1 visual verification."
    )

    # -------------------------------------------------------------------------
    # SECTION 4: Re-Testing & Quick Iteration Sequences
    # -------------------------------------------------------------------------
    add_heading_1("4. Subsequent Test Days & Quick Re-Testing Sequences")
    doc.add_paragraph(
        "Once the track has been calibrated the first time, you DO NOT need to repeat every step for subsequent tests or practice runs."
    )

    add_heading_2("Scenario A: Track Design / Layout Changed (New Curves or Finish Line)")
    doc.add_paragraph(
        "If you rearrange the physical tiles, curves, or Start/Finish line:\n"
        "1. Capture updated track reference: python track/recalibrate_track.py --camera 1 (press 'S')\n"
        "2. Trace new centerline: python track/draw_centerline.py (press 'M' to toggle mask, click new loop, press 'S')\n"
        "• calculate_progress.py auto-generates a matching 75px road mask and updates web/track_geometry.json!\n"
        "• The web dashboard redraws the new layout in under 2 seconds automatically!"
    )

    add_heading_2("Scenario B: Regular Practice / Re-Testing (Same Track Layout)")
    doc.add_paragraph(
        "If the track tape has not moved and you simply reconnected your laptop and camera:\n"
        "1. Run Homography check (10 seconds):\n"
        "   python track/recalibrate_track.py --camera 1  (press 'S' to confirm alignment, then 'Q')\n"
        "2. Terminal 1: python run_web.py\n"
        "3. Terminal 2: python track/hybrid_tracking.py\n"
        "• You do NOT need to repaint mask or re-trace centerline!"
    )

    add_heading_2("Scenario C: Lighting Change (Sunlight, Cloud Cover, Gym Lights)")
    doc.add_paragraph(
        "If car detection drops out due to changing lighting:\n"
        "1. python camera/pick_hsv_color.py\n"
        "2. Click each car roof to sample the new Hue/Saturation/Value.\n"
        "3. Update CAR_CONFIGS in track/hybrid_config.py and re-launch hybrid_tracking.py.\n"
        "• Takes less than 30 seconds."
    )

    add_heading_2("Scenario D: Camera Bumped or Tripod Shifted (Emergency 10-Second Fix)")
    doc.add_paragraph(
        "If someone accidentally bumps the camera pole during an event:\n"
        "1. python track/recalibrate_track.py --camera 1\n"
        "2. Ensure all 4 tags are in frame until banner turns GREEN.\n"
        "3. Press 'S' to re-lock the homography and save new perspective_matrix.npy.\n"
        "4. Press 'Q' and resume tracking. Everything instantly realigns without redoing mask or centerline!"
    )

    add_heading_2("Scenario E: Offline Diagnostics (Testing Without Cars)")
    doc.add_paragraph(
        "1. Test progress calculation & boundary rejection:\n"
        "   python track/test_progress.py\n"
        "2. Test Desk ESP32 USB Serial transmission:\n"
        "   python track/test_esp_serial.py"
    )

    # -------------------------------------------------------------------------
    # SECTION 5: Complete Python Code Listings
    # -------------------------------------------------------------------------
    add_heading_1("5. Core OpenCV Code Listings")

    # hybrid_config.py
    add_file_title("track/hybrid_config.py")
    doc.add_paragraph("Global configuration, camera settings, 4-corner homography definition, and asset loaders:")
    add_code_block("track/hybrid_config.py", load_code("track/hybrid_config.py"))

    # recalibrate_track.py
    add_file_title("track/recalibrate_track.py")
    doc.add_paragraph("Interactive 4-corner ArUco homography alignment tool:")
    add_code_block("track/recalibrate_track.py", load_code("track/recalibrate_track.py"))

    # create_mask.py
    add_file_title("track/create_mask.py")
    doc.add_paragraph("Interactive drivable road corridor painting tool:")
    add_code_block("track/create_mask.py", load_code("track/create_mask.py"))

    # draw_centerline.py
    add_file_title("track/draw_centerline.py")
    doc.add_paragraph("Interactive centerline tracing and progress waypoint generator:")
    add_code_block("track/draw_centerline.py", load_code("track/draw_centerline.py"))

    # calculate_progress.py
    add_file_title("track/calculate_progress.py")
    doc.add_paragraph("Spline interpolation, cumulative arc-length calculator, and SVG geometry generator:")
    add_code_block("track/calculate_progress.py", load_code("track/calculate_progress.py"))

    # test_progress.py
    add_file_title("track/test_progress.py")
    doc.add_paragraph("Interactive click-to-verify sanity checker for centerline and mask:")
    add_code_block("track/test_progress.py", load_code("track/test_progress.py"))

    # hybrid_tracking.py
    add_file_title("track/hybrid_tracking.py")
    doc.add_paragraph("Main OpenCV live tracking engine, WebSocket telemetry streamer, and ESP-NOW serial broadcaster:")
    add_code_block("track/hybrid_tracking.py", load_code("track/hybrid_tracking.py"))

    # camera_test.py
    add_file_title("camera/camera_test.py")
    doc.add_paragraph("1080p MJPG camera diagnostic preview tool:")
    add_code_block("camera/camera_test.py", load_code("camera/camera_test.py"))

    # pick_hsv_color.py
    add_file_title("camera/pick_hsv_color.py")
    doc.add_paragraph("Interactive HSV color picker for tuning car roof detection:")
    add_code_block("camera/pick_hsv_color.py", load_code("camera/pick_hsv_color.py"))

    # -------------------------------------------------------------------------
    # SECTION 6: Quick Command Cheatsheet Table
    # -------------------------------------------------------------------------
    add_heading_1("6. Quick-Command Cheatsheet")
    table_cs = doc.add_table(rows=11, cols=4)
    table_cs.alignment = WD_TABLE_ALIGNMENT.CENTER
    cs_headers = ["Stage", "Command", "Purpose", "Key Controls"]
    for i, h in enumerate(cs_headers):
        cell = table_cs.cell(0, i)
        shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="1B365D"/>')
        cell._tc.get_or_add_tcPr().append(shd)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(h)
        r.font.bold = True
        r.font.size = Pt(8.5)
        r.font.color.rgb = RGBColor(255, 255, 255)

    cs_data = [
        ("0. Env Activate", r".\.venv\Scripts\Activate.ps1", "Activate Python 3.12 with OpenCV 5.0", "-"),
        ("1. Camera Scan", "python camera/camera_detect.py", "Scan USB indices (0 = front, 1 = external)", "-"),
        ("2. Camera Test", "python camera/camera_test.py 1", "Verify video feed and 1080p focus", "Q: quit"),
        ("3. 4-ArUco Homography", "python track/recalibrate_track.py --camera 1", "Align 4 corner tags & capture reference", "S: save, Q: quit"),
        ("4. Paint Road Mask", "python track/create_mask.py", "Paint drivable road boundary corridor", "L-drag: paint, R: reset, S: save"),
        ("5. Trace Centerline", "python track/draw_centerline.py", "Click road center (start at Finish line!)", "L-click: point, M: mask, S: save"),
        ("6. Roof Color Tune", "python camera/pick_hsv_color.py", "Click car roofs to get venue HSV values", "L-click: sample, Q: quit"),
        ("7. Sanity Check", "python track/test_progress.py", "Verify mask filtering & progress %", "L-click: test point, Q: quit"),
        ("8. Web Server", "python run_web.py", "Starts dashboard (:3000) & WS (:8080)", "Ctrl+C: stop"),
        ("9. OpenCV Tracking", "python track/hybrid_tracking.py", "60 FPS full tracking & ESP broadcast", "P: re-roll power-up, Q: quit")
    ]
    for row_idx, row_data in enumerate(cs_data, start=1):
        for col_idx, text in enumerate(row_data):
            cell = table_cs.cell(row_idx, col_idx)
            shd_col = "F8F9FA" if row_idx % 2 == 1 else "FFFFFF"
            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{shd_col}"/>')
            cell._tc.get_or_add_tcPr().append(shd)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(3)
            p.paragraph_format.space_after = Pt(3)
            r = p.add_run(text)
            r.font.size = Pt(8)

    doc.add_paragraph().paragraph_format.space_after = Pt(12)

    # Save to files
    out_files = [
        _DIR / "SmashKarts_Complete_Hybrid_Manual_Updated.docx",
        _DIR / "SmashKarts_Full_Track_Calibration_Manual.docx"
    ]

    for out_path in out_files:
        try:
            doc.save(str(out_path))
            print(f">>> Document successfully saved to: {out_path.name} <<<")
        except PermissionError:
            fallback = out_path.parent / f"{out_path.stem}_Latest.docx"
            doc.save(str(fallback))
            print(f"NOTICE: {out_path.name} was open in Word. Saved to: {fallback.name}")
        except Exception as e:
            print(f"Notice: Could not save to {out_path}: {e}")

    # Secondary save location if directory exists
    risha_dir = Path(r"c:\Users\risha\OneDrive\Desktop\sk")
    if risha_dir.exists():
        try:
            doc.save(str(risha_dir / "SmashKarts_Full_Track_Calibration_Manual.docx"))
            print(f">>> Also saved secondary copy to: {risha_dir} <<<")
        except Exception:
            pass

if __name__ == '__main__':
    create_document()
