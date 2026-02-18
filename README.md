# ADS-B Companion Computer System for UAVs

This project implements a companion computer software stack for Raspberry Pi 4 that interfaces with a UAV flight controller (PX4/ArduPilot) to provide ADS-B In situational awareness and research-grade ADS-B Out capabilities.

## Directory Structure

- `companion/`: Main Python package.
  - `adsb_in/`: Receiver, Decoder, and Traffic Store.
  - `adsb_out/`: Encoder and Simulator Interface.
  - `mavlink/`: Communication with Flight Controller.
  - `utils/`: Configuration, Geodesic tools, Logging.
- `config/`: Configuration files (JSON).
- `simulation/`: Tools for SITL and synthetic traffic generation.
- `tests/`: Unit tests.
- `pybullet_integrated_sim.py`: PyBullet 3D simulation with 6 drones.
- `pybullet_simulation.py`: Standalone PyBullet + ADS-B broadcaster.
- `test_pybullet.py`: PyBullet installation test.
- `show_network_diagram.py`: Network topology visualization.

## Setup Instructions

### Hardware
1.  **Raspberry Pi 4**: Connect to Flight Controller via UART (e.g., `/dev/ttyAMA0`) or USB.
2.  **RTL-SDR Dongle**: Connect to USB port (for ADS-B In).
3.  **Antenna**: Connect appropriate 1090MHz antenna.

### Software
1.  **OS**: Raspberry Pi OS (Lite recommended).
2.  **Dependencies**:
    ```bash
    sudo apt update
    sudo apt install python3-pip dump1090-fa rtl-sdr
    pip3 install -r requirements.txt
    ```
    *(Note: `dump1090-fa` installation depends on FlightAware repositories or similar).*

3.  **Configuration**:
    Edit `config/default.json` to match your hardware:
    - Set `mavlink.connection_string` to your serial port.
    - Set `adsb_out.enabled` to `false` for normal operation.

## Usage

### Real Mode
Run the main application:
```bash
python3 main.py
```
This will:
1. Connect to local `dump1090` instance on port 30003.
2. Connect to Flight Controller via MAVLink.
3. Forward legitimate traffic to FC as `ADSB_VEHICLE` messages.

### Simulation Mode
For detailed instructions, see [SIMULATION.md](SIMULATION.md).

**Quick Start (Windows):**
Run the helper script in the root folder:
```powershell
.\start_simulation.bat
```

**Alternative (Manual):**
1.  Start SITL (ArduPilot/PX4).
2.  Start Synthetic Traffic Generator (optional):
    ```bash
    python3 simulation/traffic_gen.py
    ```
3.  Run application with simulation config:
    ```bash
    python3 main.py --config config/simulation.json
    ```

### PyBullet 3D Simulation Mode (NEW!)
For a complete 3D physics simulation with 6 autonomous drones, see [PYBULLET_SIMULATION.md](PYBULLET_SIMULATION.md).

**Quick Start:**
```powershell
.\launch_simulation.bat
```
Select option 2 for PyBullet simulation.

**Features:**
- 6 autonomous drones with physics simulation
- Real-time 3D visualization
- Full ADS-B message broadcasting
- Integrated with existing ADS-B receiver and MAVLink
- Easy to customize and extend

**Quick Setup:**
```bash
pip install pybullet numpy
python test_pybullet.py  # Test installation
python pybullet_integrated_sim.py --drones 6  # Run simulation
```

See [QUICKSTART_PYBULLET.md](QUICKSTART_PYBULLET.md) for detailed setup instructions.

## System Architecture

### ADS-B In
- **Reception**: Uses `dump1090` to decode raw RF signals into SBS-1 (CSV) format.
- **Processing**: `AdsbDecoder` parses the stream. `TrafficStore` maintains a state vector for each aircraft, filtering out old data (>60s) and distant traffic.
- **Output**: Valid traffic is converted to MAVLink `ADSB_VEHICLE` messages and sent to the autopilot for avoidance logic.

### ADS-B Out (Research/Simulation Only)
- **Purpose**: To simulate ownship visibility in a networked simulation environment (e.g., multi-agent SITL).
- **Process**: Reads ownship position from MAVLink (`GLOBAL_POSITION_INT`), encodes it into ADS-B DF17/DF18 frames, and transmits over UDP/TCP to a simulation server.
- **Safety**: 
    - Disabled by default.
    - Requires `test_mode: true` in config.
    - DO NOT connect an RF transmitter (e.g., ADALM-PLUTO, HackRF) to this output path in real-world settings.

## Legal & Safety Constraints

> [!WARNING]
> **ADS-B Transmission is strictly regulated.**
> Transmitting ADS-B signals on 1090 MHz without a license and approved avionics is **ILLEGAL** in most jurisdictions (FCC, EASA, etc.) and can interfere with Air Traffic Control.

1.  **Reception Only**: The "ADS-B In" functionality is passive and generally legal worldwide.
2.  **Transmission**: The "ADS-B Out" module in this software is designed for **simulation injection only** (e.g., injecting data into a localized network port for SITL). It does **NOT** interface with RF transmission hardware by default.
3.  **Spoofing Protection**: The system implements basic sanity checks (speed < Mach 3, altitude < 60k ft) but relies on `dump1090` for signal demodulation integrity.
