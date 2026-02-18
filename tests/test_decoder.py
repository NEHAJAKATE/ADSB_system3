
import unittest
from companion.adsb_in.decoder import AdsbDecoder

class TestAdsbDecoder(unittest.TestCase):
    def setUp(self):
        self.decoder = AdsbDecoder()

    def test_parse_position(self):
        # SBS-1 Type 3
        line = "MSG,3,1,1,A89901,1,2018/12/12,12:00:00.000,2018/12/12,12:00:00.000,,35000,,,37.7749,-122.4194,,,,,,0"
        icao, data = self.decoder.parse_sbs_line(line)
        
        self.assertEqual(icao, "A89901")
        self.assertEqual(data["alt"], 35000)
        self.assertAlmostEqual(data["lat"], 37.7749)
        self.assertAlmostEqual(data["lon"], -122.4194)

    def test_parse_velocity(self):
        # SBS-1 Type 4
        # MSG,4,,,ICAO,,,,,,Speed,Track,,,VertRate
        line = "MSG,4,1,1,C0FFEE,1,2018/12/12,12:00:00.000,2018/12/12,12:00:00.000,,,450,180,,, -64,,,0"
        icao, data = self.decoder.parse_sbs_line(line)
        
        self.assertEqual(icao, "C0FFEE")
        self.assertEqual(data["speed"], 450)
        self.assertEqual(data["heading"], 180)
        self.assertEqual(data["vert_rate"], -64)

    def test_parse_identification(self):
        # SBS-1 Type 1
        line = "MSG,1,1,1,BADB0Y,1,2018/12/12,12:00:00.000,2018/12/12,12:00:00.000,TEST02,,,,,,,,,,,0"
        icao, data = self.decoder.parse_sbs_line(line)
        
        self.assertEqual(icao, "BADB0Y")
        self.assertEqual(data["callsign"], "TEST02")

if __name__ == "__main__":
    unittest.main()
