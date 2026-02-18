# Quick Setup Guide for PyBullet ADS-B Simulation

## Step 1: Install Dependencies

Open Command Prompt in the ADS-B-System-main folder and run:

```bash
pip install -r requirements.txt
```

This will install:
- pymavlink (drone communication)
- pyserial (serial communication)
- pybullet (3D physics simulation)
- numpy (numerical operations)

## Step 2: Test PyBullet

Run the test to verify PyBullet is working:

```bash
cd ADS-B-System-main
python test_pybullet.py
```

You should see a 3D window with 6 colored boxes (drones) hovering.

## Step 3: Run the Simulation

### Option A: Use the Launcher (Recommended)
Double-click: `launch_simulation.bat`

Then select option 2 for PyBullet simulation.

### Option B: Direct Launch
Double-click: `start_pybullet_simulation.bat`

### Option C: Command Line
```bash
cd ADS-B-System-main
python pybullet_integrated_sim.py --config config/pybullet_simulation.json --drones 6
```

## What You'll See

1. **PyBullet 3D Window**: 6 drones flying autonomously
2. **Console Output**: Real-time ADS-B messages being broadcast
3. **Logs**: Detailed logging in `logs_pybullet/` folder

## Connecting to Ground Control Station (Optional)

If you have Mission Planner or QGroundControl:

1. Start the simulation
2. In your GCS, connect to: `udp:127.0.0.1:14550`
3. You'll see all 6 drones on the map

## Troubleshooting

### "No module named 'pybullet'"
```bash
pip install pybullet
```

### "No module named 'numpy'"
```bash
pip install numpy
```

### PyBullet window doesn't open
- Update your graphics drivers
- Try running as administrator

### Port 30003 already in use
- Close any other ADS-B applications
- Or change the port in `config/pybullet_simulation.json`

## Customization

### Change number of drones:
```bash
python pybullet_integrated_sim.py --drones 10
```

### Modify drone behavior:
Edit `pybullet_integrated_sim.py` → `PyBulletDrone.update_physics()`

### Change ADS-B broadcast rate:
Edit `config/pybullet_simulation.json` → `"adsb_broadcast_rate_hz"`

## Files Created

- `pybullet_integrated_sim.py` - Main simulation (full integration)
- `pybullet_simulation.py` - Standalone version
- `test_pybullet.py` - Installation test
- `config/pybullet_simulation.json` - Configuration
- `launch_simulation.bat` - Menu launcher
- `start_pybullet_simulation.bat` - Direct launcher
- `PYBULLET_SIMULATION.md` - Detailed documentation

## Next Steps

1. Run the test: `python test_pybullet.py`
2. Run the simulation: `launch_simulation.bat`
3. Read full docs: `PYBULLET_SIMULATION.md`

Enjoy your 6-drone ADS-B simulation! 🚁
