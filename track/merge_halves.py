import cv2
import numpy as np
from pathlib import Path
from hybrid_config import W, H

P = Path(__file__).resolve().parent

# Load warped half captures and masks
right_img = cv2.imread(str(P / "right_warped.png"))
right_mask = cv2.imread(str(P / "right_valid.png"), 0)

left_img = cv2.imread(str(P / "left_warped.png"))
left_mask = cv2.imread(str(P / "left_valid.png"), 0)

if right_img is None or left_img is None:
    raise FileNotFoundError("Run capture_halves.py for both 'right' and 'left' before merging.")

# Initialize blank full-track canvas (H, W, 3)
full_track = np.zeros((H, W, 3), dtype=np.uint8)

m_right = (right_mask > 0)
m_left = (left_mask > 0)

# Restrict masks around the center seam (half_W) with a small blend margin (20px)
# This prevents data from one half from bleeding across the entire opposite side
half_W = int(W // 2)
seam_margin = 20

m_left[:, half_W + seam_margin:] = False
m_right[:, :half_W - seam_margin] = False

# Place pixels from both halves
full_track[m_right] = right_img[m_right]
full_track[m_left] = left_img[m_left]

# Smoothly blend along the center boundary seam where they overlap
overlap = m_right & m_left
if np.any(overlap):
    blended = cv2.addWeighted(right_img, 0.5, left_img, 0.5, 0)
    full_track[overlap] = blended[overlap]

# Save output
cv2.imwrite(str(P / "track_reference.png"), full_track)
print("Saved side-by-side full track as track_reference.png")

# Preview output window
cv2.imshow("Full Track Reference", cv2.resize(full_track, (900, 500)))
cv2.waitKey(0)
cv2.destroyAllWindows()