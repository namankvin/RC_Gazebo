import math
import cv2
import numpy as np


class ArucoDetector:
    def __init__(self):
        dictionary = cv2.aruco.getPredefinedDictionary(cv2.aruco.DICT_4X4_50)
        self.detector = cv2.aruco.ArucoDetector(dictionary, cv2.aruco.DetectorParameters())

    def detect(self, frame):
        corners, ids, _ = self.detector.detectMarkers(frame)
        result = []
        if ids is None:
            return result
        for marker, tag_id in zip(corners, ids.flatten()):
            points = marker.reshape(4, 2)
            centre = points.mean(axis=0)
            edge = points[1] - points[0]
            result.append(dict(marker_id=int(tag_id), pixel_x=float(centre[0]), pixel_y=float(centre[1]),
                heading=math.degrees(math.atan2(edge[1], edge[0])), corners=points.tolist()))
        return result

    @staticmethod
    def annotate(frame, detections):
        output = frame.copy()
        for d in detections:
            corners = np.asarray(d['corners'], dtype=np.int32)
            cv2.polylines(output, [corners], True, (100, 255, 130), 2)
            centre = (int(d['pixel_x']), int(d['pixel_y']))
            cv2.circle(output, centre, 3, (0, 80, 255), -1)
            cv2.putText(output, str(d['marker_id']), tuple(corners[0]), cv2.FONT_HERSHEY_SIMPLEX, .6, (100, 255, 130), 2)
        return output
