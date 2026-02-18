
import asyncio
import logging
import socket
from datetime import datetime
from .encoder import AdsbEncoder
from .transmitter import RfTransmitter

class AdsbSimulator:
    def __init__(self, config):
        self.config = config
        self.enabled = config.get("adsb_out", "enabled", False)
        self.test_mode = config.get("adsb_out", "test_mode", False)
        self.icao = config.get("adsb_out", "icao_id", "DEADBEEF")
        self.callsign = config.get("adsb_out", "callsign", "TESTUR")
        
        self.logger = logging.getLogger("AdsbSimulator")
        self.encoder = AdsbEncoder(self.icao)
        self.socket = None
        self.target_ip = "127.0.0.1"
        self.target_port = 30002 # Standard AVR input port on dump1090 (simulator injection)
        
        # RF Transmitter
        self.transmitter = RfTransmitter(config)

    def start(self):
        if not self.enabled:
            self.logger.info("ADS-B Out disabled in config.")
            return

        if not self.test_mode:
            self.logger.critical("SAFETY: Test mode NOT enabled. ADS-B Out blocked.")
            return

        self.logger.info(f"Starting ADS-B Out Simulation. Target: {self.target_ip}:{self.target_port}")
        self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def broadcast_position(self, lat, lon, alt, heading, speed):
        """
        Called periodically to broadcast ownship position.
        """
        if not self.enabled or not self.test_mode:
            return

        # Simple interleaving of messages
        # 1. Position
        # Toggle Odd/Even frame for CPR
        self.odd_frame = getattr(self, 'odd_frame', False)
        pos_frame = self.encoder.encode_position(lat, lon, alt, odd_frame=self.odd_frame)
        self._send_frame(pos_frame)
        self.odd_frame = not self.odd_frame

        # 2. Velocity
        vel_frame = self.encoder.encode_velocity(speed, heading, 0)
        self._send_frame(vel_frame)

        # 3. ID (less frequent in real life, but sending here for demo)
        id_frame = self.encoder.encode_identification(self.callsign)
        self._send_frame(id_frame)

    def _send_frame(self, frame_hex):
        try:
            # 1. Network Broadcast (AVR format)
            # AVR format: *<hex>;\n
            msg = f"*{frame_hex};\n".encode('utf-8')
            if self.socket:
                self.socket.sendto(msg, (self.target_ip, self.target_port))
            
            # 2. RF Transmission
            if self.transmitter.enabled:
                self.transmitter.transmit_frame(frame_hex)
                self.logger.debug(f"TX (RF+Net): {frame_hex}")
            else:
                self.logger.debug(f"TX (Net): {frame_hex}")

        except Exception as e:
            self.logger.error(f"TX Error: {e}")

    def close(self):
        if self.socket:
            self.socket.close()
        if self.transmitter:
            self.transmitter.close()

