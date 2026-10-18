import cv2
import numpy as np
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent

# Load binary track mask
mask = cv2.imread(
    str(TRACK_DIR / "track_mask.png"),
    cv2.IMREAD_GRAYSCALE
)

if mask is None:
    raise FileNotFoundError("track_mask.png not found")

# Find all white pixels
# np.where returns (y, x), so reverse to (x, y)
y_coords, x_coords = np.where(mask == 255)

track_pixels = np.column_stack((x_coords, y_coords))

# Save coordinates
np.save(
    str(TRACK_DIR / "track_pixels.npy"),
    track_pixels
)

# Print information
print("Track mask dimensions:", mask.shape)
print("Total valid track pixels:", len(track_pixels))

print("\nFirst 10 track coordinates:")
print(track_pixels[:10])

print("\nSaved to track_pixels.npy")

# Verify that all extracted points are valid track pixels
assert np.all(
    mask[track_pixels[:, 1], track_pixels[:, 0]] == 255
)

print("Verification successful!")