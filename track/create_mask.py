"""
track/create_mask.py - Interactive Drivable Track Masking Tool
=============================================================
Allows painting the exact drivable road boundary onto track_reference.png.
Any detection outside this mask (e.g. spectator shoes, shadows, background glare)
is strictly rejected by OpenCV tracking.

Controls:
  - Left Mouse Button (Hold & Drag)  : Paint drivable track corridor (Green overlay / White 255)
  - Right Mouse Button (Hold & Drag) : Erase / Remove mask (Black 0)
  - [+] or [=]                       : Increase brush size
  - [-]                              : Decrease brush size
  - [R]                              : Reset / Clear mask to start fresh
  - [S]                              : Save to track_mask.png
  - [Q]                              : Quit
"""

import cv2
import numpy as np
import sys
from pathlib import Path

P = Path(__file__).resolve().parent
ref_path = P / "track_reference.png"

if not ref_path.exists():
    raise FileNotFoundError(
        f"Missing {ref_path}.\n"
        f"Please run 'python track/recalibrate_track.py' first to capture the live track reference."
    )

image = cv2.imread(str(ref_path))
if image is None:
    raise RuntimeError(f"Could not load image from {ref_path}")

H_img, W_img = image.shape[:2]

# Load existing mask if present, otherwise initialize blank black canvas
mask_path = P / "track_mask.png"
if mask_path.exists():
    mask = cv2.imread(str(mask_path), 0)
    if mask is None or mask.shape != (H_img, W_img):
        mask = np.zeros((H_img, W_img), dtype=np.uint8)
    else:
        print("[Mask Tool] Loaded existing track_mask.png for editing. (Press 'R' to clear).")
else:
    mask = np.zeros((H_img, W_img), dtype=np.uint8)

brush_radius = 28
painting_mode = None  # None, 255 (paint), 0 (erase)
last_pt = None

def mouse_callback(event, x, y, flags, param):
    global painting_mode, last_pt, mask

    # Clamp coordinates to canvas bounds
    cx = max(0, min(W_img - 1, int(x)))
    cy = max(0, min(H_img - 1, int(y)))

    if event == cv2.EVENT_LBUTTONDOWN:
        painting_mode = 255
        last_pt = (cx, cy)
        cv2.circle(mask, last_pt, brush_radius, 255, -1)

    elif event == cv2.EVENT_RBUTTONDOWN:
        painting_mode = 0
        last_pt = (cx, cy)
        cv2.circle(mask, last_pt, brush_radius, 0, -1)

    elif event == cv2.EVENT_MOUSEMOVE:
        if painting_mode is not None:
            pt = (cx, cy)
            if last_pt is not None:
                cv2.line(mask, last_pt, pt, painting_mode, brush_radius * 2)
                cv2.circle(mask, pt, brush_radius, painting_mode, -1)
            last_pt = pt

    elif event in (cv2.EVENT_LBUTTONUP, cv2.EVENT_RBUTTONUP):
        painting_mode = None
        last_pt = None

def main():
    global mask, brush_radius

    window_name = "SmashKart - Paint Drivable Track Mask"
    cv2.namedWindow(window_name, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(window_name, 1260, 700)
    cv2.setMouseCallback(window_name, mouse_callback)

    print("=" * 70)
    print("INTERACTIVE TRACK MASKING TOOL (Single Track)")
    print("=" * 70)
    print("Instructions:")
    print("  1. Hold LEFT CLICK and drag to paint the green drivable corridor.")
    print("  2. Hold RIGHT CLICK and drag to erase mistakes outside the road.")
    print("  3. Use [+] / [-] keys to adjust brush size.")
    print("  4. Press [R] to reset and clear the canvas.")
    print("  5. Press [S] to save and lock in track_mask.png.")
    print("  6. Press [Q] to quit.")
    print("=" * 70)

    saved = False

    while True:
        # Create visual composite: Track reference + green mask overlay
        overlay = image.copy()
        overlay[mask == 255] = (0, 255, 0)
        display = cv2.addWeighted(image, 0.65, overlay, 0.35, 0)

        # Top HUD Banner
        cv2.rectangle(display, (0, 0), (W_img, 45), (15, 15, 20), -1)
        hud_text = (f"Brush: {brush_radius}px (+/-) | "
                    f"[L-Click] Paint Road | [R-Click] Erase | [R] Clear | [S] Save | [Q] Quit")
        cv2.putText(display, hud_text, (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.65, (0, 255, 255), 2)

        cv2.imshow(window_name, display)

        key = cv2.waitKey(20) & 0xFF
        if key == ord('s'):
            cv2.imwrite(str(P / "track_mask.png"), mask)
            saved = True
            print("\n" + "=" * 60)
            print(f">>> SAVED track_mask.png SUCCESSFULLY ({np.count_nonzero(mask)} white px)! <<<")
            print("=" * 60 + "\n")
            break
        elif key == ord('r'):
            mask = np.zeros((H_img, W_img), dtype=np.uint8)
            print("[Mask Tool] Mask cleared. Ready for fresh trace.")
        elif key in (ord('+'), ord('=')):
            brush_radius = min(120, brush_radius + 4)
        elif key in (ord('-'), ord('_')):
            brush_radius = max(4, brush_radius - 4)
        elif key == ord('q'):
            break

    cv2.destroyAllWindows()

    if not saved and not mask_path.exists():
        print("Notice: Exited without creating track_mask.png.")

if __name__ == "__main__":
    main()
