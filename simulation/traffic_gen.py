
import asyncio
import logging
import random
import time
from datetime import datetime

class TrafficGenerator:
    def __init__(self, host='127.0.0.1', port=30003):
        self.host = host
        self.port = port
        self.clients = []
        self.logger = logging.getLogger("TrafficGen")
        self.aircraft = [
            {"icao": "A89901", "callsign": "UAL123", "lat": 37.7749, "lon": -122.4194, "alt": 35000, "head": 90, "speed": 450},
            {"icao": "C0FFEE", "callsign": "GHOST1", "lat": 37.8, "lon": -122.4, "alt": 1500, "head": 180, "speed": 100},
            {"icao": "BADB0Y", "callsign": "TEST02", "lat": 37.7, "lon": -122.5, "alt": 5000, "head": 0, "speed": 250},
        ]
        self.server = None

    async def handle_client(self, reader, writer):
        addr = writer.get_extra_info('peername')
        self.logger.info(f"New connection from {addr}")
        self.clients.append(writer)
        try:
            while True:
                await asyncio.sleep(1) # Keep connection open
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self.logger.debug(f"Connection error: {e}")
        finally:
            if writer in self.clients:
                self.clients.remove(writer)
            writer.close()

    async def broadcast_loop(self):
        try:
            while True:
                for ac in self.aircraft:
                    # Update position (simple model)
                    ac["lat"] += (random.random() - 0.5) * 0.001
                    ac["lon"] += (random.random() - 0.5) * 0.001
                    ac["alt"] += random.randint(-10, 10)
                    
                    # Generate SBS-1 String
                    # MSG,3,1,1,A89901,1,2018/12/12,12:00:00.000,2018/12/12,12:00:00.000,,35000,,,37.77,-122.41,,,,,,0
                    now = datetime.utcnow()
                    date_str = now.strftime("%Y/%m/%d")
                    time_str = now.strftime("%H:%M:%S.%f")[:-3]
                    
                    # Type 3: Position
                    msg3 = f"MSG,3,1,1,{ac['icao']},1,{date_str},{time_str},{date_str},{time_str},,{ac['alt']},,,{ac['lat']:.5f},{ac['lon']:.5f},,,,,,0"
                    
                    # Type 4: Velocity (occasionally)
                    msg4 = f"MSG,4,1,1,{ac['icao']},1,{date_str},{time_str},{date_str},{time_str},,,{ac['speed']},{ac['head']},,,{random.randint(-500,500)},,,0"
                    
                    # Type 1: ID
                    msg1 = f"MSG,1,1,1,{ac['icao']},1,{date_str},{time_str},{date_str},{time_str},{ac['callsign']},,,,,,,,,,,0"

                    for msg in [msg3, msg4, msg1]:
                        data = (msg + "\r\n").encode('utf-8')
                        for client in self.clients:
                            try:
                                client.write(data)
                                await client.drain()
                            except:
                                pass
                    
                    await asyncio.sleep(0.5) # 2Hz per aircraft
                
                await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            pass

    async def run(self):
        self.server = await asyncio.start_server(self.handle_client, self.host, self.port)
        self.logger.info(f"Serving ADS-B Traffic on {self.host}:{self.port}")
        
        try:
            async with self.server:
                await asyncio.gather(self.server.serve_forever(), self.broadcast_loop())
        except asyncio.CancelledError:
            self.logger.info("Traffic Generator stopping...")
            self.server.close()
            await self.server.wait_closed()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    gen = TrafficGenerator(host='0.0.0.0')
    try:
        asyncio.run(gen.run())
    except KeyboardInterrupt:
        pass
