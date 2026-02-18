
import asyncio
import logging
import time
from pymavlink import mavutil

class MavlinkInterface:
    def __init__(self, config, traffic_store):
        self.config = config
        self.traffic_store = traffic_store
        self.logger = logging.getLogger("MavlinkInterface")
        
        self.connection_string = config.get("mavlink", "connection_string", "/dev/ttyAMA0")
        self.baud = config.get("mavlink", "baudrate", 57600)
        self.source_system = config.get("mavlink", "source_system", 1)
        self.source_component = config.get("mavlink", "source_component", 156) # MAV_COMP_ID_ADSB
        
        self.master = None
        self.running = False

    async def run(self):
        self.running = True
        while self.running:
            try:
                self.logger.info(f"Connecting to MAVLink: {self.connection_string} @ {self.baud}")
                self.master = mavutil.mavlink_connection(
                    self.connection_string, 
                    baud=self.baud, 
                    source_system=self.source_system, 
                    source_component=self.source_component
                )
                
                # Wait for a heartbeat from the FC to confirm connection
                self.logger.info("Waiting for heartbeat...")
                self.master.wait_heartbeat()
                self.logger.info(f"Heartbeat received from System {self.master.target_system}")

                # Start tasks
                asyncio.create_task(self._send_heartbeat())
                asyncio.create_task(self._receive_messages())
                asyncio.create_task(self._broadcast_traffic())
                
                # Keep main loop alive monitoring connection state
                while self.running:
                    await asyncio.sleep(1)

            except Exception as e:
                self.logger.error(f"MAVLink Connection Error: {e}")
                if self.master:
                    self.master.close()
                await asyncio.sleep(5)

    async def _send_heartbeat(self):
        while self.running:
            if self.master:
                self.master.mav.heartbeat_send(
                    mavutil.mavlink.MAV_TYPE_ONBOARD_CONTROLLER,
                    mavutil.mavlink.MAV_AUTOPILOT_INVALID,
                    0, 0, 0
                )
            await asyncio.sleep(1)

    async def _receive_messages(self):
        while self.running:
            if self.master:
                msg = self.master.recv_match(blocking=False)
                if msg:
                    msg_type = msg.get_type()
                    if msg_type == "GLOBAL_POSITION_INT":
                        # Calculate speed from vx, vy (cm/s to knots)
                        vx = msg.vx
                        vy = msg.vy
                        speed_cms = (vx**2 + vy**2)**0.5
                        speed_kts = speed_cms * 0.0194384
                        
                        heading = msg.hdg / 100.0 # cdeg to deg

                        # Update ownship position in TrafficStore
                        self.traffic_store.update_ownship(
                            msg.lat / 1e7,
                            msg.lon / 1e7,
                            msg.alt / 1000.0, # mm to m
                            int(speed_kts),
                            int(heading)
                        )
            await asyncio.sleep(0.01)

    async def _broadcast_traffic(self):
        """
        Periodically Send ADSB_VEHICLE messages for tracked aircraft.
        """
        while self.running:
            # Get nearby traffic
            traffic_list = self.traffic_store.get_nearby_traffic()
            
            for ac in traffic_list:
                # Rate limit logic could go here (e.g., maintain last_sent timestamp per ac)
                
                # Convert to ADSB_VEHICLE format
                # https://mavlink.io/en/messages/common.html#ADSB_VEHICLE
                
                # ICAO: 32-bit uint. ac.icao is hex string.
                try:
                    icao_int = int(ac.icao, 16)
                except:
                    continue

                lat_int = int(ac.lat * 1e7)
                lon_int = int(ac.lon * 1e7)
                
                # Alt is input in feet (standard ADS-B), MAVLink expects mm?
                # "Altitude(MSL). Positive for up." -> int32_t, millimeters.
                alt_mm = int(ac.alt * 304.8) # feet to mm
                
                heading_cdeg = int(ac.heading * 100) if ac.heading else 0
                
                # Speed -> horiz_velocity (cm/s)
                horiz_vel_cms = int(ac.speed * 51.4444) if ac.speed else 0
                
                # Vertical velocity -> cm/s
                vert_vel_cms = 0 # TODO: Parse vertical rate
                
                squawk = 0 # TODO: Parse squawk
                
                flags = mavutil.mavlink.ADSB_FLAGS_VALID_COORDS | mavutil.mavlink.ADSB_FLAGS_VALID_ALTITUDE | mavutil.mavlink.ADSB_FLAGS_VALID_VELOCITY | mavutil.mavlink.ADSB_FLAGS_VALID_HEADING | mavutil.mavlink.ADSB_FLAGS_VALID_CALLSIGN
                
                callsign_bytes = ac.callsign.ljust(9).encode('ascii')[:9] # char[9]

                self.master.mav.adsb_vehicle_send(
                    icao_int,
                    lat_int,
                    lon_int,
                    mavutil.mavlink.ADSB_ALTITUDE_TYPE_PRESSURE_QNH,
                    alt_mm,
                    heading_cdeg,
                    horiz_vel_cms,
                    vert_vel_cms,
                    callsign_bytes,
                    mavutil.mavlink.ADSB_EMITTER_TYPE_NO_INFO,
                    1, # Time since last communication in seconds
                    flags,
                    squawk
                )
                
                # Avoid flooding the link
                await asyncio.sleep(0.05) # Max 20 msgs/sec

            await asyncio.sleep(1.0) # 1Hz update cycle for list? Or faster? 
            # ADS-B usually 1Hz. 
