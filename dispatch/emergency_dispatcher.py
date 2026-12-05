from datetime import datetime, timezone
from pathlib import Path
import json
import os
import re
import threading
import time
from xml.sax.saxutils import escape
from dotenv import load_dotenv
from twilio.rest import Client
from utils.video_utils import snapshot

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


class Dispatcher:
    def __init__(self):
        self.last = float("-inf")

    def dispatch(self, event, frame, target="", live=False, speak=True, client_factory=Client):
        now = time.monotonic()
        if now-self.last < 30:
            return None
        photo = snapshot(frame)
        self.last = now
        classes = ", ".join(event["classes"]) or "unconfirmed vehicles"
        message = (f"AeroGuard training exercise. Potential crash in Ridge demo sector A involving {classes}. "
                   "Model signal locked in crash mode. Human verification required.")
        record = dict(event, timestamp=datetime.now(timezone.utc).isoformat(), snapshot=str(photo),
                      message=message, voice="Simulated", sms="Simulated")
        approved = os.getenv("DEMO_EMS_PHONE_NUMBER","").strip()
        target = target.strip() or approved
        sid, token, sender = (os.getenv(k) for k in ("TWILIO_ACCOUNT_SID","TWILIO_AUTH_TOKEN","TWILIO_FROM_NUMBER"))
        if live and sid and token and sender and target==approved and re.fullmatch(r"[+][1-9][0-9]{7,14}",target):
            try:
                client = client_factory(sid,token)
                for channel in ("voice","sms"):
                    try:
                        if channel=="voice":
                            job = client.calls.create(to=target,from_=sender,twiml=f'<Response><Say voice="alice">{escape(message)}</Say></Response>')
                        else:
                            job = client.messages.create(to=target,from_=sender,body=f"{message} {event['reason']} {record['timestamp']}. Severity: {event.get('severity','review')}. Modeled gridlock impact: {event.get('gridlock_scenario_kg',0):.3f} kg CO2.")
                        record[channel] = "Submitted "+job.sid
                    except Exception as exc:
                        record[channel] = "Failed ("+type(exc).__name__+")"
            except Exception as exc:
                record["voice"] = record["sms"] = "Failed ("+type(exc).__name__+")"
        if speak and not record["voice"].startswith("Submitted"):
            def announce():
                try:
                    import pyttsx3
                    engine = pyttsx3.init()
                    engine.say(message)
                    engine.runAndWait()
                except Exception:
                    pass  # The dashboard carries the same announcement.
            threading.Thread(target=announce,daemon=True).start()
        Path(photo).with_suffix(".json").write_text(json.dumps(record,indent=2),encoding="utf8")
        return record
