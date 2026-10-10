class LapDetector:
    def __init__(self, initial_progress):
        self.progress = initial_progress
        self.travelled = 0.0

    def advance(self, progress):
        delta = (progress - self.progress + 0.5) % 1 - 0.5
        # Reject reverse jitter; never move the accepted reference backwards.
        if delta < 0 or delta > 0.12:
            return 0.0, False
        crossed = self.progress > 0.8 and progress < 0.2
        self.travelled += delta
        valid_lap = crossed and self.travelled >= 0.8
        if valid_lap:
            self.travelled = progress
        self.progress = progress
        return delta, valid_lap
