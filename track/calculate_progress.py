print("CALCULATE PROGRESS SCRIPT STARTED")
import numpy as np
from pathlib import Path

TRACK_DIR = Path(__file__).resolve().parent

points = np.load(TRACK_DIR / "centerline_points.npy")

dense_points = [points[0]]
cumulative = [0.0]
total_distance = 0.0

for i in range(len(points) - 1):
    start = points[i]
    end = points[i + 1]

    length = np.linalg.norm(end - start)

    if length == 0:
        continue

    steps = max(1, int(np.ceil(length)))

    for j in range(1, steps + 1):
        t = j / steps
        p = start + t * (end - start)

        previous = dense_points[-1]
        total_distance += np.linalg.norm(p - previous)

        dense_points.append(p)
        cumulative.append(total_distance)

dense_points = np.array(dense_points)
cumulative = np.array(cumulative)

# Remove duplicate final point at start/finish
dense_points = dense_points[:-1]
cumulative = cumulative[:-1]

np.save(TRACK_DIR / "dense_centerline.npy", dense_points)
np.save(TRACK_DIR / "cumulative_distance.npy", cumulative)
np.save(TRACK_DIR / "lap_length.npy", np.array(total_distance))

print("Dense centerline points:", len(dense_points))
print("Total lap length (pixels):", round(total_distance, 2))
print("Files saved successfully!")