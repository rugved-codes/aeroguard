"""AeroGuard Streamlit dashboard."""
from pathlib import Path
import tempfile
import base64
from collections import Counter

import streamlit as st
import streamlit.components.v1 as components
import cv2
import numpy as np

from detection.vehicle_detector import VehicleDetector
from detection.incident_analyzer import IncidentAnalyzer
from dashboard.components import render_header, render_summary, render_alerts, inject_styles
from utils.video_utils import validate_video

ROOT = Path(__file__).resolve().parent
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)
screen_share = components.declare_component("aeroguard_screen_share", path=str(ROOT / "dashboard" / "screen_share"))

st.set_page_config(page_title="AeroGuard | Traffic Intelligence", page_icon="🛰️", layout="wide")
inject_styles()
with st.sidebar:
    st.markdown("<div class='brand-mark'>✦</div><h2 class='brand-title'>AEROGUARD</h2><p class='muted'>AERIAL TRAFFIC INTELLIGENCE</p>", unsafe_allow_html=True)
    st.divider()
    st.markdown("### Live review")
    st.caption("AERIAL MODEL · LOCAL ANALYSIS")
    st.info("AeroGuard flags possible traffic cues for a person to check. It cannot confirm an accident or control the drone.")
    st.markdown("---")
    st.caption("LOCAL SCREEN ANALYSIS · NO DRONE CONTROL")

render_header()
st.markdown("## Live traffic")
st.markdown("Share the phone’s mirrored bird’s-eye drone view to detect and track cars, trucks, buses, vans, and two-wheelers. AeroGuard uses a model trained for aerial imagery and screens up to four frames per second; possible incident cues still need human review.")
step_cols = st.columns(3)
for col, number, copy in zip(step_cols, ("01", "02", "03"), ("Open the phone video in its own Mac window.", "Choose that video window in Share video window below.", "Review detections and possible cues against the video.")):
    col.markdown(f"<div class='step-card'><div class='step-number'>STEP {number}</div><div class='step-copy'>{copy}</div></div>", unsafe_allow_html=True)
screen_data = screen_share(key="aeroguard_screen_capture", default=None)

if "live_last_seq" not in st.session_state:
    st.session_state.live_last_seq = -1
    st.session_state.live_session_id = None
    st.session_state.live_counts = Counter()
    st.session_state.live_current_counts = Counter()
    st.session_state.live_ids = set()
    st.session_state.live_confidences = []
    st.session_state.live_alerts = []
    st.session_state.live_frames = 0
    st.session_state.live_analyzer = IncidentAnalyzer(fps=4, stationary_seconds=4.0)

for key, default in {
    "live_current_counts": Counter(),
    "live_ids": set(),
    "live_confidences": [],
    "live_alerts": [],
    "live_frames": 0,
    "live_counts": Counter(),
    "live_sharing": False,
    "live_session_id": None,
}.items():
    st.session_state.setdefault(key, default)

if isinstance(screen_data, dict):
    # The component iframe gets a fresh sequence counter after a browser refresh.
    # Pair the counter with a per-iframe ID so a previous session cannot block new frames.
    component_session = screen_data.get("session_id")
    if component_session and component_session != st.session_state.live_session_id:
        st.session_state.live_session_id = component_session
        st.session_state.live_last_seq = -1
        st.session_state.live_sharing = False
    seq = int(screen_data.get("seq", -1))
    if seq != st.session_state.live_last_seq:
        st.session_state.live_last_seq = seq
        if screen_data.get("state") == "stopped":
            st.session_state.live_sharing = False
            st.session_state.pop("live_frame_jpeg", None)
        elif screen_data.get("state") == "sharing" and screen_data.get("jpeg"):
            if not st.session_state.live_sharing:
                st.session_state.live_counts = Counter()
                st.session_state.live_current_counts = Counter()
                st.session_state.live_ids = set()
                st.session_state.live_confidences = []
                st.session_state.live_alerts = []
                st.session_state.live_frames = 0
                st.session_state.live_analyzer = IncidentAnalyzer(fps=4, stationary_seconds=4.0)
                st.session_state.pop("live_frame_jpeg", None)
            st.session_state.live_sharing = True
            try:
                raw = base64.b64decode(screen_data["jpeg"])
                frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
                if frame is not None:
                    if "live_detector" not in st.session_state:
                        with st.spinner("Loading the vehicle model for live review…"):
                            st.session_state.live_detector = VehicleDetector()
                    detector = st.session_state.live_detector
                    annotated, observations, frame_counts, confidences = detector.track_frame(frame)
                    st.session_state.live_frames += 1
                    st.session_state.live_counts.update(frame_counts)
                    st.session_state.live_current_counts = Counter(frame_counts)
                    st.session_state.live_confidences.extend(confidences)
                    st.session_state.live_ids.update(o["track_id"] for o in observations if o["track_id"] is not None)
                    sample_time = float(screen_data.get("timestamp_seconds", st.session_state.live_frames / 4))
                    st.session_state.live_analyzer.update(st.session_state.live_frames, observations, timestamp_seconds=sample_time)
                    cv2.putText(annotated, "AEROGUARD · HUMAN REVIEW", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, .65, (240, 247, 252), 2, cv2.LINE_AA)
                    ok, encoded = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 82])
                    if ok:
                        st.session_state.live_frame_jpeg = encoded.tobytes()
                    new_alerts = st.session_state.live_analyzer.alerts[len(st.session_state.live_alerts):]
                    for alert in new_alerts:
                        evidence_path = OUTPUTS / f"live_review_track_{alert['track_id']}_{st.session_state.live_frames}.jpg"
                        cv2.imwrite(str(evidence_path), annotated)
                        alert["evidence_path"] = str(evidence_path)
                        alert["evidence"] += f" A review frame was saved as {evidence_path.name}."
                    st.session_state.live_alerts = list(st.session_state.live_analyzer.alerts)
                    st.session_state.live_error = None
            except Exception as exc:
                st.session_state.live_error = str(exc)

if st.session_state.get("live_error"):
    st.error(f"Live analysis stopped: {st.session_state.live_error}")
    st.caption("If macOS asks for screen recording access, allow it for the browser and try sharing the video window again.")
elif st.session_state.get("live_sharing"):
    st.success("Live video connected · local screening is running")
else:
    st.caption("Waiting for you to select and share the window containing the mirrored phone video.")

if st.session_state.get("live_frame_jpeg"):
    st.image(st.session_state.live_frame_jpeg, caption="Latest sampled frame with vehicle detections and tracking IDs", use_container_width=True)
    cols = st.columns(5)
    cols[0].metric("VEHICLES IN VIEW", sum(st.session_state.live_current_counts.values()))
    cols[1].metric("UNIQUE TRACKS", len(st.session_state.live_ids))
    cols[2].metric("SAMPLED DETECTIONS", sum(st.session_state.live_counts.values()))
    mean_conf = sum(st.session_state.live_confidences) / len(st.session_state.live_confidences) if st.session_state.live_confidences else 0
    cols[3].metric("AVG. CONFIDENCE", f"{mean_conf:.0%}")
    cols[4].metric("POTENTIAL FLAGS", len(st.session_state.live_alerts))
    st.caption("Counts update with each sampled frame. Detection observations are cumulative for this sharing session.")
    latest_count = sum(st.session_state.live_current_counts.values())
    if latest_count == 0:
        st.info("The shared feed is reaching AeroGuard, but no vehicles were found in the latest frame. Keep the road large and clear in the shared window.")
    else:
        st.success(f"Live detection active · {latest_count} vehicles in the latest frame")
    count_cols = st.columns(5)
    type_labels = (("Cars", "car"), ("Trucks", "truck"), ("Buses", "bus"), ("Vans", "van"), ("Two-wheelers", "two_wheeler"))
    for col, (label, kind) in zip(count_cols, type_labels):
        col.metric(f"{label} in view", st.session_state.live_current_counts.get(kind, 0))
    st.markdown("### Possible incident cues")
    render_alerts(st.session_state.live_alerts, "No possible incident cues flagged in this session so far. This does not confirm that the road is clear.")
    st.caption("Screening cues include a vehicle staying still, a sharp movement drop, or overlapping vehicle tracks after a stop. These are review prompts, not confirmed accidents, and the model may still miss vehicles or events.")
    with st.expander("How to review a flag"):
        st.markdown("Check the shared video around the flagged moment. Look at the nearby traffic and road context, since a stopped vehicle may simply be waiting, parked, or stopped at a signal. AeroGuard does not decide whether a crash occurred or direct drone movement.")
else:
    st.markdown("<div class='empty-state'><div class='empty-icon'>⌁</div><b>No shared video yet</b><p>Use the Share video window control above. In the macOS sharing picker, select the app window that shows your phone’s drone feed.</p></div>", unsafe_allow_html=True)

st.markdown("---")
st.markdown("## Analyze a recorded clip")
st.caption("Upload an MP4 or MOV for aerial vehicle detection. Recorded clips are screened at about 8 frames per second to finish sooner; very brief events between samples can be missed.")
uploaded = st.file_uploader("Select road footage", type=["mp4", "mov"], help="Upload a recorded MP4 or MOV video. Processing runs locally.")
if uploaded:
    suffix = Path(uploaded.name).suffix.lower()
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(uploaded.getbuffer())
            temp_path = Path(tmp.name)
        info = validate_video(temp_path)
        st.success(f"Ready for analysis · {info['width']}×{info['height']} · {info['fps']:.1f} FPS · {info['frames']} frames")
        left, right = st.columns(2)
        with left:
            st.markdown("#### Source footage")
            st.video(uploaded)
        with right:
            st.markdown("#### Annotated output")
            if "result" in st.session_state and st.session_state.get("source_name") == uploaded.name:
                out = st.session_state.result["output_path"]
                if Path(out).exists():
                    st.video(out)
            else:
                st.markdown("<div class='video-placeholder'>ANNOTATED PLAYBACK<br><span>Run analysis to generate review footage</span></div>", unsafe_allow_html=True)
        if st.button("▶  Analyze footage", type="primary", use_container_width=True):
            progress = st.progress(0, text="Initializing aerial vehicle model…")
            status = st.empty()
            output_path = OUTPUTS / f"{Path(uploaded.name).stem}_annotated.mp4"
            try:
                detector = VehicleDetector()
                result = detector.process_video(temp_path, output_path, progress_callback=lambda pct, msg: (progress.progress(pct, text=msg), status.caption(msg)))
                st.session_state.result = result
                st.session_state.source_name = uploaded.name
                progress.progress(100, text="Analysis complete")
                st.rerun()
            except Exception as exc:
                st.error(f"Analysis could not be completed: {exc}")
                st.caption("Check that the uploaded video is readable and the model dependencies are installed.")
    except ValueError as exc:
        st.error(str(exc))
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)

if "result" in st.session_state:
    result = st.session_state.result
    st.markdown("## Analysis overview")
    render_summary(result)
    st.markdown("## Possible incident cues")
    render_alerts(result.get("incidents", []))
    st.caption("A stationary vehicle flag is a screening signal only. A human reviewer should inspect the clip and surrounding context.")
else:
    st.markdown("## Ready for a mission")
    st.markdown("<div class='empty-state'><div class='empty-icon'>⌁</div><b>No footage analyzed yet</b><p>Upload recorded road footage above to detect, track, and review vehicle activity.</p></div>", unsafe_allow_html=True)
