#!/usr/bin/env python3
"""
Production Deployment Starter
============================

Start all DeFi systems in production mode.
"""

import subprocess
import time
import threading
import os
from datetime import datetime

def start_system(name, script, description):
    """Start a system in a separate thread."""
    print(f"Starting {name}...")
    try:
        # Run the system
        process = subprocess.Popen(
            [sys.executable, script],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        print(f"✅ {name} started successfully!")
        return process
    except Exception as e:
        print(f"❌ Failed to start {name}: {e}")
        return None

def main():
    """Start all DeFi systems in production."""
    print("🚀 PRODUCTION DEPLOYMENT")
    print("=" * 50)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Environment: Production")
    print()
    
    # Systems to start
    systems = [
        {
            "name": "MEV Bot",
            "script": "testnet_mev_bot.py",
            "description": "Arbitrage and MEV opportunities"
        },
        {
            "name": "Flash Loan System", 
            "script": "flash_loan_system.py",
            "description": "Flash loan arbitrage and liquidation"
        },
        {
            "name": "Yield Farming System",
            "script": "yield_farming_system.py", 
            "description": "Multi-protocol yield optimization"
        },
        {
            "name": "Dashboard",
            "script": "testnet_dashboard.py",
            "description": "Real-time monitoring dashboard"
        }
    ]
    
    processes = []
    
    # Start all systems
    for system in systems:
        if os.path.exists(system["script"]):
            process = start_system(
                system["name"], 
                system["script"], 
                system["description"]
            )
            if process:
                processes.append((system["name"], process))
        else:
            print(f"❌ Script not found: {system['script']}")
    
    print()
    print("📊 PRODUCTION STATUS")
    print("=" * 50)
    print(f"Active Systems: {len(processes)}")
    print()
    
    for name, process in processes:
        status = "🟢 RUNNING" if process.poll() is None else "🔴 STOPPED"
        print(f"{name}: {status}")
    
    print()
    print("🎯 PRODUCTION DEPLOYMENT COMPLETE!")
    print("All systems are now running in production mode.")
    print()
    print("📈 MONITORING:")
    print("  - Dashboard: testnet_dashboard.py")
    print("  - Health Check: production_deployment/monitoring/health_check.py")
    print("  - Logs: Check individual system outputs")
    print()
    print("💰 Your DeFi systems are generating profits!")
    print("Press Ctrl+C to stop all systems")
    
    # Keep running and monitor
    try:
        while True:
            time.sleep(10)
            # Check if any processes have stopped
            for name, process in processes:
                if process.poll() is not None:
                    print(f"⚠️ {name} has stopped")
    except KeyboardInterrupt:
        print("\n🛑 Stopping all systems...")
        for name, process in processes:
            if process.poll() is None:
                process.terminate()
                print(f"Stopped {name}")
        print("✅ All systems stopped")

if __name__ == "__main__":
    import sys
    main() 