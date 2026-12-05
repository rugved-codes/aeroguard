from math import hypot
from types import SimpleNamespace

import cv2
from detection.emissions_calculator import Emissions, RATES


class TrafficRun:
    def __init__(self):
        self.em = Emissions()
        self.history = {}
        self.last = None
        self.level = "LOW"
        self.alarm = False
        self.rows = []
        self.frame = None
        self.report = None

    def update(self, frame, observations, t, alerts, board, dispatcher, live, threshold, roadway=((0,100),(0,100))):
        dt = 0 if self.last is None else max(0, t-self.last)
        if dt > 1:
            self.history.clear()
            dt = 0
        self.last = t
        rows, history = [], {}
        for item in observations:
            ident = item["track_id"]
            if ident is None:
                continue
            x,y,r,b = item["bbox"]
            cx,cy = (x+r)/2,(y+b)/2
            horizontal, vertical = roadway
            height, width = frame.shape[:2]
            if not (horizontal[0] <= cx*100/width <= horizontal[1] and vertical[0] <= cy*100/height <= vertical[1]):
                continue
            px,py,still = self.history.get(ident,(cx,cy,t))
            speed = hypot(cx-px,cy-py)/dt if dt else 0
            if speed >= threshold:
                still = t
            history[ident] = cx,cy,still
            name = {"two_wheeler":"motorcycle","van":"car"}.get(item["class"],item["class"])
            idle = t-still > 1.5
            rows.append(SimpleNamespace(id=ident,name=name,idle=idle))
            center = int(cx),int(cy)
            cv2.arrowedLine(frame,center,(int(cx+(cx-px)),int(cy+(cy-py))),(0,200,220),2)
            cv2.putText(frame,f"{speed:.0f}px/s" + (" IDLING" if idle else ""), (x,b),0,.5,(0,220,220),1)
        self.history,self.rows,self.frame = history,rows,frame
        self.level = self.em.update(rows,dt,board.state)
        active_ids = {row.id for row in rows}
        for alert in alerts:
            if (alert["event_type"] == "potential_vehicle_interaction" and not self.alarm
                    and {alert["track_id"], alert["other_track_id"]} <= active_ids):
                self.trigger(board,dispatcher,live,"Potential vehicle interaction")
        board.update(self.level,self.alarm,False,self.em.elapsed)

    def trigger(self,board,dispatcher,live,reason):
        if self.frame is None or self.alarm:
            return
        self.alarm = True
        board.send("C",self.em.elapsed)
        event = {"reason":reason,"classes":[row.name for row in self.rows],"score":None}
        event["gridlock_scenario_kg"] = sum(18*RATES[row.name][0] for row in self.rows)
        event["severity"] = "critical demo alert"
        self.report = dispatcher.dispatch(event,self.frame,live=live)
        if self.report:
            self.em.incident_scenario(self.rows)
