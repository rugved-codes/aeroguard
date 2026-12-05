"""Tracker configuration helpers. Ultralytics Track mode uses ByteTrack by default."""
TRACKER_CONFIG = "bytetrack.yaml"

def tracking_options():
    """Options shared by detector integrations for persistent ByteTrack IDs."""
    return {"persist": True, "tracker": TRACKER_CONFIG}
