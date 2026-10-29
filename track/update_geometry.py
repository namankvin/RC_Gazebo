import cv2
import json
import numpy as np
from pathlib import Path

P = Path(__file__).resolve().parent

# 1. Load mask and centerline
mask_file = P / "track_mask.png"
if not mask_file.exists():
    print("track_mask.png not found!")
    exit(1)

mask = cv2.imread(str(mask_file), cv2.IMREAD_GRAYSCALE)
centerline_file = P / "centerline_points.npy"
centerline = np.load(str(centerline_file)) if centerline_file.exists() else None

# 2. Extract outer and inner contours
contours, _ = cv2.findContours(mask, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
if len(contours) < 2:
    print(f"Expected at least 2 contours (outer & inner), found {len(contours)}")
    exit(1)

c_outer, c_inner = (contours[0], contours[1]) if cv2.contourArea(contours[0]) > cv2.contourArea(contours[1]) else (contours[1], contours[0])

# Smooth contours slightly for clean SVG rendering
poly_outer = cv2.approxPolyDP(c_outer, 1.2, True)[:, 0, :]
poly_inner = cv2.approxPolyDP(c_inner, 1.2, True)[:, 0, :]

def poly_to_svg(poly):
    cmds = [f"M {poly[0][0]},{poly[0][1]}"]
    for pt in poly[1:]:
        cmds.append(f"L {pt[0]},{pt[1]}")
    cmds.append("Z")
    return " ".join(cmds)

road_svg = f"{poly_to_svg(poly_outer)} {poly_to_svg(poly_inner)}"

# 3. Centerline SVG
if centerline is not None:
    cl_cmds = [f"M {centerline[0][0]:.1f},{centerline[0][1]:.1f}"]
    for pt in centerline[1:]:
        cl_cmds.append(f"L {pt[0]:.1f},{pt[1]:.1f}")
    cl_cmds.append("Z")
    centerline_svg = " ".join(cl_cmds)
    finish_pt = {"x": float(centerline[0][0]), "y": float(centerline[0][1])}
else:
    centerline_svg = ""
    finish_pt = {"x": 1446.0, "y": 841.0}

geom_data = {
    "road_path": road_svg,
    "centerline_path": centerline_svg,
    "finish_line": finish_pt,
    "portals": [
        {"id": 1, "type": "enter", "x": 900.0, "y": 819.0, "label": "TUNNEL ENTER 1"},
        {"id": 1, "type": "exit", "x": 900.0, "y": 706.0, "label": "TUNNEL EXIT 1"},
        {"id": 2, "type": "enter", "x": 900.0, "y": 482.0, "label": "TUNNEL PORTAL"},
        {"id": 2, "type": "exit", "x": 900.0, "y": 357.0, "label": "TUNNEL EXIT 2"}
    ]
}

# 4. Save to track/track_geometry.json
with open(P / "track_geometry.json", "w") as f:
    json.dump(geom_data, f, indent=2)
print("Updated track/track_geometry.json")

# 5. Save to web/track_geometry.json
web_geom = P.parent / "web" / "track_geometry.json"
with open(web_geom, "w") as f:
    json.dump(geom_data, f, indent=2)
print("Updated web/track_geometry.json")

# 6. Keep web/app.js TRACK_DATA fallback in sync
app_js_path = P.parent / "web" / "app.js"
if app_js_path.exists():
    import re
    app_content = app_js_path.read_text(encoding="utf-8")
    new_track_data = f'''const TRACK_DATA = {{
  road_path: {json.dumps(road_svg)},
  centerline_path: {json.dumps(centerline_svg)}
}};'''
    app_content = re.sub(r'const TRACK_DATA = \{[\s\S]*?\};', new_track_data, app_content, count=1)
    app_content = app_content.replace('x_px: 1368.0,\n        y_px: 840.0,', 'x_px: 1446.0,\n        y_px: 841.0,')
    app_content = app_content.replace('target_x: 1368.0,\n        target_y: 840.0,', 'target_x: 1446.0,\n        target_y: 841.0,')
    app_js_path.write_text(app_content, encoding="utf-8")
    print("Updated web/app.js TRACK_DATA fallback!")

