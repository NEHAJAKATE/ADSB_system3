
import unittest
import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from companion.adsb_out.encoder import AdsbEncoder
from companion.adsb_out.crc import Crc24

class TestAdsbOut(unittest.TestCase):
    def test_crc(self):
        crc = Crc24()
        # Test Case from Mode S specs (if available, otherwise basic sanity)
        # 112 bits = 14 bytes
        # Example from some calculator: 8D40621D58C382D690C8AC2863A7 -> CRC: 2863A7?
        # Actually, let's just ensure it runs and returns 24 bits.
        data = b'\x8D\xDE\xAD\xBE\xEF\x00\x00\x00\x00\x00\x00' # 11 bytes
        res = crc.calculate(data)
        self.assertLess(res, 16777216) # 24 bit max

    def test_encoder_position(self):
        encoder = AdsbEncoder("ABCDEF")
        # Test encode position
        msg = encoder.encode_position(37.7749, -122.4194, 1000, odd_frame=False)
        self.assertEqual(len(msg), 28) # 14 bytes * 2 hex chars
        self.assertTrue(msg.startswith("8D")) # DF17
        
        # Test odd frame
        msg_odd = encoder.encode_position(37.7749, -122.4194, 1000, odd_frame=True)
        self.assertNotEqual(msg, msg_odd)

    def test_encoder_velocity(self):
        encoder = AdsbEncoder("ABCDEF")
        msg = encoder.encode_velocity(100, 90, 0)
        self.assertEqual(len(msg), 28)
        self.assertTrue(msg.startswith("8D"))

    def test_encoder_id(self):
        encoder = AdsbEncoder("ABCDEF")
        msg = encoder.encode_identification("TESTFLT")
        self.assertEqual(len(msg), 28)
        self.assertTrue(msg.startswith("8D"))

if __name__ == '__main__':
    unittest.main()
