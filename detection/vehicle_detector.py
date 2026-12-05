"""YOLO-based vehicle detection and video annotation."""
from pathlib import Path
from collections import Counter
import shutil
import subprocess
import cv2
from .incident_analyzer import IncidentAnalyzer

DEFAULT_MODEL = Path(__file__).resolve().parents[1] / "models" / "aeroedge_yolo11n.pt"
COCO_VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}
AERIAL_LABELS = {
    "car": "car", "truck": "truck", "bus": "bus", "van": "van",
    "bicycle_motor": "two_wheeler", "motor": "two_wheeler",
}
COLORS = {
    "car": (56, 189, 248), "motorcycle": (167, 139, 250), "two_wheeler": (167, 139, 250),
    "bus": (251, 146, 60), "truck": (52, 211, 153), "van": (255, 191, 64),
}

class VehicleDetector:
    def __init__(self, model_name=None, confidence=0.25, stationary_seconds=4.0, inference_size=960):
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError("Ultralytics is missing. Install dependencies with: pip install -r requirements.txt") from exc
        self.model_path = Path(model_name) if model_name else DEFAULT_MODEL
        if not self.model_path.exists():
            raise FileNotFoundError(
                f"AeroGuard's aerial vehicle model is missing: {self.model_path}. "
                "Download it using the command in the README."
            )
        self.model = YOLO(str(self.model_path))
        self.confidence = confidence
        self.stationary_seconds = stationary_seconds
        self.inference_size = inference_size
        model_names = {int(key): str(value).lower() for key, value in self.model.names.items()}
        if any(name in AERIAL_LABELS for name in model_names.values()):
            self.class_map = {class_id: AERIAL_LABELS[name] for class_id, name in model_names.items() if name in AERIAL_LABELS}
        else:
            self.class_map = {class_id: name for class_id, name in COCO_VEHICLE_CLASSES.items() if class_id in model_names}
        if not self.class_map:
            raise RuntimeError(f"The model has no supported vehicle classes: {model_names}")
        self.vehicle_class_ids = sorted(self.class_map)

    def track_frame(self, frame):
        """Detect and annotate one frame while keeping ByteTrack state between calls."""
        result = self.model.track(
            frame, persist=True, tracker="bytetrack.yaml", classes=self.vehicle_class_ids,
            conf=self.confidence, imgsz=self.inference_size, agnostic_nms=True, verbose=False,
        )[0]
        observations, confidences, counts = [], [], Counter()
        boxes = result.boxes
        if boxes is not None:
            for box in boxes:
                cls = int(box.cls[0].item())
                if cls not in self.class_map:
                    continue
                label = self.class_map[cls]
                conf = float(box.conf[0].item())
                coords = box.xyxy[0].cpu().numpy().astype(int).tolist()
                track_id = int(box.id[0].item()) if box.id is not None else None
                counts[label] += 1
                confidences.append(conf)
                observations.append({"track_id": track_id, "bbox": coords, "class": label, "confidence": conf})
                x1, y1, x2, y2 = coords
                color = COLORS[label]
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                tag = f"{label.upper()}  {conf:.0%}" + (f"  ID {track_id}" if track_id is not None else "")
                cv2.rectangle(frame, (x1, max(0, y1 - 24)), (x1 + min(280, len(tag) * 9), y1), color, -1)
                cv2.putText(frame, tag, (x1 + 5, max(16, y1 - 7)), cv2.FONT_HERSHEY_SIMPLEX, .48, (10, 17, 30), 1, cv2.LINE_AA)
        return frame, observations, dict(counts), confidences

    def process_video(self, input_path: Path, output_path: Path, progress_callback=None, inference_fps=8.0, sample_callback=None):
        cap = cv2.VideoCapture(str(input_path))
        if not cap.isOpened():
            raise ValueError("The video could not be opened by OpenCV.")
        fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        width, height = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        if width <= 0 or height <= 0:
            cap.release()
            raise ValueError("The video has invalid dimensions.")
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        frame_stride = max(1, round(fps / max(1.0, inference_fps)))
        output_fps = fps / frame_stride
        writer = cv2.VideoWriter(str(output_path), cv2.VideoWriter_fourcc(*"mp4v"), output_fps, (width, height))
        if not writer.isOpened():
            cap.release()
            raise RuntimeError("Could not create the annotated MP4 output.")
        counts, ids, analyzer = Counter(), set(), IncidentAnalyzer(fps=fps, stationary_seconds=self.stationary_seconds)
        confidence_values, frame_index, sampled_frames = [], 0, 0
        try:
            while True:
                ok, frame = cap.read()
                if not ok:
                    break
                if frame_index % frame_stride:
                    frame_index += 1
                    continue
                frame, observations, frame_counts, frame_confidences = self.track_frame(frame)
                counts.update(frame_counts)
                confidence_values.extend(frame_confidences)
                ids.update(item["track_id"] for item in observations if item["track_id"] is not None)
                previous_alerts = len(analyzer.alerts)
                analyzer.update(frame_index, observations, timestamp_seconds=frame_index / fps)
                if sample_callback:
                    sample_callback(frame, observations, frame_index / fps, analyzer.alerts[previous_alerts:])
                writer.write(frame)
                sampled_frames += 1
                frame_index += 1
                if progress_callback and frame_index % max(1, int(fps)) < frame_stride:
                    pct = min(99, int(frame_index / total * 100)) if total else 0
                    progress_callback(pct, f"Screening aerial footage · {frame_index:,} of {total:,} source frames" if total else f"Screening aerial footage · {frame_index:,} source frames")
        finally:
            cap.release()
            writer.release()
        if sampled_frames == 0:
            output_path.unlink(missing_ok=True)
            raise ValueError("No readable frames were found in this video.")
        # OpenCV's mp4v output often cannot be played by browser video elements.
        # When FFmpeg is installed, convert it to the broadly supported H.264 MP4.
        ffmpeg = shutil.which("ffmpeg")
        if ffmpeg:
            compatible_path = output_path.with_name(f"{output_path.stem}_h264.tmp.mp4")
            try:
                converted = subprocess.run(
                    [ffmpeg, "-y", "-loglevel", "error", "-i", str(output_path),
                     "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                     "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(compatible_path)],
                    capture_output=True, text=True, timeout=600,
                )
                if converted.returncode == 0 and compatible_path.exists() and compatible_path.stat().st_size:
                    compatible_path.replace(output_path)
                else:
                    detail = converted.stderr.strip()[-500:]
                    raise RuntimeError(detail or "FFmpeg did not create an H.264 video.")
            except (OSError, subprocess.SubprocessError, RuntimeError):
                compatible_path.unlink(missing_ok=True)
        return {"output_path": str(output_path), "vehicle_counts": dict(counts), "total_detections": sum(counts.values()), "unique_vehicles": len(ids), "avg_confidence": sum(confidence_values) / len(confidence_values) if confidence_values else 0.0, "frames_processed": sampled_frames, "duration_seconds": frame_index / fps, "fps": fps, "analysis_fps": output_fps, "width": width, "height": height, "incidents": analyzer.alerts}
