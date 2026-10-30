"""
track/draw_centerline.py - Interactive Centerline Tracing Tool
==============================================================
Allows clicking sequential waypoints along the track centerline directly on
the updated track_reference.png (with track_mask.png overlay if present).

Controls:
  - Left Mouse Click : Place next centerline point (Start from the Finish Line!)
  - U                : Undo last point
  - R                : Reset all points
  - S                : Save centerline_points.npy (and automatically triggers calculate_progress.py)
  - Q                : Quit without saving
"""

import cv2
import numpy as np
import subprocess
import sys
from pathlib import Path

P = Path(__file__).resolve().parent
ref_path = P / "track_reference.png"

if not ref_path.exists():
    raise FileNotFoundError(
        f"Missing {ref_path}.\n"
        f"Run 'python track/recalibrate_track.py' first to capture the live track reference."
    )

raw_image = cv2.imread(str(ref_path))
if raw_image is None:
    raise RuntimeError(f"Could not load image from {ref_path}")

H_img, W_img = raw_image.shape[:2]

# Load track_mask.png if present to show the user the painted corridor
mask_path = P / "track_mask.png"
if mask_path.exists():
    mask = cv2.imread(str(mask_path), 0)
    if mask is not None and mask.shape == (H_img, W_img):
        overlay = raw_image.copy()
        overlay[mask == 255] = (0, 255, 0)
        base_image = cv2.addWeighted(raw_image, 0.70, overlay, 0.30, 0)
    else:
        base_image = raw_image.copy()
else:
    base_image = raw_image.copy()

pts = []

def mouse(event, x, y, flags, data):
    if event == cv2.EVENT_LBUTTONDOWN:
        cx = max(0, min(W_img - 1, int(x)))
        cy = max(0, min(H_img - 1, int(y)))
        pts.append((cx, cy))
        print(f"Point #{len(pts)}: ({cx}, {cy})")

def main():
    window_name = "Trace Track Centerline (1260x700 - Auto Scaled)"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 1260, 700)
    cv2.setMouseCallback(window_name, mouse)

    show_mask = True
    print("=" * 70)
    print("INTERACTIVE CENTERLINE TRACING TOOL (Single Track)")
    print("=" * 70)
    print("Instructions:")
    print("  1. Click sequentially along the center of the road.")
    print("  2. CRUCIAL: START AT THE START / FINISH LINE and trace the full circuit loop.")
    print("  3. [M] Toggle Mask overlay | [U] Undo | [R] Reset | [S] Save | [Q] Quit")
    print("=" * 70)

    while True:
        view = (base_image if show_mask else raw_image).copy()

        if pts:
            # Draw line segments
            for i, pt in enumerate(pts):
                cv2.circle(view, pt, 5, (0, 0, 255), -1)
                cv2.circle(view, pt, 7, (255, 255, 255), 1)
                if i == 0:
                    cv2.putText(view, "START / FINISH LINE (Progress: 0%)", (pt[0] + 12, pt[1] - 8),
                                cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 0), 2)

            if len(pts) > 1:
                cv2.polylines(view, [np.array(pts, np.int32)], False, (0, 0, 255), 2)
            if len(pts) > 2:
                # Loop preview closing line
                cv2.line(view, pts[-1], pts[0], (0, 180, 255), 1, cv2.LINE_AA)

        # HUD Overlay
        cv2.rectangle(view, (0, 0), (W_img, 45), (15, 15, 20), -1)
        hud_text = f"Points: {len(pts)} | [L-Click] Point | [M] Mask ({'ON' if show_mask else 'OFF'}) | [U] Undo | [R] Reset | [S] Save"
        cv2.putText(view, hud_text, (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.60, (0, 255, 255), 2)

        cv2.imshow(window_name, view)
        key = cv2.waitKey(20) & 0xFF

        if key == ord('m'):
            show_mask = not show_mask
            print(f"Mask overlay: {'ON' if show_mask else 'OFF'}")
        elif key == ord('u') and pts:
            popped = pts.pop()
            print(f"Undid point: {popped} (Remaining: {len(pts)})")
        elif key == ord('r'):
            pts.clear()
            print("Cleared all points.")
        elif key == ord('s') and len(pts) >= 4:
            # Close the loop
            closed_pts = np.array(pts + [pts[0]], dtype=np.float32)
            np.save(P / "centerline_points.npy", closed_pts)
            print("\n" + "=" * 60)
            print(f">>> SAVED centerline_points.npy ({len(closed_pts)} points)! <<<")
            print("Running calculate_progress.py to generate dense progress...")
            print("=" * 60)

            # Auto-run calculate_progress.py
            calc_script = P / "calculate_progress.py"
            if calc_script.exists():
                subprocess.run([sys.executable, str(calc_script)], check=True)
            break
        elif key == ord('q'):
            break

    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()
