
import asyncio
import logging
import signal
import sys
from companion.utils.config import ConfigLoader
from companion.utils.logger import setup_logger
from companion.adsb_in.traffic import TrafficStore
from companion.adsb_in.receiver import AdsbReceiver
from companion.adsb_out.simulator import AdsbSimulator
from companion.mavlink.link import MavlinkInterface
from simulation.traffic_gen import TrafficGenerator

import argparse

async def main():
    # 0. Parse Args
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="config/default.json", help="Path to config file")
    args = parser.parse_args()

    # 1. Setup
    config_loader = ConfigLoader(args.config)
    # Configure root logger to capture all module logs
    logger = setup_logger("", config_loader.get("system", "log_dir", "logs"))
    logger.info("Starting ADS-B Companion System...")

    # 2. Initialize Components
    traffic_store = TrafficStore(config_loader)
    
    adsb_receiver = AdsbReceiver(config_loader, traffic_store)
    
    adsb_simulator = AdsbSimulator(config_loader)
    adsb_simulator.start() # Sync start (socket creation)
    
    mavlink_interface = MavlinkInterface(config_loader, traffic_store)

    # 3. Create Tasks
    tasks = [
        asyncio.create_task(adsb_receiver.run()),
        asyncio.create_task(mavlink_interface.run())
        # adsb_simulator relies on external calls or a separate task if we want it to beacon periodically
        # Currently simulator.broadcast_position is not called by anyone!
        # Let's add a periodic beacon task here for ADS-B Out
    ]
    
    # Check for Simulation Mode
    if config_loader.get("system", "mode") == "SIMULATION":
        logger.info("Running in SIMULATION mode -> Starting internal Traffic Generator")
        traffic_gen = TrafficGenerator(host='127.0.0.1', port=30003)
        tasks.append(asyncio.create_task(traffic_gen.run()))

    async def adsb_out_loop():
        while True:
            # Construct dummy position for now, or read from MAVLink ownship pos?
            # Ideally, we read ownship pos from TrafficStore (updated by MAVLink)
            # and broadcast that.
            if traffic_store.ownship["lat"] is not None:
                # ADS-B Out expects Alt in feet? Encoder: (alt+1000)/25. 
                # TrafficStore ownship alt is in meters (from mavlink).
                alt_m = traffic_store.ownship["alt"]
                alt_ft = int(alt_m * 3.28084) if alt_m else 0
                
                adsb_simulator.broadcast_position(
                    traffic_store.ownship["lat"],
                    traffic_store.ownship["lon"],
                    alt_ft,
                    traffic_store.ownship["heading"],
                    traffic_store.ownship["speed"]
                )
            await asyncio.sleep(1.0)

    if config_loader.get("adsb_out", "enabled"):
        tasks.append(asyncio.create_task(adsb_out_loop()))

    # 4. Handle Shutdown
    loop = asyncio.get_running_loop()
    stop_event = asyncio.Event()
    
    def signal_handler():
        logger.info("Shutdown signal received...")
        stop_event.set()

    # Windows doesn't support add_signal_handler for SIGINT effectively in loop
    # But usually needed for graceful shutdown on Linux
    try:
        loop.add_signal_handler(signal.SIGINT, signal_handler)
        loop.add_signal_handler(signal.SIGTERM, signal_handler)
    except NotImplementedError:
        pass # Windows

    # 5. Run until stop
    # On Windows, we might need a simpler wait logic
    try:
        # await stop_event.wait() 
        # Since windows won't trigger signal handler easily in some environments
        await asyncio.gather(*tasks) 
    except asyncio.CancelledError:
        pass
    except KeyboardInterrupt:
        logger.info("Keyboard Interrupt.")
    finally:
        logger.info("Cleaning up...")
        adsb_simulator.close()
        # Cancel all tasks
        for t in tasks:
            t.cancel()
        logger.info("Shutdown complete.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
