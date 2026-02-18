# PyBullet ADS-B Simulation with 6 Drones

This simulation integrates PyBullet physics engine with the ADS-B system to visualize and test 6 drones broadcasting ADS-B messages in real-time.

## Features

- **6 Autonomous Drones**: Each drone flies independently with random waypoint navigation
- **3D Visualization**: Real-time PyBullet GUI showing drone movements
- **ADS-B Broadcasting**: Each drone broadcasts position, velocity, and identification messages
- **Full System Integration**: Connects with existing ADS-B receiver and MAVLink components
- **Realistic Physics**: PyBullet physics simulation for drone movement

## Quick Start

### Windows
```bash
start_pybullet_simulation.bat
```

### Manual Start
```bash
cd ADS-B-System-main
python pybullet_integrated_sim.py --config config/pybullet_simulation.json --drones 6
```

## Installation

Install required dependencies:
```bash
pip install -r requirements.txt
```

Required packages:
- pybullet
- numpy
- pymavlink
- pyserial

## How It Works

### 1. PyBullet Simulation
- Creates 6 drone objects with physics bodies
- Each drone navigates to random waypoints
- Updates position, velocity, and orientation at 240 Hz

### 2. ADS-B Broadcasting
- Each drone has unique ICAO address (A00001-A00006)
- Broadcasts SBS-1 format messages at 1 Hz:
  - MSG,1: Identification (callsign)
  - MSG,3: Position (lat, lon, altitude)
  - MSG,4: Velocity (speed, heading)

### 3. System Integration
- ADS-B Broadcaster serves on localhost:30003
- ADS-B Receiver connects and processes messages
- MAVLink Interface forwards traffic to flight controller/GCS
- Traffic Store maintains all aircraft states

## Drone Configuration

| Drone | ICAO   | Callsign | Start Altitude |
|-------|--------|----------|----------------|
| 0     | A00001 | DRONE1   | 100 ft         |
| 1     | A00002 | DRONE2   | 150 ft         |
| 2     | A00003 | DRONE3   | 200 ft         |
| 3     | A00004 | DRONE4   | 250 ft         |
| 4     | A00005 | DRONE5   | 300 ft         |
| 5     | A00006 | DRONE6   | 350 ft         |

## Configuration

Edit `config/pybullet_simulation.json`:

```json
{
    "simulation": {
        "num_drones": 6,
        "update_rate_hz": 240,
        "adsb_broadcast_rate_hz": 1
    }
}
```

## Viewing the Simulation

1. **PyBullet GUI**: 3D visualization of drones flying
2. **Console Logs**: Real-time ADS-B message broadcasting
3. **MAVLink GCS**: Connect Mission Planner/QGroundControl to udp:127.0.0.1:14550

## Customization

### Change Number of Drones
```bash
python pybullet_integrated_sim.py --drones 10
```

### Modify Flight Behavior
Edit `PyBulletDrone.update_physics()` in `pybullet_integrated_sim.py`

### Adjust ADS-B Rate
Modify `last_adsb_time` check in `simulation_loop()`

## Troubleshooting

- **PyBullet window not showing**: Check GPU drivers
- **No ADS-B messages**: Verify port 30003 is not in use
- **MAVLink connection failed**: Normal if no GCS/SITL running
- **Import errors**: Run `pip install -r requirements.txt`

## Architecture

```
PyBullet Drones (6x)
    ↓ (physics update 240Hz)
ADS-B Broadcaster
    ↓ (SBS-1 messages 1Hz)
localhost:30003
    ↓
ADS-B Receiver → Traffic Store → MAVLink Interface → GCS/SITL
```

## Files

- `pybullet_integrated_sim.py`: Main simulation with full integration
- `pybullet_simulation.py`: Standalone PyBullet + ADS-B broadcaster
- `config/pybullet_simulation.json`: Configuration file
- `start_pybullet_simulation.bat`: Windows launcher

## Notes

- Simulation runs in real-time with physics
- Each drone autonomously navigates to random waypoints
- ADS-B messages follow standard SBS-1 BaseStation format
- Compatible with existing ADS-B system components
