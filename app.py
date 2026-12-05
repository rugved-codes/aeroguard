"""AeroGuard Streamlit dashboard."""
from pathlib import Path
import sys
import time
import json
from uuid import uuid4
from hardware.arduino_controller import Controller
from detection.traffic_run import TrafficRun
from dispatch.emergency_dispatcher import Dispatcher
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
state = st.session_state
if "board" not in state:
    state.board = Controller()
    state.traffic = TrafficRun()
    state.dispatcher = Dispatcher()
board = state.board
with st.sidebar:
    st.markdown("<div class='side-brand'><span class='brand-mark'>✦</span><div><div class='brand-title'>AeroGuard</div><div class='side-subtitle'>TRAFFIC MONITOR</div></div></div>", unsafe_allow_html=True)
    st.markdown("<div class='side-status'><span class='side-status-dot'></span> LOCAL ANALYSIS · READY</div>", unsafe_allow_html=True)
    st.markdown("<div class='side-note'>Possible traffic cues are review prompts. Check the source video before drawing conclusions.</div>", unsafe_allow_html=True)
    with st.expander("Camera settings", expanded=False):
        threshold = st.number_input("Motion threshold (px/s)",1,100,18)
        st.caption("Optional roadway filter")
        roadway = (st.slider("Horizontal range (%)",0,100,(0,100)),st.slider("Vertical range (%)",0,100,(0,100)))
    with st.expander("Intersection hardware", expanded=False):
        ports = board.ports()
        port = st.selectbox("Serial port", ["Virtual hardware"] + ports)
        if st.button("Disconnect" if board.port else "Connect", disabled=not board.port and port=="Virtual hardware", use_container_width=True):
            try:
                if board.port:
                    board.disconnect()
                else:
                    board.connect(port)
                st.rerun()
            except OSError as exc:
                st.error(str(exc))
        if st.button("Test LEDs", disabled=state.traffic.alarm, use_container_width=True):
            for cmd in "GYR":
                board.send(cmd,state.traffic.em.elapsed)
                time.sleep(.3)
    with st.expander("Demo tools", expanded=False):
        live_calls = st.checkbox("Send demo call and text",value=False,help="Off by default. Uses the demo contact configured for this app.")
        if st.button("Simulate crash (C)", key="demo_crash", disabled=state.traffic.frame is None or state.traffic.alarm, use_container_width=True):
            state.traffic.trigger(board,state.dispatcher,live_calls,"Manual demo trigger")
        if st.button("Reset alarm", use_container_width=True):
            state.traffic.alarm = False
            board.send("N",state.traffic.em.elapsed)
    components.html("""<script>
    const host=window.parent, doc=host.document;
    function trigger(e) {
        if(e.repeat || e.ctrlKey || e.altKey || e.metaKey || e.shiftKey ||
           e.key.toLowerCase()!=="c" || e.target.closest("input,textarea,select,[contenteditable=true]")) return;
        const button=doc.querySelector(".st-key-demo_crash button");
        if(button){ e.preventDefault(); button.click(); }
    }
    if(host.aeroCrashKey) doc.removeEventListener("keydown",host.aeroCrashKey,true);
    host.aeroCrashKey=trigger;
    doc.addEventListener("keydown",trigger,true);
    window.addEventListener("pagehide",()=>doc.removeEventListener("keydown",trigger,true));
    </script>""",height=0)

def show_signal():
    run = state.traffic
    signal = {"G":"🟢 Green","Y":"🟡 Yellow","R":"🔴 Red","C":"🔴 Emergency strobe · buzzer on"}[board.state]
    st.write(signal, " · ",board.port.port if board.port else "Virtual hardware")
    if board.error:
        st.caption(board.error)
    st.caption(f"{run.level} congestion · {run.em.emitted:.4f} kg idle CO₂ · {run.em.carbon:.4f} kg modeled CO₂ saved")
    with st.expander("Municipal savings"):
        n = st.slider("Intersections",10,500,50)
        tons,liters,dollars = run.em.roi(n)
        st.write(f"{run.em.seconds:.1f} idle seconds saved · {run.em.fuel:.4f} L saved in this run")
        st.write(f"Annual projection: {tons:,.2f} tonnes CO₂ · {liters:,.0f} L · CAD {dollars:,.0f}")
        st.caption("Assumes eight comparable hours daily and CAD 1.60/L. Baseline alternates 30 seconds red and 30 seconds green.")
        st.caption(f"Separate 18-minute clearance scenario: {run.em.avoided_carbon:.3f} kg CO₂ and {run.em.avoided_fuel:.3f} L.")
    with st.expander("Incident evidence"):
        records = sorted(OUTPUTS.glob("crash_*.json"),reverse=True)
        if records:
            selected = st.selectbox("Incident", records, format_func=lambda path:path.stem)
            try:
                record = json.loads(selected.read_text(encoding="utf8"))
                st.write(record["timestamp"], record["reason"])
                st.caption(f"Voice: {record['voice']} | SMS: {record['sms']}")
                st.image(str(selected.with_suffix(".jpg")),width=360)
            except (ValueError, OSError, KeyError):
                st.caption("Evidence unavailable.")
        else:
            st.caption("No dispatches recorded.")
    if run.report:
        st.write(run.report["reason"],run.report["timestamp"])
        st.caption(f"Voice · {run.report['voice']}   SMS · {run.report['sms']}")
        st.image(run.report["snapshot"], width=320)

render_header()
st.markdown("<div id='live-traffic'></div><div class='section-kicker'>MONITOR</div><h2 class='section-title'>Live traffic</h2>", unsafe_allow_html=True)
st.caption("Share the window showing your mirrored camera feed. AeroGuard analyzes sampled frames on this Mac and draws vehicle tracks for review.")
native = sys.platform == "win32" and st.radio("Live source", ["scrcpy window", "Browser window share"], horizontal=True) == "scrcpy window"
running = native and st.toggle("Show live scrcpy feed", value=True, key="scrcpy_enabled")

@st.fragment(run_every=0.1 if running else None)
def live_panel():
    signal_slot = st.container()
    with signal_slot:
        show_signal()
    if running:
        from detection.scrcpy_capture import sample_window
        try:
            screen_data = sample_window()
        except Exception as exc:
            if state.get("live_sharing") and not state.traffic.alarm:
                board.send("R", state.traffic.em.elapsed)
            st.session_state.live_sharing = False
            st.warning(str(exc))
            return
    elif native:
        if state.get("live_sharing") and not state.traffic.alarm:
            board.send("R", state.traffic.em.elapsed)
        st.session_state.live_sharing = False
        st.caption("Live scrcpy feed paused.")
        return
    else:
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
        st.session_state.live_analyzer = IncidentAnalyzer(fps=10, stationary_seconds=4.0)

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
                if not state.traffic.alarm:
                    board.send("R", state.traffic.em.elapsed)
                st.session_state.live_sharing = False
                st.session_state.pop("live_frame_jpeg", None)
            elif screen_data.get("state") == "sharing" and ("frame" in screen_data or screen_data.get("jpeg")):
                if not st.session_state.live_sharing:
                    previous = state.traffic
                    state.traffic = TrafficRun()
                    if previous.alarm:
                        state.traffic.alarm = True
                        state.traffic.report = previous.report
                    else:
                        board.send("N", 0)
                    st.session_state.pop("live_detector", None)
                    st.session_state.live_counts = Counter()
                    st.session_state.live_current_counts = Counter()
                    st.session_state.live_ids = set()
                    st.session_state.live_confidences = []
                    st.session_state.live_alerts = []
                    st.session_state.live_frames = 0
                    state.pop("live_time_origin", None)
                    st.session_state.live_analyzer = IncidentAnalyzer(fps=10, stationary_seconds=4.0)
                    st.session_state.pop("live_frame_jpeg", None)
                st.session_state.live_sharing = True
                try:
                    frame = screen_data.get("frame")
                    if frame is None:
                        raw = base64.b64decode(screen_data["jpeg"])
                        frame = cv2.imdecode(np.frombuffer(raw, dtype=np.uint8), cv2.IMREAD_COLOR)
                    if frame is not None:
                        if "live_detector" not in st.session_state:
                            with st.spinner("Loading the vehicle model for live review…"):
                                st.session_state.live_detector = VehicleDetector(inference_size=640)
                        detector = st.session_state.live_detector
                        annotated, observations, frame_counts, confidences = detector.track_frame(frame)
                        st.session_state.live_frames += 1
                        st.session_state.live_counts.update(frame_counts)
                        st.session_state.live_current_counts = Counter(frame_counts)
                        st.session_state.live_confidences.extend(confidences)
                        st.session_state.live_ids.update(o["track_id"] for o in observations if o["track_id"] is not None)
                        sample_time = float(screen_data.get("timestamp_seconds", st.session_state.live_frames / 10))
                        state.setdefault("live_time_origin", sample_time)
                        st.session_state.live_analyzer.update(st.session_state.live_frames, observations, timestamp_seconds=sample_time - state.live_time_origin)
                        new_events = st.session_state.live_analyzer.alerts[len(st.session_state.live_alerts):]
                        state.traffic.update(annotated, observations, sample_time, new_events, board, state.dispatcher, live_calls, threshold, roadway)
                        cv2.putText(annotated, "AEROGUARD · HUMAN REVIEW", (14, 28), cv2.FONT_HERSHEY_SIMPLEX, .65, (240, 247, 252), 2, cv2.LINE_AA)
                        ok, encoded = cv2.imencode(".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, 82])
                        if ok:
                            st.session_state.live_frame_jpeg = encoded.tobytes()
                        new_alerts = st.session_state.live_analyzer.alerts[len(st.session_state.live_alerts):]
                        for alert in new_alerts:
                            evidence_path = OUTPUTS / f"live_review_track_{alert['track_id']}_{uuid4().hex}.jpg"
                            cv2.imwrite(str(evidence_path), annotated)
                            alert["evidence_path"] = str(evidence_path)
                            alert["evidence"] += f" A review frame was saved as {evidence_path.name}."
                        st.session_state.live_alerts = list(st.session_state.live_analyzer.alerts)
                        st.session_state.live_error = None
                except Exception as exc:
                    st.session_state.live_error = str(exc)

    if st.session_state.get("live_error"):
        st.error(f"Live analysis stopped: {st.session_state.live_error}")
        st.caption("If scrcpy closes, reopen the mirror and restart the live feed.")
    elif st.session_state.get("live_sharing"):
        st.success("Live video connected · local screening is running")
    else:
        st.caption("Waiting for you to select and share the window containing the mirrored phone video.")

    if st.session_state.get("live_frame_jpeg"):
        st.image(st.session_state.live_frame_jpeg, caption="Latest sampled frame with vehicle detections and tracking IDs", width="stretch")
        cols = st.columns(5)
        cols[0].metric("VEHICLES IN VIEW", sum(st.session_state.live_current_counts.values()))
        cols[1].metric("UNIQUE TRACKS", len(st.session_state.live_ids))
        cols[2].metric("SAMPLED DETECTIONS", sum(st.session_state.live_counts.values()))
        mean_conf = sum(st.session_state.live_confidences) / len(st.session_state.live_confidences) if st.session_state.live_confidences else 0
        cols[3].metric("AVG. CONFIDENCE", f"{mean_conf:.0%}")
        collision_cues = sum(a.get("event_type") == "potential_collision_cue" for a in st.session_state.live_alerts)
        cols[4].metric("COLLISION CUES", collision_cues, help="Possible collision cues for human review; these do not confirm an accident.")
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
        st.markdown("<div class='section-kicker'>FOR HUMAN REVIEW</div><h3 class='section-title'>Possible incident cues</h3>", unsafe_allow_html=True)
        render_alerts(st.session_state.live_alerts, "No possible incident cues flagged in this session so far. This does not confirm that the road is clear.")
        st.caption("Collision cues require tracks moving closer, close contact, and a recent abrupt-stop signal. This is a visual heuristic, not a confirmed accident detector; ordinary traffic, perspective, occlusion, or tracking jitter can cause misses or false flags.")
        with st.expander("How to review a flag"):
            st.markdown("Check the shared video around the flagged moment. Look at the nearby traffic and road context, since a stopped vehicle may simply be waiting, parked, or stopped at a signal. AeroGuard does not decide whether a crash occurred or direct drone movement.")
    else:
        st.markdown("<div class='empty-state'><div class='empty-icon'>⌁</div><b>No shared video yet</b><p>Use the Share video window control above. In the macOS sharing picker, select the app window that shows your phone’s drone feed.</p></div>", unsafe_allow_html=True)


live_panel()

st.markdown("---")
st.markdown("<div class='section-kicker'>REPLAY</div><h2 class='section-title'>Analyze a recorded clip</h2>", unsafe_allow_html=True)
st.caption("Upload an MP4 or MOV for aerial vehicle detection. Recorded clips are screened at about 8 frames per second to finish sooner; very brief events between samples can be missed.")
uploaded = st.file_uploader("Select road footage", type=["mp4", "mov"], help="Upload a recorded MP4 or MOV video. Processing runs locally.")
if uploaded:
    upload_id = uploaded.file_id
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
            if "result" in st.session_state and state.get("source_id") == upload_id:
                out = st.session_state.result["output_path"]
                if Path(out).exists():
                    st.video(out)
            else:
                st.markdown("<div class='video-placeholder'>ANNOTATED PLAYBACK<br><span>Run analysis to generate review footage</span></div>", unsafe_allow_html=True)
        def pause_live_capture():
            if native:
                state.scrcpy_enabled = False

        if st.button("▶  Analyze footage", type="primary", width="stretch", on_click=pause_live_capture,
                     disabled=state.traffic.alarm or (not native and state.get("live_sharing", False))):
            progress = st.progress(0, text="Initializing aerial vehicle model…")
            status = st.empty()
            output_path = OUTPUTS / f"{Path(uploaded.name).stem}_{uuid4().hex[:10]}_annotated.mp4"
            try:
                detector = VehicleDetector()
                state.traffic = TrafficRun()
                board.send("N",0)
                def process_sample(frame, observations, t, alerts):
                    state.traffic.update(frame,observations,t,alerts,board,state.dispatcher,live_calls,threshold,roadway)
                result = detector.process_video(temp_path, output_path, sample_callback=process_sample, progress_callback=lambda pct, msg: (progress.progress(pct, text=msg), status.caption(msg)))
                st.session_state.result = result
                state.source_id = upload_id
                if not state.traffic.alarm:
                    board.send("R", state.traffic.em.elapsed)
                progress.progress(100, text="Analysis complete")
                st.rerun()
            except Exception as exc:
                if not state.traffic.alarm:
                    board.send("R", state.traffic.em.elapsed)
                st.error(f"Analysis could not be completed: {exc}")
                st.caption("Check that the uploaded video is readable and the model dependencies are installed.")
    except ValueError as exc:
        st.error(str(exc))
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)

if uploaded and state.get("source_id") == upload_id and "result" in state:
    result = st.session_state.result
    st.markdown("<div class='section-kicker'>SESSION RESULTS</div><h2 class='section-title'>Analysis overview</h2>", unsafe_allow_html=True)
    render_summary(result)
    st.markdown("<div class='section-kicker'>FOR HUMAN REVIEW</div><h3 class='section-title'>Possible incident cues</h3>", unsafe_allow_html=True)
    render_alerts(result.get("incidents", []))
    st.caption("A stationary vehicle flag is a screening signal only. A human reviewer should inspect the clip and surrounding context.")
else:
    st.markdown("## Ready for a mission")
    st.markdown("<div class='empty-state'><div class='empty-icon'>⌁</div><b>No footage analyzed yet</b><p>Upload recorded road footage above to detect, track, and review vehicle activity.</p></div>", unsafe_allow_html=True)
