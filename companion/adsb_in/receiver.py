
import asyncio
import logging
import subprocess
import time
from .decoder import AdsbDecoder

class AdsbReceiver:
    def __init__(self, config, traffic_store):
        self.config = config
        self.traffic_store = traffic_store
        self.decoder = AdsbDecoder()
        self.host = config.get("adsb_in", "dump1090_host", "localhost")
        self.port = config.get("adsb_in", "dump1090_port", 30003)
        self.logger = logging.getLogger("AdsbReceiver")
        self.running = False

    async def run(self):
        """
        Main loop to connect to dump1090 and stream data.
        """
        self.running = True
        while self.running:
            try:
                self.logger.info(f"Connecting to dump1090 at {self.host}:{self.port}")
                reader, writer = await asyncio.open_connection(self.host, self.port)
                
                self.logger.info("Connected to dump1090 stream.")
                
                while self.running:
                    line = await reader.readline()
                    if not line:
                        break
                    
                    line_str = line.decode('utf-8').strip()
                    if not line_str:
                        continue
                        
                    icao, data = self.decoder.parse_sbs_line(line_str)
                    if icao and data:
                        self.traffic_store.update_traffic(icao, data)

                self.logger.warning("Connection lost. Reconnecting in 5s...")
                writer.close()
                await writer.wait_closed()
            
            except ConnectionRefusedError:
                self.logger.error("Connection refused. ensures dump1090 is running. Retrying in 5s...")
            except Exception as e:
                self.logger.error(f"Receiver error: {e}")
            
            await asyncio.sleep(5)
