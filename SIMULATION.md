# ADS-B Simulation Guide

This guide details how to use the built-in simulation capabilities of the ADS-B Companion Computer software.

## Quick Start (Windows)
The easiest way to run the simulation is using the provided batch script in the root directory:

```powershell
.\start_simulation.bat
```

This script automatically:
1.  Navigates to the correct directory.
2.  Launches the application with the `config/simulation.json` configuration.
3.  Starts the internal Traffic Generator.

---

## Manual Execution

If you prefer to run the simulation manually or are on a non-Windows system, follow these steps:

1.  **Open Terminal** and navigate to the `ADS-B-System-main` subdirectory (where `main.py` is located):
    ```bash
    cd ADS-B-System-main
    ```

2.  **Run the Main Application** with the simulation configuration:
    ```bash
    python main.py --config config/simulation.json
    ```

---

## What Happens in Simulation Mode?

When running in `SIMULATION` mode (defined in `config/simulation.json`):

1.  **Internal Traffic Generator**:
    -   The system automatically starts a background task (`simulation/traffic_gen.py`) that acts as a mock ADS-B receiver.
    -   It listens on `localhost:30003` (standard Compressed VRS format port).
    -   It generates 3 simulated aircraft that fly in random patterns:
        -   `UAL123` (High altitude airliner)
        -   `GHOST1` (Low altitude drone/GA)
        -   `TEST02` (Mid altitude)

2.  **ADS-B Receiver**:
    -   The `AdsbReceiver` module connects to `localhost:30003` instead of a physical USB SDR dongle.
    -   It treats the simulated data exactly like real-world RF data.

3.  **MAVLink Injection**:
    -   The system attempts to connect to a flight controller via UDP (`127.0.0.1:14550`) or Serial, as defined in `config/simulation.json`.
    -   If you have a SITL (Software In The Loop) drone simulation running (e.g., ArduPilot SITL or PX4 SITL), the ADS-B traffic will appear on the drone's map.

---

## Configuration (`config/simulation.json`)

You can modify the simulation behavior by editing `config/simulation.json`:

```json
{
    "system": {
        "mode": "SIMULATION",      // Enables traffic generator
        "log_level": "DEBUG"       // Shows more detailed logs
    },
    "adsb_in": {
        "dump1090_host": "127.0.0.1",
        "dump1090_port": 30003     // Port for traffic generator
    },
    "mavlink": {
        "connection_string": "udp:127.0.0.1:14550" // Connects to SITL or GCS
    }
}
```

## Troubleshooting

-   **"No such file or directory"**: Ensure you are running the command from the `ADS-B-System-main` usage directory, NOT the root repository folder. Use `start_simulation.bat` to avoid this.
-   **"Connection refused" (MAVLink)**: This is normal if you don't have a drone simulator (SITL) running. The ADS-B system will keep trying to connect. The simulation is still running; you just won't see the data sent anywhere.
-   **RF Warning**: The simulation intentionally disables real RF output to prevent illegal transmission.
