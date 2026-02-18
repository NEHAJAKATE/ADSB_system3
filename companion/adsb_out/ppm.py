
import math

class PpmModulator:
    """
    Implements Pulse Position Modulation (PPM) for ADS-B signal generation.
    Generates complex IQ samples for transmission via SDR.
    """
    
    def __init__(self, sample_rate=2000000):
        """
        Initialize modulator.
        :param sample_rate: SDR Sample rate (default 2 MSPS, giving 0.5us resolution per sample).
        """
        self.sample_rate = sample_rate
        # ADS-B uses 1090 MHz. Pulse width 0.5us.
        # At 2 MSPS, 1 sample = 0.5us. This is the minimum rate needed for easy pulse generation.
        # If rate is higher, we need to scale.
        self.samples_per_pulse = int(sample_rate * 0.5e-6)
        if self.samples_per_pulse < 1:
            raise ValueError("Sample rate too low for ADS-B (min 2 MSPS recommended)")

    def text_to_hex(self, text_msg):
        # Helper if needed, but usually we get hex straight from encoder
        pass

    def hex_to_samples(self, hex_msg):
        """
        Convert ADS-B hex string (e.g. '8D40621D...') to IQ samples.
        Format: Preamble + Data (112 bits)
        """
        # 1. Parse Hex to Bits
        # hex_msg is string, e.g. "8D..."
        # Convert to integer, then to binary string
        try:
            val = int(hex_msg, 16)
        except ValueError:
            return [] # Invalid

        # Determine bit length. ADS-B is usually 112 bits (Extended Squitter) or 56 bits.
        # len("8D...") * 4
        num_bits = len(hex_msg) * 4
        
        # Binary string, padded
        bits = f"{val:0{num_bits}b}"

        # 2. Generate Preamble
        # Preamble is 8us long.
        # Pulses at: 0.0-0.5us, 1.0-1.5us, 3.5-4.0us, 4.5-5.0us.
        # In 0.5us slots (at 2MSPS):
        # Index: 0 (ON), 1 (OFF), 2 (ON), 3 (OFF) ... wait ...
        # 0.0us -> Index 0
        # 0.5us -> Index 1
        # 1.0us -> Index 2 (ON)
        # 3.5us -> Index 7 (ON)
        # 4.5us -> Index 9 (ON)
        # Total Preamble length: 8us = 16 slots.
        
        # Preamble pattern (1=ON, 0=OFF) for 0.5us slots:
        # 1 0 1 0 0 0 0 1 0 1 0 0 0 0 0 0 (16 slots)
        # 0 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15
        preamble_pattern = [1, 0, 1, 0, 0, 0, 0, 1, 0, 1, 0, 0, 0, 0, 0, 0]
        
        iq_samples = []

        # Generate Preamble Samples
        # Amplitude 1.0 (float)
        # If samples_per_pulse > 1, repeat.
        for p in preamble_pattern:
            sample_val = (1.0 + 0j) if p == 1 else (0.0 + 0j)
            iq_samples.extend([sample_val] * self.samples_per_pulse)

        # 3. Generate Data Bits (PPM)
        # Each bit is 1us (2 slots).
        # "1": Pulse in first half (1, 0)
        # "0": Pulse in second half (0, 1)
        
        for b in bits:
            if b == '1':
                # 1, 0
                iq_samples.extend([1.0 + 0j] * self.samples_per_pulse)
                iq_samples.extend([0.0 + 0j] * self.samples_per_pulse)
            else:
                # 0, 1
                iq_samples.extend([0.0 + 0j] * self.samples_per_pulse)
                iq_samples.extend([1.0 + 0j] * self.samples_per_pulse)

        return iq_samples
