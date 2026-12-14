# AeroGuard

[![Hack the Ridge 2026 | #1](https://img.shields.io/badge/🏆_Hack_the_Ridge_2026-%231-EAB308?style=flat-square&logo=devpost&logoColor=EAB308&labelColor=111613)](https://devpost.com/software/aeroguard-6clr4u)


**Aerial traffic intelligence for human review.** AeroGuard is a local-first demo dashboard that can analyze a phone video stream mirrored in a Mac app window or process a recorded road video. It tracks vehicles and screens for potential situations that may merit a closer look.

> AeroGuard produces screening signals, not confirmed accident findings. Every alert requires human verification.

## Problem

Reviewing long aerial road videos takes time. Vehicle detection and tracking can help reviewers find relevant activity and focus attention on segments that appear unusual.

## Our solution

AeroGuard samples a shared Mac window containing the mirrored phone feed, or processes an uploaded MP4 or MOV clip. An aerial-trained YOLO model detects vehicles and ByteTrack maintains IDs between samples or frames. AeroGuard flags unusual movement patterns as prompts for human review.

## How it works

1. Show the phone’s drone video in a Mac/Windows app window.
2. In AeroGuard, choose **Share video window** and select the app window showing the phone feed. Allow macOS screen recording if prompted.
3. AeroGuard samples the shared window locally at up to four frames per second. The aerial model detects cars, trucks, buses, vans, and combined bicycle/motorcycle objects; ByteTrack maintains IDs between samples.
4. The dashboard shows the latest annotated image, vehicles in the current sample, session counts, confidence summary, and potential stationary-vehicle, abrupt-stop, or close-interaction flags. Review evidence images are saved under `outputs/`.
5. A human reviewer checks the flagged moment and surrounding context before drawing conclusions.

For recorded analysis, upload an MP4 or MOV and choose **Analyze footage**.

## Features

- Vehicle bounding boxes, class labels, confidence scores, and tracking IDs.
- Counts by vehicle class and unique track IDs.
- Potential stationary-vehicle screening with timestamp and evidence description.
- Potential abrupt-stop cues based on tracked image movement, shown as review prompts.
- Potential close-interaction cues when tracked vehicle boxes overlap as a vehicle shows an abrupt-stop signal.
- MP4 and MOV upload, progress updates, and saved annotated MP4 output.
- Local recorded-footage workflow; no live drone connection required.
- Live screen sharing of a selected app window for a phone-mirrored video feed.
- On-screen human review guidance and saved still evidence for potential flags.
- Apple-inspired light dashboard with clear review language.

## Technology

Python · Streamlit · Ultralytics YOLO · ByteTrack · OpenCV · Pandas · Plotly

## Architecture

```text
app.py                    Streamlit UI and processing workflow
dashboard/screen_share/   Browser screen-sharing control
detection/vehicle_detector.py  YOLO inference, ByteTrack, annotation, summary
detection/incident_analyzer.py Stationary-vehicle screening signals
detection/vehicle_tracker.py   Tracker configuration helper
dashboard/components.py    Styling and reusable dashboard views
utils/video_utils.py       Upload validation and video metadata
outputs/                   Generated annotated MP4 files (git-ignored)
```

## Installation

Python 3.10 or newer is recommended. In a terminal, from this project folder:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Download the aerial model once (about 5.5 MB) from its pinned Hugging Face revision:

```bash
mkdir -p models
curl -fL 'https://huggingface.co/pavanyadava07/aeroedge-yolo11n/resolve/675ea1554514faa40f37756292ef9793b79edcae/aeroedge_yolo11n.pt' -o models/aeroedge_yolo11n.pt
echo 'a08fe5d3397265a85bab88bde2e8d6321764b9aecb0648b37c4f463d6535678b  models/aeroedge_yolo11n.pt' | shasum -a 256 -c -
```

The model weights are excluded from Git. The app samples uploaded recordings at about eight frames per second to reduce processing time; short events between samples may be missed. Live sharing asks you to choose a window and may require granting Screen Recording access to your browser in macOS Privacy & Security settings.

The project source has an MIT license. The selected model weights have separate AGPL and dataset license conditions described on the [model card](https://huggingface.co/pavanyadava07/aeroedge-yolo11n); those terms do not become MIT-licensed just because they are used by this app.

## Launch

```bash
streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) to open in your browser.

## Demo workflow

1. Launch AeroGuard and open the phone’s mirrored video in a Mac app window.
2. Select **Share video window**, choose the app window showing the feed, and approve screen sharing.
3. Review the annotated frames, tracking IDs, and vehicle statistics.
4. Inspect any potential situation flags and saved evidence images.
5. Check the surrounding live footage and context before deciding what to do.

AeroGuard does not operate the drone or determine that a collision happened. Use the alerts as prompts for human review. Screen sharing stops when you select **Stop sharing** or close the selected stream.

## Limitations and future improvements

- Stationary, abrupt-stop, and close-interaction screening can flag ordinary traffic and can miss incidents; none confirms a collision.
- Aerial angle, occlusion, lighting, video movement, frame rate, and model limitations affect detections.
- Vehicle counts by type are frame-level observations; unique track count depends on tracker continuity.
- Live mode aims for four samples per second; recorded mode uses about eight. Both can miss events between samples. Motion and box-overlap cues do not confirm collisions. Reliable accident recognition would need a validated model trained and checked on representative overhead crash footage.
- The aerial vehicle model detects a combined bicycle/motorcycle class; it cannot distinguish those two types.
- Stationary screening uses image position and does not compensate for a moving camera or phone feed.
- The current MVP does not connect to or control a drone. It analyzes only the Mac window you choose to share.
- Future work could add camera-motion compensation, configurable road regions, event clip export, review notes, and evaluation on a carefully labeled dataset.

## Screenshots and demo

- Screenshots: _Add screenshots here._
- Demo video: https://www.youtube.com/watch?v=wI2W8-XvqP8

## License

MIT. See [LICENSE](LICENSE).

## Arduino tabletop signal

The UNO sketch in arduino/aeroguard_signal/aeroguard_signal.ino uses 115200 baud. Green, yellow and red LEDs connect through separate 220 ohm resistors to D8, D9 and D10 respectively, with each cathode connected to GND. Connect the piezo positive lead to D11 and the other lead to GND. In Arduino IDE select Arduino Uno and its USB port, upload the sketch, and close Serial Monitor. Select the same port under Intersection signal and click Connect. Test LEDs cycles green, yellow and red. Reset alarm returns the signal to red.

The app extends green for queued traffic and uses three seconds of yellow. A possible vehicle interaction or the Simulate crash button (C) activates the board alarm and saves evidence. Standalone stationary flags still require review. Voice and SMS default to a simulation with local speech. To enable a training call, copy .env.example to .env, enter your Twilio settings and consenting demo phone, restart the app, and enable demo phone dispatch.

The roadway zone controls which vehicle centers enter the queue and idling estimates. The aerial model groups two-wheelers together and reports vans separately. Emissions use motorcycle rates for two-wheelers and car rates for vans. Savings compare two simulated queues with the same arrivals and a one-vehicle-per-second discharge rate. The fixed baseline uses 30 seconds red and 30 seconds green. The 18-minute incident scenario is shown separately.

### Demo timing

Start with live traffic (0:00), show tracked vehicles and the queue (0:30), explain the changing light and estimated idling (1:15), trigger and reset a demo incident (2:00), then show the municipal projection (2:45) and close (3:20).
