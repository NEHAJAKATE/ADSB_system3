
import logging

class AdsbDecoder:
    def __init__(self):
        self.logger = logging.getLogger("AdsbDecoder")

    def parse_sbs_line(self, line):
        """
        Parses a single line of SBS-1 BaseStation format.
        Returns a tuple (icao, data_dict) or (None, None) if invalid.
        """
        try:
            parts = line.split(',')
            if len(parts) < 10:
                return None, None
            
            msg_type = parts[0]
            if msg_type != "MSG":
                return None, None

            # SBS Format: 
            # 0: MSG, 1: Type, 2: SessionID, 3: AircraftID, 4: HexIdent, 5: FlightID
            # 6: GenDate, 7: GenTime, 8: LogDate, 9: LogTime
            # 10: Callsign, 11: Altitude, 12: GroundSpeed, 13: Track, 14: Lat, 15: Lon
            # 16: VerticalRate, 17: Squawk, 18: Alert, 19: Emergency, 20: SPI, 21: IsOnGround

            icao = parts[4]
            data = {}

            # Type 1: ID and ES identification
            if parts[1] == "1": 
                if parts[10]: data["callsign"] = parts[10]

            # Type 3: Airborne Position
            elif parts[1] == "3":
                if parts[11]: data["alt"] = int(parts[11])
                if parts[14] and parts[15]:
                    data["lat"] = float(parts[14])
                    data["lon"] = float(parts[15])
            
            # Type 4: Airborne Velocity
            elif parts[1] == "4":
                if parts[12]: data["speed"] = int(parts[12])
                if parts[13]: data["heading"] = float(parts[13])
                if parts[16]: data["vert_rate"] = int(parts[16])
            
            # Type 5, 6, 7, 8... (Status, etc) - can be added as needed

            if data:
                return icao, data
            
            return None, None

        except Exception as e:
            self.logger.debug(f"Error parsing line: {line.strip()} - {e}")
            return None, None
