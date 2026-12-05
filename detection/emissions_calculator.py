from collections import Counter

RATES = {"car":(.023,.010,1), "motorcycle":(.011,.005,.5), "bus":(.085,.032,2), "truck":(.085,.032,2)}


class Emissions:
    """Compare two fluid queues with identical observed arrivals and 1 vehicle/s service."""
    def __init__(self):
        self.elapsed = self.emitted = self.seconds = self.carbon = self.fuel = 0.
        self.avoided_carbon = self.avoided_fuel = 0.
        self.seen = set()
        self.queues = [Counter(), Counter()]

    def update(self, vehicles, dt, signal):
        idle = Counter(v.name for v in vehicles if v.idle)
        pce = sum(RATES[v.name][2] for v in vehicles)
        score = pce*(1+sum(idle.values())/max(1,len(vehicles)))
        level = "GRIDLOCK" if score>=20 else "HIGH" if score>=10 else "MODERATE" if score>=4 else "LOW"
        self.emitted += sum(RATES[n][0]*k for n,k in idle.items())*dt/60
        for v in vehicles:
            if v.id not in self.seen:
                for q in self.queues:
                    q[v.name] += 1
                self.seen.add(v.id)
        remaining = dt
        while remaining>1e-8:
            step = min(.25,remaining)
            for q,green in zip(self.queues,(self.elapsed%60>=30,signal=="G")):
                total = sum(q.values())
                if green and total:
                    for n in q:
                        q[n] *= max(0,1-step/total)
            for n,(co2,fuel,_) in RATES.items():
                delta = (self.queues[0][n]-self.queues[1][n])*step
                self.seconds += delta
                self.carbon += delta*co2/60
                self.fuel += delta*fuel/60
            self.elapsed += step
            remaining -= step
        return level

    def incident_scenario(self, vehicles):
        for v in vehicles:
            self.avoided_carbon += 18*RATES[v.name][0]
            self.avoided_fuel += 18*RATES[v.name][1]

    def roi(self, intersections):
        factor = intersections*8*3600*365/max(1,self.elapsed)
        liters = self.fuel*factor
        return self.carbon*factor/1000, liters, liters*1.6
