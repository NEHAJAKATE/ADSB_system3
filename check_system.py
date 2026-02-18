"""
System Status Checker for PyBullet ADS-B Simulation
Checks if all dependencies are installed and ready
"""

import sys
import importlib

def check_module(module_name, package_name=None):
    """Check if a Python module is installed"""
    if package_name is None:
        package_name = module_name
    
    try:
        importlib.import_module(module_name)
        print(f"✓ {package_name:<20} - Installed")
        return True
    except ImportError:
        print(f"✗ {package_name:<20} - NOT FOUND")
        return False

def check_files():
    """Check if required files exist"""
    import os
    
    files = [
        "pybullet_integrated_sim.py",
        "pybullet_simulation.py",
        "test_pybullet.py",
        "config/pybullet_simulation.json",
        "companion/adsb_in/receiver.py",
        "companion/adsb_out/simulator.py",
        "companion/mavlink/link.py",
    ]
    
    print("\n" + "="*60)
    print("FILE CHECK")
    print("="*60)
    
    all_exist = True
    for file in files:
        if os.path.exists(file):
            print(f"✓ {file}")
        else:
            print(f"✗ {file} - MISSING")
            all_exist = False
    
    return all_exist

def main():
    print("\n" + "="*60)
    print(" "*15 + "SYSTEM STATUS CHECK")
    print("="*60)
    print("\nPython Version:", sys.version.split()[0])
    print()
    
    print("="*60)
    print("DEPENDENCY CHECK")
    print("="*60)
    
    modules = [
        ("pybullet", "pybullet"),
        ("numpy", "numpy"),
        ("pymavlink", "pymavlink"),
        ("serial", "pyserial"),
        ("asyncio", "asyncio"),
    ]
    
    all_installed = True
    for module, package in modules:
        if not check_module(module, package):
            all_installed = False
    
    files_ok = check_files()
    
    print("\n" + "="*60)
    print("SUMMARY")
    print("="*60)
    
    if all_installed and files_ok:
        print("✓ All dependencies installed")
        print("✓ All required files present")
        print("\nYou're ready to run the simulation!")
        print("\nNext steps:")
        print("  1. Test PyBullet: python test_pybullet.py")
        print("  2. Run simulation: launch_simulation.bat")
        print("  3. Or direct: python pybullet_integrated_sim.py")
    else:
        print("\n⚠ Some dependencies or files are missing")
        print("\nTo install missing dependencies:")
        print("  pip install -r requirements.txt")
        print("\nOr install individually:")
        if not all_installed:
            print("  pip install pybullet numpy pymavlink pyserial")
    
    print("\n" + "="*60)
    print("\nFor help, see:")
    print("  - QUICKSTART_PYBULLET.md")
    print("  - PYBULLET_SIMULATION.md")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
