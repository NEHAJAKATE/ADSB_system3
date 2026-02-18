import pybullet as p
import pybullet_data
import time
import numpy as np

print("Testing PyBullet Installation...")

# Connect to PyBullet
physicsClient = p.connect(p.GUI)
p.setAdditionalSearchPath(pybullet_data.getDataPath())
p.setGravity(0, 0, -9.81)

# Load ground plane
planeId = p.loadURDF("plane.urdf")

# Create 6 test drones
drones = []
colors = [[1,0,0,1], [0,1,0,1], [0,0,1,1], [1,1,0,1], [1,0,1,1], [0,1,1,1]]

for i in range(6):
    x = (i % 3) * 3 - 3
    y = (i // 3) * 3 - 1.5
    z = 5
    
    droneId = p.createMultiBody(
        baseMass=1.0,
        baseCollisionShapeIndex=p.createCollisionShape(p.GEOM_BOX, halfExtents=[0.2, 0.2, 0.05]),
        baseVisualShapeIndex=p.createVisualShape(p.GEOM_BOX, halfExtents=[0.2, 0.2, 0.05], rgbaColor=colors[i]),
        basePosition=[x, y, z]
    )
    drones.append(droneId)
    print(f"Created Drone {i+1} at position ({x}, {y}, {z})")

# Set camera
p.resetDebugVisualizerCamera(cameraDistance=15, cameraYaw=45, cameraPitch=-30, cameraTargetPosition=[0, 0, 5])

print("\nSimulation running... Press Ctrl+C to stop")
print("You should see 6 colored boxes (drones) in the PyBullet window")

# Run simulation
try:
    for step in range(2400):  # 10 seconds at 240Hz
        p.stepSimulation()
        
        # Make drones hover with slight movement
        for i, droneId in enumerate(drones):
            offset = np.sin(step * 0.01 + i) * 0.5
            p.resetBaseVelocity(droneId, linearVelocity=[offset * 0.1, 0, 0])
        
        time.sleep(1./240.)
        
        if step % 240 == 0:
            print(f"Simulation time: {step/240:.1f}s")
            
except KeyboardInterrupt:
    print("\nStopping simulation...")

p.disconnect()
print("Test completed successfully!")
