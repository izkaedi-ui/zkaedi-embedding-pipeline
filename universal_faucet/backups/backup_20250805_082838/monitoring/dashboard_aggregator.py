#!/usr/bin/env python3
"""
Dashboard Aggregator
===================

Aggregate all system dashboards into a unified view
"""

import os
import json
from datetime import datetime

def aggregate_dashboards():
    """Aggregate all dashboard data"""
    dashboards = [
        "mev_bot_dashboard.html",
        "flash_loan_dashboard.html", 
        "yield_farming_dashboard.html"
    ]
    
    aggregated_data = {
        "timestamp": datetime.now().isoformat(),
        "systems": {}
    }
    
    for dashboard in dashboards:
        if os.path.exists(dashboard):
            aggregated_data["systems"][dashboard.replace("_dashboard.html", "")] = {
                "status": "active",
                "last_updated": datetime.now().isoformat()
            }
    
    # Save aggregated data
    with open("aggregated_dashboard.json", "w") as f:
        json.dump(aggregated_data, f, indent=2)
    
    return aggregated_data

if __name__ == "__main__":
    aggregate_dashboards()
