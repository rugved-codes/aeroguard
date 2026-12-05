"""Reusable AeroGuard dashboard components."""
import html
import streamlit as st


def inject_styles():
    st.markdown("""<style>
    :root{--ink:#f5f5f7;--secondary:#9b9ba3;--red:#ff394f;--red-soft:#ff6878;--line:#292b32;--surface:#111318;--surface2:#17191f;--green:#40d98a;--amber:#ffb35c}
    .stApp{background:#08090c;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","SF Pro Text","Helvetica Neue",sans-serif}
    [data-testid="stHeader"]{background:rgba(8,9,12,.94)}
    [data-testid="stSidebar"]{background:#0d0e12;border-right:1px solid #22242b}
    [data-testid="stSidebar"] .block-container{padding:1.25rem 1.1rem 2rem}
    [data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:.75rem}
    [data-testid="stMain"] .block-container{max-width:1280px;padding:1.5rem 2rem 4rem}
    h1,h2,h3,h4{color:var(--ink)!important;letter-spacing:-.035em!important}
    h1{font-weight:750!important} h2{font-weight:700!important;color:#fff!important}
    h3{font-weight:680!important}
    p,[data-testid="stCaptionContainer"]{color:var(--secondary)}
    .brand-mark{font-size:25px;color:var(--red);line-height:1}.brand-title{letter-spacing:-.035em!important;font-size:19px!important;margin:0;color:#fff!important}.mono{font-size:10px;letter-spacing:.16em;color:var(--red-soft);font-weight:750}
    .side-brand{display:flex;align-items:center;gap:12px;padding:4px 2px 15px;border-bottom:1px solid #24262d}.side-subtitle{font-size:9px;color:#858791;letter-spacing:.13em;font-weight:700;margin-top:3px}.side-status{display:flex;align-items:center;gap:8px;color:#aeb0b8;font-size:9px;font-weight:700;letter-spacing:.11em;padding:8px 0}.side-status-dot{width:7px;height:7px;border-radius:50%;background:#54d89a;box-shadow:0 0 8px #54d89a}.side-note{padding:11px 12px;border:1px solid #282a31;border-radius:11px;background:#121318;color:#a7a8b0;font-size:11px;line-height:1.55}
    .hero{position:relative;overflow:hidden;display:grid;grid-template-columns:minmax(0,1.25fr) minmax(220px,.75fr);align-items:center;gap:10px;min-height:258px;padding:29px 36px;border:1px solid #272930;border-radius:20px;background:radial-gradient(ellipse at 80% 48%,rgba(255,57,79,.09),transparent 34%),linear-gradient(120deg,#111216 0%,#0d0e12 64%,#130d10 100%);margin:0 0 18px;box-shadow:0 10px 34px rgba(0,0,0,.2)}
    .hero-copy{position:relative;z-index:2}.hero-kicker{display:flex;align-items:center;gap:9px;color:#ff6477;font-size:10px;font-weight:750;letter-spacing:.16em}.hero-pulse{width:8px;height:8px;border-radius:50%;background:var(--red);box-shadow:0 0 14px #ff394f;animation:pulse 1.8s ease-in-out infinite}
    .hero-title{font-size:clamp(38px,4.2vw,52px);line-height:1.04;margin:13px 0 12px;max-width:620px;color:#f5f5f7;font-weight:760;letter-spacing:-.045em}.hero-title span{color:var(--red)}.hero p{font-size:14px;line-height:1.6;max-width:540px;margin:0 0 18px;color:#aeb0b8}
    .hero-cta,.hero-cta:link,.hero-cta:visited{display:inline-flex;align-items:center;gap:10px;padding:11px 16px;border:1px solid #ff394f;border-radius:10px;background:#ff394f;color:#fff!important;text-decoration:none!important;font-size:13px;font-weight:730;box-shadow:0 8px 28px rgba(255,57,79,.2);transition:transform .2s,box-shadow .2s}.hero-cta:hover{color:#fff!important;text-decoration:none!important;transform:translateY(-2px);box-shadow:0 12px 32px rgba(255,57,79,.32)}
    .drone-stage{position:relative;display:grid;place-items:center;min-height:190px}.drone-radar{position:absolute;width:min(25vw,225px);aspect-ratio:1;border:1px solid rgba(255,83,103,.12);border-radius:50%;box-shadow:0 0 0 26px rgba(255,83,103,.018)}.drone-radar:before,.drone-radar:after{content:"";position:absolute;inset:18%;border:1px dashed rgba(255,83,103,.14);border-radius:50%}.drone-radar:after{inset:36%}.drone-sweep{position:absolute;inset:0;border-radius:50%;background:conic-gradient(from 0deg,transparent 0 78%,rgba(255,57,79,.14) 90%,transparent 100%);animation:sweep 9s linear infinite}.drone-art{position:relative;z-index:1;width:min(25vw,205px);filter:drop-shadow(0 0 18px rgba(255,57,79,.16));animation:droneFloat 4s ease-in-out infinite}.prop{transform-box:fill-box;transform-origin:center;animation:rotor .22s linear infinite}.drone-signal{animation:signal 1.2s ease-in-out infinite}
    @keyframes pulse{50%{opacity:.38;box-shadow:0 0 4px #ff394f}}@keyframes sweep{to{transform:rotate(360deg)}}@keyframes droneFloat{0%,100%{transform:translateY(0) rotate(-2deg)}50%{transform:translateY(-11px) rotate(2deg)}}@keyframes rotor{to{transform:rotate(360deg)}}@keyframes signal{50%{opacity:.35}}
    .intro-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:10px;margin:0 0 26px}.intro-card{position:relative;overflow:hidden;min-height:94px;padding:13px 16px;border:1px solid #25272e;border-radius:13px;background:#101115}.intro-card:after{display:none}.intro-index{color:#ff6477;font-size:9px;font-weight:800;letter-spacing:.12em}.intro-title{margin:7px 0 4px;color:#f0f0f2;font-size:13px;font-weight:680}.intro-copy{max-width:300px;color:#92949e;font-size:11px;line-height:1.45}
    .section-kicker{color:#ff6878;font-size:9px;font-weight:800;letter-spacing:.15em;text-transform:uppercase}.section-title{display:flex;align-items:center;gap:9px;font-size:25px!important;margin:.2rem 0 .55rem!important}.section-title:before{content:"";width:3px;height:20px;border-radius:4px;background:var(--red)}
    .metric{background:var(--surface);border:1px solid var(--line);border-radius:16px;padding:18px 20px;min-height:112px;box-shadow:0 4px 16px rgba(0,0,0,.18)}.metric-label{font-size:10px;letter-spacing:.12em;color:var(--red-soft);font-weight:760}.metric-value{font-size:29px;font-weight:760;margin-top:9px;color:#fff;letter-spacing:-.04em}.metric-sub{font-size:12px;color:var(--secondary);margin-top:2px}
    .video-placeholder,.empty-state{border:1px dashed #44414a;border-radius:16px;background:var(--surface);color:var(--secondary);text-align:center;padding:38px 18px;min-height:145px}.video-placeholder span,.empty-state p{font-size:13px;color:var(--secondary)}.empty-state{padding:36px}.empty-icon{font-size:27px;color:var(--red);margin-bottom:10px}
    .alert-card{border:1px solid #5b252e;background:linear-gradient(120deg,#211116,#141115);border-radius:14px;padding:15px 17px;margin:10px 0;box-shadow:inset 3px 0 #ff394f}.alert-badge{color:#ff6477;font-size:10px;font-weight:800;letter-spacing:.085em}.alert-body{color:#e1dfe3;margin-top:7px;line-height:1.55}.alert-body small{color:#a9a1a5}
    .step-card{border:1px solid var(--line);border-radius:14px;background:var(--surface);padding:15px 16px;min-height:100px;box-shadow:0 4px 14px rgba(0,0,0,.13)}.step-number{color:var(--red);font-size:10px;font-weight:800;letter-spacing:.12em}.step-copy{color:#ededf0;font-size:13px;margin-top:8px;line-height:1.5}
    .stButton>button{background:#17191f;color:#f4f4f6;border:1px solid #383a42;border-radius:10px;font-weight:650;transition:all .18s}.stButton>button:hover{border-color:var(--red);color:#fff;background:#211317}.stButton>button[kind="primary"]{background:var(--red);border:1px solid var(--red);color:white;border-radius:10px;font-weight:740}.stButton>button[kind="primary"]:hover{background:#e62e43;border-color:#e62e43}
    [data-testid="stMetric"]{background:#111318;border:1px solid var(--line);border-radius:13px;padding:12px 14px;box-shadow:0 4px 14px rgba(0,0,0,.16)}[data-testid="stMetricLabel"]{color:#a6a5ad}[data-testid="stMetricValue"]{color:#fff}
    [data-testid="stAlert"],[data-testid="stAlert"]>div{border-radius:12px!important;background:#171318!important;color:#dedbe0!important;border-color:#38252a!important}[data-testid="stAlert"] svg{fill:#ff6878!important}div[data-testid="stFileUploader"]{background:#111318;border:1px solid var(--line);border-radius:14px;padding:10px}[data-testid="stFileUploaderDropzone"],div[data-testid="stFileUploader"] section{background:#15171c!important;border:1px dashed #363941!important;border-radius:10px!important}[data-testid="stFileUploaderDropzoneInstructions"],[data-testid="stFileUploaderDropzoneInstructions"] span,div[data-testid="stFileUploader"] small{color:#aeb0b8!important}[data-testid="stFileUploaderDropzone"] button{background:#202229!important;border:1px solid #3b3e47!important;color:#f2f2f4!important;border-radius:8px!important}[data-testid="stFileUploaderDropzone"] button:hover{border-color:#ff394f!important;background:#211317!important}
    input,textarea,div[data-baseweb="select"]>div,div[data-baseweb="select"] [role="combobox"]{background:#121419!important;color:#f5f5f7!important;border-color:#383a42!important}div[data-baseweb="select"] svg{fill:#d8d7dc!important}label,[data-testid="stWidgetLabel"]{color:#d0cfd5!important}
    div[data-testid="stExpander"],div[data-testid="stExpander"] details{background:#111216!important;border:1px solid #292b32!important;border-radius:11px!important;box-shadow:none!important;color:#e7e7eb!important}div[data-testid="stExpander"] summary{background:transparent!important;border:0!important;color:#e7e7eb!important}div[data-testid="stExpander"] summary:hover{color:#fff!important}hr{border-color:var(--line)!important}.stProgress>div>div{background:var(--red)}
    [data-testid="stSidebar"] div[data-testid="stExpander"],[data-testid="stSidebar"] div[data-testid="stExpander"] details{background:#111216!important;border:1px solid #292b32!important;border-radius:10px!important}[data-testid="stSidebar"] div[data-testid="stExpander"] summary{font-size:12px!important;font-weight:650!important;padding:10px 12px!important}
    a{color:#ff6477}.stMarkdown code{background:#1a161b;color:#ff8a98}
    @media(max-width:760px){[data-testid="stMain"] .block-container{padding:1rem 1rem 3rem}.hero{grid-template-columns:1fr;padding:24px 22px}.drone-stage{min-height:140px}.drone-art{width:160px}.drone-radar{width:165px}.intro-grid{grid-template-columns:1fr}.intro-card{min-height:80px}.hero-title{font-size:40px}}
    @media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;animation-iteration-count:1!important;scroll-behavior:auto!important;transition:none!important}}
    </style>""", unsafe_allow_html=True)


def render_header():
    st.markdown("""<section class="hero" aria-label="AeroGuard introduction">
      <div class="hero-copy"><div class="hero-kicker"><span class="hero-pulse"></span> AERIAL TRAFFIC INTELLIGENCE · LOCAL REVIEW</div>
      <div class="hero-title" role="heading" aria-level="1">Eyes on the road.<br><span>From above.</span></div>
      <p>AeroGuard tracks vehicles in aerial footage and highlights unusual movement for a person to review. Connect a live window or analyze a recorded clip.</p>
      <a class="hero-cta" href="#live-traffic">Open live monitor <span aria-hidden="true">↘</span></a></div>
      <div class="drone-stage" aria-hidden="true"><div class="drone-radar"><div class="drone-sweep"></div></div>
      <svg class="drone-art" viewBox="0 0 260 220" xmlns="http://www.w3.org/2000/svg">
        <g fill="none" stroke="#ff6477" stroke-width="5" stroke-linecap="round">
          <path d="M130 108 74 58M130 108 186 58M130 108 74 160M130 108 186 160"/>
          <path d="M97 108h-26M163 108h26M130 75v-20M130 141v20" stroke="#9b9ba3" stroke-width="3"/>
        </g>
        <g fill="#111318" stroke="#ff394f" stroke-width="3">
          <circle cx="66" cy="51" r="22"/><circle cx="194" cy="51" r="22"/><circle cx="66" cy="167" r="22"/><circle cx="194" cy="167" r="22"/>
        </g>
        <g class="prop" transform="translate(66 51)" fill="none" stroke="#ff8a98" stroke-width="2.5" stroke-linecap="round"><path d="M-15 0h30"/></g>
        <g class="prop" transform="translate(194 51)" fill="none" stroke="#ff8a98" stroke-width="2.5" stroke-linecap="round"><path d="M-15 0h30"/></g>
        <g class="prop" transform="translate(66 167)" fill="none" stroke="#ff8a98" stroke-width="2.5" stroke-linecap="round"><path d="M-15 0h30"/></g>
        <g class="prop" transform="translate(194 167)" fill="none" stroke="#ff8a98" stroke-width="2.5" stroke-linecap="round"><path d="M-15 0h30"/></g>
        <path d="M130 80 153 108 130 136 107 108Z" fill="#1c1d23" stroke="#ff394f" stroke-width="3"/>
        <circle cx="130" cy="108" r="7" fill="#ff394f"/><circle class="drone-signal" cx="130" cy="108" r="14" fill="none" stroke="#ff6477" stroke-width="1.5"/>
        <path d="M116 137h28" stroke="#a8a8b0" stroke-width="3" stroke-linecap="round"/>
      </svg></div>
      </section>
      <section class="intro-grid" aria-label="How AeroGuard works">
        <div class="intro-card"><div class="intro-index">01 · CONNECT</div><div class="intro-title">Bring in a camera view</div><div class="intro-copy">Share the window with the mirrored phone or drone feed.</div></div>
        <div class="intro-card"><div class="intro-index">02 · TRACK</div><div class="intro-title">See vehicles in motion</div><div class="intro-copy">Aerial object detection draws boxes and keeps track IDs between samples.</div></div>
        <div class="intro-card"><div class="intro-index">03 · REVIEW</div><div class="intro-title">Check collision cues</div><div class="intro-copy">Possible impacts are flagged for a person to verify against the video.</div></div>
      </section>""", unsafe_allow_html=True)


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
        label = {"stationary_vehicle": "POSSIBLE STOPPED VEHICLE", "potential_abrupt_stop": "POSSIBLE ABRUPT STOP", "potential_vehicle_interaction": "POSSIBLE VEHICLE INTERACTION", "potential_collision_cue": "POSSIBLE COLLISION CUE"}.get(alert.get("event_type"), "POTENTIAL SITUATION")
        tracks = f"TRACK #{alert['track_id']}" + (f" + #{alert['other_track_id']}" if alert.get("other_track_id") is not None else "")
        evidence = html.escape(str(alert.get("evidence", "Potential cue detected.")))
        review_note = html.escape(str(alert.get("review_note", "Review the surrounding footage.")))
        st.markdown(f"<div class='alert-card'><div class='alert-badge'>⚠ &nbsp;{label} · {mins:02d}:{secs:02d} · {tracks}</div><div class='alert-body'>{evidence}<br><small>{review_note}</small></div></div>", unsafe_allow_html=True)
