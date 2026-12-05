"""Video validation helpers."""
from pathlib import Path
import cv2

SUPPORTED_EXTENSIONS = {".mp4", ".mov"}

def validate_video(path: Path):
    path = Path(path)
    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported video format. Please upload an MP4 or MOV file.")
    if not path.exists() or path.stat().st_size == 0:
        raise ValueError("The uploaded file is empty or unavailable.")
    cap = cv2.VideoCapture(str(path))
    try:
        if not cap.isOpened():
            raise ValueError("This file could not be read as a video. Try another MP4 or MOV file.")
        width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS) or 0.0
        if not width or not height or frames <= 0:
            raise ValueError("The video has no readable frames or valid dimensions.")
        return {"width": width, "height": height, "frames": frames, "fps": fps}
    finally:
        cap.release()


def snapshot(frame):
    from datetime import datetime, timezone
    path = Path(__file__).resolve().parents[1] / "outputs" / ("crash_" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ") + ".jpg")
    if not cv2.imwrite(str(path), frame, [cv2.IMWRITE_JPEG_QUALITY, 95]):
        raise OSError("Could not save crash evidence")
    return path
