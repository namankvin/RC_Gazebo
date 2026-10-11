class LapDetector:
    def __init__(self, initial_progress, armed=None):
        self.progress = initial_progress
        self.travelled = 0.0
        self.next_checkpoint = 1
        # The small start zone accommodates a standing grid near the finish.
        self.armed = initial_progress <= .025 if armed is None else armed

    def advance(self, progress, finish_crossed=True, max_delta=0.12):
        delta = (progress - self.progress + 0.5) % 1 - 0.5
        # Reject reverse jitter; never move the accepted reference backwards.
        if delta < -1e-9 or delta > max_delta + 1e-9:
            return 0.0, False
        if delta < 0:
            return 0.0, False
        crossed = self.progress > 0.8 and progress < 0.2
        self.travelled += delta
        for checkpoint in range(self.next_checkpoint, 4):
            if self.progress <= checkpoint / 4 + 1e-9 and checkpoint / 4 <= self.progress + delta + 1e-9:
                self.next_checkpoint = checkpoint + 1
            else:
                break
        valid_lap = crossed and finish_crossed and self.armed and self.travelled >= 0.8 and self.next_checkpoint == 4
        if crossed:
            self.travelled = progress
            self.next_checkpoint = 1
            self.armed = finish_crossed
        self.progress = progress
        return delta, valid_lap
