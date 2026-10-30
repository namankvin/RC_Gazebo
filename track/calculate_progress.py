"""
track/calculate_progress.py - Centerline Densification & Progress Generator
===========================================================================
Interpolates waypoint points into a dense 1-pixel spacing curve.
Generates:
  1. dense_centerline.npy     - High-density (x, y) coordinates
  2. cumulative_distance.npy  - Arc length to each index (in pixels)
  3. lap_length.npy           - Total circuit length (in pixels)
  4. track_mask.png           - Binary mask generated automatically along centerline
  5. Updates track_geometry.json with the new SVG centerline path for the web UI
"""

import json
import cv2
import numpy as np
import sys
from pathlib import Path

P = Path(__file__).resolve().parent
if str(P) not in sys.path:
    sys.path.insert(0, str(P))
from hybrid_config import W, H
centerline_file = P / "centerline_points.npy"

if not centerline_file.exists():
    raise FileNotFoundError(f"Missing {centerline_file}. Run draw_centerline.py first.")

points = np.load(centerline_file)
if len(points) < 4:
    raise ValueError(f"Need at least 4 points to form a closed track loop. Found {len(points)}.")

dense = [points[0]]
cum = [0.0]
total = 0.0

for a, b in zip(points[:-1], points[1:]):
    length = float(np.linalg.norm(b - a))
    n = max(1, int(np.ceil(length)))
    for j in range(1, n + 1):
        pt = a + (b - a) * (j / n)
        total += float(np.linalg.norm(pt - dense[-1]))
        dense.append(pt)
        cum.append(total)

if total <= 0:
    raise ValueError("Lap length calculation resulted in zero.")

dense_arr = np.array(dense[:-1], dtype=np.float32)
cum_arr = np.array(cum[:-1], dtype=np.float32)

np.save(P / "dense_centerline.npy", dense_arr)
np.save(P / "cumulative_distance.npy", cum_arr)
np.save(P / "lap_length.npy", np.float64(total))

# 4. Check track_mask.png alignment with the new centerline
mask_file = P / "track_mask.png"
mask_valid = False

if mask_file.exists():
    try:
        existing_mask = cv2.imread(str(mask_file), cv2.IMREAD_GRAYSCALE)
        if existing_mask is not None and existing_mask.shape == (H, W):
            ys = np.clip(dense_arr[:, 1].astype(int), 0, H - 1)
            xs = np.clip(dense_arr[:, 0].astype(int), 0, W - 1)
            coverage = float(np.sum(existing_mask[ys, xs] == 255)) / len(dense_arr)
            print(f"Mask alignment check: {coverage * 100:.1f}% of centerline points are inside track_mask.png")
            if coverage >= 0.70:
                mask_valid = True
                print("Preserved existing matching track_mask.png.")
            else:
                print("Track design changed or dimensions resized! Old mask no longer covers the new circuit.")
    except Exception as e:
        print(f"Notice during mask check: {e}")

if not mask_valid:
    # Auto-generate fresh road mask along the new centerline (75px road width)
    new_mask = np.zeros((H, W), dtype=np.uint8)
    cv2.polylines(new_mask, [dense_arr.astype(np.int32)], isClosed=True, color=255, thickness=75)
    cv2.imwrite(str(mask_file), new_mask)
    print(f"Auto-generated new track_mask.png matching the new track design (75px road corridor, {W}x{H}).")

# 5. Build SVG path strings and update track_geometry.json
svg_commands = [f"M {points[0][0]:.1f},{points[0][1]:.1f}"]
for pt in points[1:]:
    svg_commands.append(f"L {pt[0]:.1f},{pt[1]:.1f}")
svg_commands.append("Z")
centerline_svg = " ".join(svg_commands)

# Extract road SVG corridor from mask
road_svg = None
if mask_file.exists():
    try:
        mask_img = cv2.imread(str(mask_file), cv2.IMREAD_GRAYSCALE)
        cnts, _ = cv2.findContours(mask_img, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE)
        if cnts:
            svg_parts = []
            for cnt in cnts:
                if cv2.contourArea(cnt) > 200:
                    poly = cv2.approxPolyDP(cnt, 1.2, True)[:, 0, :]
                    c = [f"M {poly[0][0]},{poly[0][1]}"]
                    for p in poly[1:]:
                        c.append(f"L {p[0]},{p[1]}")
                    c.append("Z")
                    svg_parts.append(" ".join(c))
            if svg_parts:
                road_svg = " ".join(svg_parts)
                print(f"Extracted vectorized road corridor SVG ({len(svg_parts)} contour boundaries)!")
    except Exception as e:
        print(f"Notice: Could not extract road SVG: {e}")

geom_path = P / "track_geometry.json"
if geom_path.exists():
    try:
        with open(geom_path, "r") as f:
            geom_data = json.load(f)
        if road_svg:
            geom_data["road_path"] = road_svg
        geom_data["centerline_path"] = centerline_svg
        geom_data["finish_line"] = {"x": float(points[0][0]), "y": float(points[0][1])}
        geom_data["portals"] = []
        with open(geom_path, "w") as f:
            json.dump(geom_data, f, indent=2)
        print("Updated track/track_geometry.json with new road & centerline SVG paths and finish line!")

        web_geom_path = P.parent / "web" / "track_geometry.json"
        if web_geom_path.parent.exists():
            with open(web_geom_path, "w") as f:
                json.dump(geom_data, f, indent=2)
            print("Updated web/track_geometry.json for the live dashboard!")
    except Exception as e:
        print(f"Notice: Could not update track_geometry.json: {e}")

print("=" * 60)
print(">>> DENSE CENTERLINE & GEOMETRY GENERATED! <<<")
print(f"Points in dense centerline : {len(dense_arr)}")
print(f"Total Circuit Lap Length   : {total:.1f} px (~{total * 0.3048 / 100:.2f} m)")
print("Saved:")
print("  - dense_centerline.npy")
print("  - cumulative_distance.npy")
print("  - lap_length.npy")
print("  - track_mask.png")
print("=" * 60)
