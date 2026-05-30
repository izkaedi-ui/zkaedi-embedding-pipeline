#!/usr/bin/env python3
"""
Production Health Check
=====================

Monitor all deployed systems and report status
"""

import requests
import json
import time
from datetime import datetime

def check_system_health(system_name, endpoint):
    """Check individual system health"""
    try:
        response = requests.get(f"{endpoint}/health", timeout=10)
        return response.status_code == 200
    except:
        return False

def main():
    systems = {
        "mev_bot": "http://localhost:8001",
        "flash_loan": "http://localhost:8002", 
        "yield_farming": "http://localhost:8003",
        "faucet": "http://localhost:8000"
    }
    
    health_status = {}
    
    for system, endpoint in systems.items():
        status = check_system_health(system, endpoint)
        health_status[system] = status
        print(f"{'PASS' if status else 'FAIL'} {system}: {'HEALTHY' if status else 'UNHEALTHY'}")
    
    # Save health report
    with open("health_report.json", "w") as f:
        json.dump({
            "timestamp": datetime.now().isoformat(),
            "systems": health_status
        }, f, indent=2)
    
    return all(health_status.values())

if __name__ == "__main__":
    success = main()
    exit(0 if success else 1)
