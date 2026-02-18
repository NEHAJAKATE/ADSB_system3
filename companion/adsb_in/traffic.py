
import time
import math
from dataclasses import dataclass
from ..utils.geo import haversine_distance

@dataclass
class Aircraft:
    icao: str
    lat: float = None
    lon: float = None
    alt: int = None # Feet
    speed: int = None # Knots
    heading: int = None # Degrees
    last_seen: float = 0.0
    callsign: str = ""
    
    # Computed
    distance_m: float = None
    bearing_deg: float = None

class TrafficStore:
    def __init__(self, config):
        self.traffic = {} # ICAO -> Aircraft
        self.max_age = config.get("adsb_in", "max_traffic_age_sec", 60)
        self.max_range_km = config.get("adsb_in", "max_range_km", 50)
        self.ownship = {"lat": None, "lon": None, "alt": None, "speed": 0, "heading": 0}

    def update_ownship(self, lat, lon, alt, speed=0, heading=0):
        self.ownship["lat"] = lat
        self.ownship["lon"] = lon
        self.ownship["alt"] = alt
        self.ownship["speed"] = speed
        self.ownship["heading"] = heading

    def update_traffic(self, icao, data):
        """
        Update traffic state with partial data.
        """
        now = time.time()
        
        if icao not in self.traffic:
            self.traffic[icao] = Aircraft(icao=icao, last_seen=now)
        
        ac = self.traffic[icao]
        ac.last_seen = now
        
        # Update fields if present
        if "lat" in data and "lon" in data:
            ac.lat = float(data["lat"])
            ac.lon = float(data["lon"])
        if "alt" in data:
            ac.alt = int(data["alt"])
        if "speed" in data:
            ac.speed = int(data["speed"])
        if "heading" in data:
            ac.heading = int(data["heading"])
        if "callsign" in data:
            ac.callsign = data["callsign"].strip()

        # Recalculate relative metrics if ownship is known
        if self.ownship["lat"] is not None and ac.lat is not None:
            dist = haversine_distance(
                self.ownship["lat"], self.ownship["lon"],
                ac.lat, ac.lon
            )
            ac.distance_m = dist * 1000.0
            # Bearing calc could be added here

    def cleanup(self):
        """Remove stale traffic."""
        now = time.time()
        stale_keys = [
            icao for icao, ac in self.traffic.items() 
            if (now - ac.last_seen) > self.max_age
        ]
        for k in stale_keys:
            del self.traffic[k]

    def get_nearby_traffic(self):
        """Returns list of traffic within range."""
        valid = []
        for ac in self.traffic.values():
            if ac.lat is None: continue
            
            # If we don't know ownship, return all valid traffic
            if self.ownship["lat"] is None:
                valid.append(ac)
                continue

            # Distance filter
            if ac.distance_m is not None:
                if ac.distance_m < (self.max_range_km * 1000):
                    valid.append(ac)
        return valid
