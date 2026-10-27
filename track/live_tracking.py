"""
track/live_tracking.py - Live OpenCV Tracking Node (Right Half Live Zone) & Website API Telemetry Streamer
===========================================================================================================
Mirror of track/hybrid_tracking.py.
"""

import sys
from pathlib import Path

_DIR = Path(__file__).resolve().parent
if str(_DIR) not in sys.path:
    sys.path.insert(0, str(_DIR))

from hybrid_tracking import main

if __name__ == '__main__':
    main()
