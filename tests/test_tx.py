
import sys
import os
import time
import logging

# Ensure we can import from companion
sys.path.append(os.path.join(os.path.dirname(__file__), ".."))

from companion.adsb_out.transmitter import RfTransmitter
from companion.adsb_out.encoder import AdsbEncoder

# Mock config
class MockConfig:
    def get(self, section, key, default=None):
        if section == "rf_out":
            if key == "enabled": return True
            if key == "driver": return "lime" # Force lime path if available, else auto
            if key == "antenna": return "BAND1"
            if key == "gain": return 50
        return default

def test_tx():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger("TestTX")
    
    logger.info("Initializing Transmitter...")
    config = MockConfig()
    try:
        tx = RfTransmitter(config)
    except Exception as e:
        logger.error(f"Failed to init: {e}")
        return

    if not tx.enabled:
        logger.warning("Transmitter disabled (SoapySDR not found?).")
        return

    logger.info("Generating Test Frame...")
    encoder = AdsbEncoder("DEADBE") # Test ICAO
    # Position: near 0,0
    frame = encoder.encode_position(0.0, 0.0, 1000)
    
    logger.info(f"Transmitting Frame: {frame} (Repeatedly)")
    
    try:
        for i in range(5):
            tx.transmit_frame(frame)
            logger.info(f"Sent Packet {i+1}")
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        tx.close()
        logger.info("Closed.")

if __name__ == "__main__":
    test_tx()
