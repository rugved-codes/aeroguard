"""Reusable AeroGuard dashboard components."""
import html
import streamlit as st


def inject_styles():
    st.markdown("""<style>
    :root{--ink:#1d1d1f;--secondary:#6e6e73;--blue:#007aff;--line:#e5e5ea;--surface:#fff;--soft:#f5f5f7;--green:#248a3d;--amber:#9a6700}
    .stApp{background:#f5f5f7;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text","Helvetica Neue",sans-serif}
    [data-testid="stHeader"]{background:rgba(245,245,247,.88)}
    [data-testid="stSidebar"]{background:#fbfbfd;border-right:1px solid var(--line)}
    [data-testid="stSidebar"] .block-container{padding-top:2rem}
    h1,h2,h3,h4{color:var(--ink)!important;letter-spacing:-.035em!important}
    h1{font-weight:700!important} h2{font-weight:650!important}
    p,[data-testid="stCaptionContainer"]{color:var(--secondary)}
    .brand-mark{font-size:27px;color:var(--blue)}.brand-title{letter-spacing:-.04em!important;font-size:21px!important;margin:0}.mono{font-size:11px;letter-spacing:.08em;color:var(--secondary);font-weight:650}
    .hero{padding:8px 0 22px;border-bottom:1px solid var(--line);margin-bottom:22px}.hero h1{font-size:36px;margin:8px 0 5px}.hero p{font-size:15px;margin:0;color:var(--secondary)}
    .metric{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px 20px;min-height:112px;box-shadow:0 2px 8px rgba(0,0,0,.035)}.metric-label{font-size:11px;letter-spacing:.07em;color:var(--secondary);font-weight:650}.metric-value{font-size:29px;font-weight:700;margin-top:9px;color:var(--ink);letter-spacing:-.04em}.metric-sub{font-size:12px;color:var(--secondary);margin-top:2px}
    .video-placeholder,.empty-state{border:1px dashed #c7c7cc;border-radius:16px;background:var(--surface);color:var(--secondary);text-align:center;padding:38px 18px;min-height:145px}.video-placeholder span,.empty-state p{font-size:13px;color:var(--secondary)}.empty-state{padding:36px}.empty-icon{font-size:27px;color:var(--blue);margin-bottom:10px}
    .alert-card{border:1px solid #f0d799;background:#fffaf0;border-radius:14px;padding:15px 17px;margin:10px 0}.alert-badge{color:var(--amber);font-size:11px;font-weight:700;letter-spacing:.055em}.alert-body{color:#3a3425;margin-top:7px;line-height:1.55}.alert-body small{color:#786d57}
    .step-card{border:1px solid var(--line);border-radius:14px;background:var(--surface);padding:15px 16px;min-height:100px;box-shadow:0 2px 8px rgba(0,0,0,.025)}.step-number{color:var(--blue);font-size:11px;font-weight:700;letter-spacing:.08em}.step-copy{color:var(--ink);font-size:13px;margin-top:8px;line-height:1.5}
    .stButton>button[kind="primary"]{background:var(--blue);border:1px solid var(--blue);border-radius:10px;font-weight:650}.stButton>button[kind="primary"]:hover{background:#0066d6;border-color:#0066d6}
    [data-testid="stMetric"]{background:#fff;border:1px solid var(--line);border-radius:13px;padding:12px 14px;box-shadow:0 2px 8px rgba(0,0,0,.025)}
    [data-testid="stAlert"]{border-radius:12px} div[data-testid="stFileUploader"]{background:#fff;border:1px solid var(--line);border-radius:14px;padding:10px}
    hr{border-color:var(--line)!important} .stProgress>div>div{background:var(--blue)}
    </style>""", unsafe_allow_html=True)


def render_header():
    st.markdown("<div class='hero'><div class='mono'>AEROGUARD &nbsp;·&nbsp; TRAFFIC MONITOR</div><h1>See the bigger picture.</h1><p>Vehicle tracking and potential incident cues from your mirrored drone feed.</p></div>", unsafe_allow_html=True)


def render_summary(result):
    counts = result.get("vehicle_counts", {})
    items = [("UNIQUE TRACKS", result.get("unique_vehicles", 0), "vehicles assigned a tracking ID"), ("OBSERVATIONS", result.get("total_detections", 0), "vehicle observations across frames"), ("AVG. CONFIDENCE", f"{result.get('avg_confidence', 0):.0%}", "model confidence, on average"), ("VIDEO LENGTH", f"{result.get('duration_seconds', 0):.1f}s", f"{result.get('frames_processed', 0):,} frames processed")]
    cols = st.columns(4)
    for col, (label, value, sub) in zip(cols, items):
        col.markdown(f"<div class='metric'><div class='metric-label'>{label}</div><div class='metric-value'>{value}</div><div class='metric-sub'>{sub}</div></div>", unsafe_allow_html=True)
    st.markdown("#### Vehicle detections by type")
    cols = st.columns(5)
    type_labels = (("Cars", "car"), ("Trucks", "truck"), ("Buses", "bus"), ("Vans", "van"), ("Two-wheelers", "two_wheeler"))
    for col, (label, kind) in zip(cols, type_labels):
        col.metric(label, counts.get(kind, 0))


def render_alerts(alerts, empty_message="No potential situations were flagged in this clip."):
    if not alerts:
        st.success(empty_message)
        return
    for alert in alerts:
        mins, secs = divmod(int(alert["timestamp_seconds"]), 60)
        label = {"stationary_vehicle": "POTENTIAL STATIONARY VEHICLE", "potential_abrupt_stop": "POTENTIAL ABRUPT STOP", "potential_vehicle_interaction": "POTENTIAL VEHICLE INTERACTION"}.get(alert.get("event_type"), "POTENTIAL SITUATION")
        tracks = f"TRACK #{alert['track_id']}" + (f" + #{alert['other_track_id']}" if alert.get("other_track_id") is not None else "")
        evidence = html.escape(str(alert.get("evidence", "Potential cue detected.")))
        review_note = html.escape(str(alert.get("review_note", "Review the surrounding footage.")))
        st.markdown(f"<div class='alert-card'><div class='alert-badge'>⚠ &nbsp;{label} · {mins:02d}:{secs:02d} · {tracks}</div><div class='alert-body'>{evidence}<br><small>{review_note}</small></div></div>", unsafe_allow_html=True)
