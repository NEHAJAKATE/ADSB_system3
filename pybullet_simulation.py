import pybullet as p
import pybullet_data
import asyncio
import numpy as np
import time
import logging
from companion.utils.config import ConfigLoader
from companion.utils.logger import setup_logger
from companion.adsb_in.traffic import TrafficStore
from companion.adsb_in.receiver import AdsbReceiver
from companion.adsb_out.simulator import AdsbSimulator
import socket
from datetime import datetime

class PyBulletDrone:
    def __init__(self, drone_id, start_pos, icao, callsign):
        self.drone_id = drone_id
        self.icao = icao
        self.callsign = callsign
        self.body = p.createMultiBody(baseMass=1.0, baseCollisionShapeIndex=p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.2, 0.2, 0.05]),
                                       baseVisualShapeIndex=p.createVisualShape(p.GEOM_BOX, halfExtents=[0.2, 0.2, 0.05], rgbaColor=[0.8, 0.2, 0.2, 1]),
                                       basePosition=start_pos)
        self.target_pos = np.array(start_pos)
        self.velocity = np.zeros(3)
        self.lat = 37.7749 + drone_id * 0.01
        self.lon = -122.4194 + drone_id * 0.01
        self.alt = 100 + drone_id * 50
        self.heading = 0
        self.speed = 10

    def update_physics(self, dt):
        pos, _ = p.getBasePositionAndOrientation(self.body)
        pos = np.array(pos)
        direction = self.target_pos - pos
        dist = np.linalg.norm(direction)
        if dist > 0.5:
            direction = direction / dist
            self.velocity = direction * 2.0
        else:
            self.target_pos = np.array([np.random.uniform(-10, 10), np.random.uniform(-10, 10), np.random.uniform(2, 8)])
        p.resetBaseVelocity(self.body, linearVelocity=self.velocity.tolist())
        self.lat += (self.velocity[0] * dt) * 0.00001
        self.lon += (self.velocity[1] * dt) * 0.00001
        self.alt += self.velocity[2] * dt * 3.28084
        self.heading = int(np.degrees(np.arctan2(self.velocity[1], self.velocity[0]))) % 360
        self.speed = int(np.linalg.norm(self.velocity[:2]) * 1.94384)

class ADSBServer:
    def __init__(self, port=30003):
        self.port = port
        self.clients = []
        self.server = None
        self.logger = logging.getLogger("ADSBServer")

    async def handle_client(self, reader, writer):
        addr = writer.get_extra_info('peername')
        self.logger.info(f"Client connected: {addr}")
        self.clients.append(writer)
        try:
            while True:
                await asyncio.sleep(1)
        except:
            pass
        finally:
            if writer in self.clients:
                self.clients.remove(writer)
            writer.close()

    async def broadcast_message(self, msg):
        data = (msg + "\r\n").encode('utf-8')
        for client in list(self.clients):
            try:
                client.write(data)
                await client.drain()
            except:
                if client in self.clients:
                    self.clients.remove(client)

    async def start(self):
        self.server = await asyncio.start_server(self.handle_client, '127.0.0.1', self.port)
        self.logger.info(f"ADS-B Server listening on port {self.port}")
        await self.server.serve_forever()

class PyBulletADSBSimulation:
    def __init__(self, num_drones=6):
        self.num_drones = num_drones
        self.drones = []
        self.adsb_server = ADSBServer()
        self.logger = logging.getLogger("PyBulletSim")
        logging.basicConfig(level=logging.INFO)
        
    def setup_pybullet(self):
        p.connect(p.GUI)
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.setGravity(0, 0, -9.81)
        p.loadURDF("plane.urdf", [0, 0, 0])
        
        icao_ids = ["A00001", "A00002", "A00003", "A00004", "A00005", "A00006"]
        callsigns = ["DRONE1", "DRONE2", "DRONE3", "DRONE4", "DRONE5", "DRONE6"]
        
        for i in range(self.num_drones):
            start_pos = [np.random.uniform(-5, 5), np.random.uniform(-5, 5), np.random.uniform(3, 7)]
            drone = PyBulletDrone(i, start_pos, icao_ids[i], callsigns[i])
            self.drones.append(drone)
            self.logger.info(f"Created {drone.callsign} with ICAO {drone.icao}")

    def generate_adsb_message(self, drone):
        now = datetime.utcnow()
        date_str = now.strftime("%Y/%m/%d")
        time_str = now.strftime("%H:%M:%S.%f")[:-3]
        msg3 = f"MSG,3,1,1,{drone.icao},1,{date_str},{time_str},{date_str},{time_str},,{int(drone.alt)},,,{drone.lat:.5f},{drone.lon:.5f},,,,,,0"
        msg4 = f"MSG,4,1,1,{drone.icao},1,{date_str},{time_str},{date_str},{time_str},,,{drone.speed},{drone.heading},,,0,,,0"
        msg1 = f"MSG,1,1,1,{drone.icao},1,{date_str},{time_str},{date_str},{time_str},{drone.callsign},,,,,,,,,,,0"
        return [msg3, msg4, msg1]

    async def simulation_loop(self):
        dt = 1.0 / 240.0
        last_adsb_time = time.time()
        
        while True:
            p.stepSimulation()
            
            for drone in self.drones:
                drone.update_physics(dt)
            
            if time.time() - last_adsb_time > 1.0:
                for drone in self.drones:
                    messages = self.generate_adsb_message(drone)
                    for msg in messages:
                        await self.adsb_server.broadcast_message(msg)
                last_adsb_time = time.time()
            
            await asyncio.sleep(dt)

    async def run(self):
        self.setup_pybullet()
        await asyncio.gather(
            self.adsb_server.start(),
            self.simulation_loop()
        )

async def main():
    sim = PyBulletADSBSimulation(num_drones=6)
    try:
        await sim.run()
    except KeyboardInterrupt:
        p.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
