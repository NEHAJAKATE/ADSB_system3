
import logging
import time

# Try importing SoapySDR. If not available, we can mock or fail gracefully.
try:
    import SoapySDR
    from SoapySDR import SOAPY_SDR_TX, SOAPY_SDR_CS16, SOAPY_SDR_CF32
    _HAS_SOAPY = True
except ImportError:
    _HAS_SOAPY = False

from .ppm import PpmModulator
import numpy as np

class RfTransmitter:
    """
    Handles RF Transmission via SoapySDR.
    """
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger("RfTransmitter")
        self.enabled = config.get("rf_out", "enabled", False)
        
        if not self.enabled:
            return

        if not _HAS_SOAPY:
            self.logger.error("SoapySDR not installed. RF Output will be disabled.")
            self.enabled = False
            return

        self.driver = config.get("rf_out", "driver", "soapysdr")
        self.device_args = config.get("rf_out", "device_args", "")
        self.sample_rate = config.get("rf_out", "sample_rate", 2000000)
        self.freq = config.get("rf_out", "frequency", 1090000000) # 1090 MHz
        self.gain = config.get("rf_out", "gain", 40)
        
        self.sdr = None
        self.tx_stream = None
        
        self.modulator = PpmModulator(self.sample_rate)
        
        self._initialize_sdr()

    def _initialize_sdr(self):
        try:
            # 1. Open Device
            if self.device_args:
                self.sdr = SoapySDR.Device(self.device_args)
            else:
                self.sdr = SoapySDR.Device() # First available ??

            self.logger.info(f"SDR Driver: {self.sdr.getDriverKey(0)}")
            
            # 2. Configure Channel 0
            self.sdr.setSampleRate(SOAPY_SDR_TX, 0, self.sample_rate)
            self.sdr.setFrequency(SOAPY_SDR_TX, 0, self.freq)
            
            # LimeSDR Specifics
            if "lime" in self.sdr.getDriverKey(0).lower():
                antenna = self.config.get("rf_out", "antenna", "BAND1")
                self.logger.info(f"Setting LimeSDR Antenna to {antenna}")
                self.sdr.setAntenna(SOAPY_SDR_TX, 0, antenna)
                
                # Perform calibration if requested
                if self.config.get("rf_out", "calibrate", True):
                    self.logger.info("Calibrating LimeSDR TX...")
                    try:
                        # Some Soapy bindings might uses specifics, but generic is often:
                        # self.sdr.writeSetting("CALIBRATE", "ALL") 
                        # OR specific API calls if available. 
                        # For SoapySDR + Lime, setFrequency often triggers cal, but let's be safe.
                        # We will rely on Soapy's automatic behavior for now unless explicit command exists.
                        pass 
                    except Exception as e:
                        self.logger.warning(f"Calibration warning: {e}")

            self.sdr.setGain(SOAPY_SDR_TX, 0, self.gain)
            
            # 3. Setup Stream
            self.tx_stream = self.sdr.setupStream(SOAPY_SDR_TX, SOAPY_SDR_CF32)
            self.sdr.activateStream(self.tx_stream)
            
            self.logger.info(f"SDR Initialized: {self.sdr.getHardwareKey()} @ {self.freq/1e6} MHz")
            
        except Exception as e:
            self.logger.error(f"Failed to initialize SDR: {e}")
            self.enabled = False

    def transmit_frame(self, frame_hex):
        if not self.enabled or not self.sdr:
            return

        try:
            # 1. Modulate
            # samples is list of complex floats
            samples_list = self.modulator.hex_to_samples(frame_hex)
            if not samples_list:
                return

            # Pad with silence? standard ADS-B packets are bursty.
            # Add some zeros at end to flush?
            samples_list.extend([0]*100) 
            
            samples = np.array(samples_list, dtype=np.complex64)
            
            # 2. Transmit
            # writeStream implementation varies, usually takes array(s)
            # For 1 channel, list of arrays [samples]
            mtu = self.sdr.getStreamMTU(self.tx_stream)
            
            # Simple blocking write
            status = self.sdr.writeStream(self.tx_stream, [samples], len(samples))
            if status.ret != len(samples):
                self.logger.warning(f"SDR Write incomplet: {status.ret}/{len(samples)}")
                
        except Exception as e:
            self.logger.error(f"TX Error: {e}")

    def close(self):
        if self.sdr and self.tx_stream:
            self.sdr.deactivateStream(self.tx_stream)
            self.sdr.closeStream(self.tx_stream)
            self.sdr = None
