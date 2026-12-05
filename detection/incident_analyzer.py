"""Conservative stationary-vehicle screening for human review."""
from collections import defaultdict

class IncidentAnalyzer:
    def __init__(self, fps: float, stationary_seconds: float = 4.0, motion_threshold: float = 0.015):
        self.fps = fps if fps > 0 else 25.0
        self.stationary_seconds = stationary_seconds
        self.minimum_frames = max(1, int(self.fps * stationary_seconds))
        self.motion_threshold = motion_threshold
        self.history = defaultdict(list)
        self.alerts = []
        self.alerted = set()
        self.abrupt_stops = set()
        self.alerted_pairs = set()

    def update(self, frame_index, observations, timestamp_seconds=None):
        """Screen tracked motion; optional timestamps support uneven live sampling."""
        now = float(timestamp_seconds) if timestamp_seconds is not None else frame_index / self.fps
        abrupt_now = set()
        for item in observations:
            tid, box = item.get("track_id"), item["bbox"]
            if tid is None:
                continue
            cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
            hist = self.history[tid]
            hist.append((now, cx, cy, box))
            while len(hist) > 2 and now - hist[0][0] > self.stationary_seconds + 1.0:
                hist.pop(0)
            if len(hist) >= 3 and (tid, "abrupt_stop") not in self.alerted:
                before, middle, end = hist[-3], hist[-2], hist[-1]
                before_height = max(1, before[3][3] - before[3][1])
                end_height = max(1, end[3][3] - end[3][1])
                before_dt = max(0.05, middle[0] - before[0])
                after_dt = max(0.05, end[0] - middle[0])
                prior_speed = (((middle[1] - before[1]) ** 2 + (middle[2] - before[2]) ** 2) ** .5 / before_height) / before_dt
                current_speed = (((end[1] - middle[1]) ** 2 + (end[2] - middle[2]) ** 2) ** .5 / end_height) / after_dt
                if prior_speed >= 0.18 and current_speed <= 0.04:
                    self.alerted.add((tid, "abrupt_stop"))
                    self.abrupt_stops.add(tid)
                    abrupt_now.add(tid)
                    self.alerts.append({"event_type": "potential_abrupt_stop", "track_id": tid, "timestamp_seconds": round(middle[0], 1), "duration_seconds": round(after_dt, 1), "evidence": "The tracked vehicle’s image movement dropped sharply between sampled frames.", "review_note": "Potential abrupt-stop signal only. It may reflect ordinary traffic, camera movement, or tracking jitter; check nearby vehicles and context manually."})
            if (tid, "stationary") in self.alerted or len(hist) < 2:
                continue
            start, end = hist[0], hist[-1]
            bbox_height = max(1, end[3][3] - end[3][1])
            displacement = ((end[1] - start[1]) ** 2 + (end[2] - start[2]) ** 2) ** .5 / bbox_height
            elapsed = end[0] - start[0]
            if elapsed >= self.stationary_seconds and displacement < self.motion_threshold:
                self.alerted.add((tid, "stationary"))
                self.alerts.append({"event_type": "stationary_vehicle", "track_id": tid, "timestamp_seconds": round(start[0], 1), "duration_seconds": round(elapsed, 1), "evidence": "Tracked vehicle remained near the same image position for the screening interval.", "review_note": "Potential stationary-vehicle signal; verify whether it is stopped in an active roadway, in a queue, at a signal, or parked."})
        tracked = [item for item in observations if item.get("track_id") is not None]
        for index, first in enumerate(tracked):
            first_id = first["track_id"]
            for second in tracked[index + 1:]:
                second_id = second["track_id"]
                if first_id not in abrupt_now and second_id not in abrupt_now:
                    continue
                pair = tuple(sorted((first_id, second_id)))
                if first_id == second_id or pair in self.alerted_pairs or self._overlap(first["bbox"], second["bbox"]) < 0.25:
                    continue
                self.alerted_pairs.add(pair)
                self.alerts.append({"event_type": "potential_vehicle_interaction", "track_id": first_id, "other_track_id": second_id, "timestamp_seconds": round(now, 1), "duration_seconds": 0.0, "evidence": "Two tracked vehicle boxes overlapped in a sampled frame as one vehicle showed an abrupt-stop signal.", "review_note": "Possible vehicle interaction for review; ordinary overlap or occlusion can look similar. Inspect the original video before drawing conclusions."})

    @staticmethod
    def _overlap(first, second):
        x1, y1 = max(first[0], second[0]), max(first[1], second[1])
        x2, y2 = min(first[2], second[2]), min(first[3], second[3])
        intersection = max(0, x2 - x1) * max(0, y2 - y1)
        first_area = max(0, first[2] - first[0]) * max(0, first[3] - first[1])
        second_area = max(0, second[2] - second[0]) * max(0, second[3] - second[1])
        union = first_area + second_area - intersection
        return intersection / union if union else 0.0
