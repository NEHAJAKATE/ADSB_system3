import asyncio
import logging
import pybullet as p
import pybullet_data
import numpy as np
import time
import argparse
from datetime import datetime

class PyBulletDrone:
    def __init__(self, drone_id, start_pos, icao, callsign):
        self.drone_id = drone_id
        self.icao = icao
        self.callsign = callsign
        color = [np.random.random(), np.random.random(), np.random.random(), 1]
        
        # Create quadcopter shape with 4 arms
        arm_length = 0.3
        arm_width = 0.02
        body_size = 0.1
        
        # Central body
        body_col = p.createCollisionShape(p.GEOM_BOX, halfExtents=[body_size, body_size, 0.03])
        body_vis = p.createVisualShape(p.GEOM_BOX, halfExtents=[body_size, body_size, 0.03], rgbaColor=color)
        
        # Create arms as cylinders
        arm_shapes = []
        for angle in [0, 90, 180, 270]:
            rad = np.radians(angle)
            x = np.cos(rad) * arm_length / 2
            y = np.sin(rad) * arm_length / 2
            arm_col = p.createCollisionShape(p.GEOM_CYLINDER, radius=arm_width, height=arm_length)
            arm_vis = p.createVisualShape(p.GEOM_CYLINDER, radius=arm_width, length=arm_length, rgbaColor=color)
            arm_shapes.append((arm_col, arm_vis, [x, y, 0], p.getQuaternionFromEuler([0, np.pi/2, rad])))
        
        # Propellers
        prop_shapes = []
        for angle in [45, 135, 225, 315]:
            rad = np.radians(angle)
            x = np.cos(rad) * arm_length * 0.8
            y = np.sin(rad) * arm_length * 0.8
            prop_col = p.createCollisionShape(p.GEOM_CYLINDER, radius=0.08, height=0.01)
            prop_vis = p.createVisualShape(p.GEOM_CYLINDER, radius=0.08, length=0.01, rgbaColor=[0.2, 0.2, 0.2, 1])
            prop_shapes.append((prop_col, prop_vis, [x, y, 0.05], [0, 0, 0, 1]))
        
        self.body = p.createMultiBody(
            baseMass=1.0,
            baseCollisionShapeIndex=body_col,
            baseVisualShapeIndex=body_vis,
            basePosition=start_pos
        )
        self.target_pos = np.array(start_pos)
        self.velocity = np.zeros(3)
        self.lat = 37.7749 + drone_id * 0.01
        self.lon = -122.4194 + drone_id * 0.01
        self.alt = 100 + drone_id * 50
        self.heading = 0
        self.speed = 10
        self.nearby_traffic = {}
        self.collision_risk = False

    def update_physics(self, dt, all_drones):
        pos, _ = p.getBasePositionAndOrientation(self.body)
        pos = np.array(pos)
        
        # Process ADS-B traffic and collision avoidance
        self.nearby_traffic.clear()
        self.collision_risk = False
        avoidance_vector = np.zeros(3)
        
        for other in all_drones:
            if other.drone_id == self.drone_id:
                continue
            
            other_pos = np.array(p.getBasePositionAndOrientation(other.body)[0])
            relative_pos = other_pos - pos
            distance = np.linalg.norm(relative_pos)
            
            if distance < 50:
                bearing = np.degrees(np.arctan2(relative_pos[1], relative_pos[0]))
                relative_alt = other.alt - self.alt
                
                self.nearby_traffic[other.icao] = {
                    'callsign': other.callsign,
                    'distance': distance,
                    'bearing': bearing,
                    'relative_alt': relative_alt,
                    'lat': other.lat,
                    'lon': other.lon,
                    'alt': other.alt,
                    'heading': other.heading,
                    'speed': other.speed
                }
                
                if distance < 3.0:
                    self.collision_risk = True
                    avoidance_vector -= relative_pos / distance * 5.0
        
        direction = self.target_pos - pos
        dist = np.linalg.norm(direction)
        if dist > 0.5:
            direction = direction / dist
            self.velocity = direction * 2.0
        else:
            self.target_pos = np.array([
                np.random.uniform(-10, 10),
                np.random.uniform(-10, 10),
                np.random.uniform(2, 8)
            ])
        
        if self.collision_risk:
            self.velocity += avoidance_vector
        
        p.resetBaseVelocity(self.body, linearVelocity=self.velocity.tolist())
        self.lat += (self.velocity[0] * dt) * 0.00001
        self.lon += (self.velocity[1] * dt) * 0.00001
        self.alt += self.velocity[2] * dt * 3.28084
        self.heading = int(np.degrees(np.arctan2(self.velocity[1], self.velocity[0]))) % 360
        self.speed = np.linalg.norm(self.velocity[:2])

class ADSBBroadcaster:
    def __init__(self, port=30003):
        self.port = port
        self.clients = []
        self.server = None
        self.logger = logging.getLogger("ADSBBroadcaster")

    async def handle_client(self, reader, writer):
        addr = writer.get_extra_info('peername')
        self.logger.info(f"ADS-B Client connected: {addr}")
        self.clients.append(writer)
        try:
            while True:
                await asyncio.sleep(1)
        except:
            pass
        finally:
            if writer in self.clients:
                self.clients.remove(writer)
            try:
                writer.close()
                await writer.wait_closed()
            except:
                pass

    async def broadcast_message(self, msg):
        if not self.clients:
            return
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
        self.logger.info(f"ADS-B Broadcaster on 127.0.0.1:{self.port}")

    def generate_adsb_messages(self, drone):
        now = datetime.utcnow()
        date_str = now.strftime("%Y/%m/%d")
        time_str = now.strftime("%H:%M:%S.%f")[:-3]
        return [
            f"MSG,3,1,1,{drone.icao},1,{date_str},{time_str},{date_str},{time_str},,{int(drone.alt)},,,{drone.lat:.5f},{drone.lon:.5f},,,,,,0",
            f"MSG,4,1,1,{drone.icao},1,{date_str},{time_str},{date_str},{time_str},,,{drone.speed},{drone.heading},,,0,,,0",
            f"MSG,1,1,1,{drone.icao},1,{date_str},{time_str},{date_str},{time_str},{drone.callsign},,,,,,,,,,,0"
        ]

class IntegratedSimulation:
    def __init__(self, num_drones=6):
        self.logger = logging.getLogger("PyBulletSim")
        logging.basicConfig(level=logging.INFO)
        self.num_drones = num_drones
        self.drones = []
        self.adsb_broadcaster = ADSBBroadcaster()

    def setup_pybullet(self):
        p.connect(p.GUI)
        p.setAdditionalSearchPath(pybullet_data.getDataPath())
        p.setGravity(0, 0, -9.81)
        p.loadURDF("plane.urdf", [0, 0, 0])
        p.resetDebugVisualizerCamera(cameraDistance=20, cameraYaw=45, cameraPitch=-30, cameraTargetPosition=[0, 0, 5])
        
        icao_ids = ["A00001", "A00002", "A00003", "A00004", "A00005", "A00006"]
        callsigns = ["DRONE1", "DRONE2", "DRONE3", "DRONE4", "DRONE5", "DRONE6"]
        
        for i in range(self.num_drones):
            start_pos = [
                np.random.uniform(-5, 5),
                np.random.uniform(-5, 5),
                np.random.uniform(3, 7)
            ]
            drone = PyBulletDrone(i, start_pos, icao_ids[i], callsigns[i])
            self.drones.append(drone)
            self.logger.info(f"Drone {i}: {drone.callsign} (ICAO: {drone.icao})")

    async def simulation_loop(self):
        dt = 1.0 / 240.0
        last_adsb_time = time.time()
        last_print_time = time.time()
        
        while True:
            p.stepSimulation()
            
            for drone in self.drones:
                drone.update_physics(dt, self.drones)
            
            # Broadcast ADS-B messages
            if time.time() - last_adsb_time >= 1.0:
                for drone in self.drones:
                    messages = self.adsb_broadcaster.generate_adsb_messages(drone)
                    for msg in messages:
                        await self.adsb_broadcaster.broadcast_message(msg)
                last_adsb_time = time.time()
            
            # Print ADS-B detection info every 2 seconds
            if time.time() - last_print_time >= 2.0:
                print("\n" + "="*100)
                print(f"ADS-B TRAFFIC AWARENESS - {datetime.utcnow().strftime('%H:%M:%S')}")
                print("="*100)
                for drone in self.drones:
                    status = "[COLLISION RISK!]" if drone.collision_risk else "[CLEAR]"
                    print(f"\n{drone.callsign} ({drone.icao}) {status}")
                    print(f"  Position: Lat={drone.lat:.5f}, Lon={drone.lon:.5f}, Alt={int(drone.alt)}ft")
                    print(f"  Heading={drone.heading}°, Speed={drone.speed:.2f}m/s")
                    
                    if drone.nearby_traffic:
                        print(f"  ADS-B Detected: {len(drone.nearby_traffic)} drone(s)")
                        for icao, info in sorted(drone.nearby_traffic.items(), key=lambda x: x[1]['distance']):
                            risk = "⚠️ CLOSE" if info['distance'] < 3.0 else "✓ Safe"
                            print(f"    {risk} {info['callsign']} ({icao}):")
                            print(f"      Distance: {info['distance']:.2f}m | Bearing: {info['bearing']:.0f}° | Rel.Alt: {info['relative_alt']:+.0f}ft")
                            print(f"      Position: Alt={int(info['alt'])}ft | Heading={info['heading']}° | Speed={info['speed']:.2f}m/s")
                    else:
                        print("  ADS-B Detected: No traffic")
                print("="*100)
                last_print_time = time.time()
            
            await asyncio.sleep(dt)

    async def run(self):
        self.logger.info(f"Starting PyBullet ADS-B Simulation with {self.num_drones} drones")
        self.setup_pybullet()
        
        tasks = [
            asyncio.create_task(self.adsb_broadcaster.start()),
            asyncio.create_task(self.simulation_loop())
        ]
        
        try:
            await asyncio.gather(*tasks)
        except KeyboardInterrupt:
            self.logger.info("Shutting down...")
        finally:
            p.disconnect()
            for t in tasks:
                t.cancel()

async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--drones", type=int, default=6)
    args = parser.parse_args()
    
    sim = IntegratedSimulation(args.drones)
    await sim.run()

if __name__ == "__main__":
    asyncio.run(main())
