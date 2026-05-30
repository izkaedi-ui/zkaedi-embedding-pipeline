#!/usr/bin/env python3
"""
Check Running Systems
====================

Check which DeFi systems are actually running.
"""

import subprocess
import psutil
import os
from datetime import datetime

def check_running_systems():
    """Check which systems are running."""
    print("CHECKING RUNNING SYSTEMS")
    print("=" * 50)
    print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Check for Python processes running our scripts
    running_systems = []
    
    for proc in psutil.process_iter(['pid', 'name', 'cmdline']):
        try:
            cmdline = proc.info['cmdline']
            if cmdline and 'python' in cmdline[0].lower():
                for arg in cmdline:
                    if any(script in arg for script in [
                        'testnet_mev_bot.py',
                        'flash_loan_system.py', 
                        'yield_farming_system.py',
                        'testnet_dashboard.py'
                    ]):
                        script_name = os.path.basename(arg)
                        running_systems.append({
                            'pid': proc.info['pid'],
                            'script': script_name,
                            'status': 'RUNNING'
                        })
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    
    if running_systems:
        print("RUNNING SYSTEMS:")
        print("-" * 30)
        for system in running_systems:
            print(f"✅ {system['script']} (PID: {system['pid']})")
        print()
        print(f"Total Running: {len(running_systems)}")
    else:
        print("❌ No DeFi systems are currently running")
        print()
        print("To start systems:")
        print("  python testnet_mev_bot.py")
        print("  python flash_loan_system.py") 
        print("  python yield_farming_system.py")
        print("  python testnet_dashboard.py")
    
    print()
    print("PRODUCTION STATUS:")
    print("-" * 30)
    if len(running_systems) >= 4:
        print("🟢 FULL PRODUCTION - All systems running!")
    elif len(running_systems) > 0:
        print("🟡 PARTIAL PRODUCTION - Some systems running")
    else:
        print("🔴 NO PRODUCTION - No systems running")

if __name__ == "__main__":
    check_running_systems() 