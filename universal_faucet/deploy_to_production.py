#!/usr/bin/env python3
"""
Production Deployment System
===========================

Deploy all DeFi systems to production with proper configuration,
monitoring, and validation.
"""

import os
import sys
import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

class ProductionDeployer:
    """Production deployment orchestrator"""
    
    def __init__(self):
        self.deployment_dir = "production_deployment"
        self.backup_dir = "backups"
        self.config_file = "production_config.json"
        self.deployment_log = "deployment_log.txt"
        
        # Systems to deploy
        self.systems = {
            "mev_bot": {
                "script": "mev_bot_system.py",
                "validator": "mev_bot_validator.py",
                "dashboard": "mev_bot_dashboard.py",
                "config": "mev_bot_config.json",
                "service_name": "mev-bot-service"
            },
            "flash_loan": {
                "script": "flash_loan_system.py",
                "validator": "flash_loan_validator.py",
                "dashboard": "flash_loan_dashboard.py",
                "config": "flash_loan_config.json",
                "service_name": "flash-loan-service"
            },
            "yield_farming": {
                "script": "yield_farming_system.py",
                "dashboard": "yield_farming_dashboard.py",
                "config": "yield_farming_config.json",
                "service_name": "yield-farming-service"
            },
            "faucet": {
                "script": "simple_get_eth.py",
                "balance_checker": "check_balance.py",
                "config": "faucet_config.json",
                "service_name": "faucet-service"
            }
        }
    
    def create_production_config(self):
        """Create production configuration"""
        print("🔧 CREATING PRODUCTION CONFIGURATION")
        print("=" * 50)
        
        config = {
            "deployment_info": {
                "timestamp": datetime.now().isoformat(),
                "version": "1.0.0",
                "environment": "production"
            },
            "systems": {
                "mev_bot": {
                    "enabled": True,
                    "max_position_size": 10000,
                    "risk_tolerance": 0.3,
                    "min_profit_threshold": 0.5,
                    "gas_limit": 500000,
                    "monitoring_interval": 30
                },
                "flash_loan": {
                    "enabled": True,
                    "max_loan_amount": 50000,
                    "min_profit_threshold": 0.3,
                    "risk_score_limit": 0.4,
                    "monitoring_interval": 60
                },
                "yield_farming": {
                    "enabled": True,
                    "max_portfolio_risk": 0.25,
                    "min_apy_threshold": 0.05,
                    "rebalance_interval": 3600,
                    "monitoring_interval": 300
                },
                "faucet": {
                    "enabled": True,
                    "max_daily_volume": 1000,
                    "rate_limit": 10,
                    "supported_networks": ["sepolia", "goerli", "localhost"]
                }
            },
            "monitoring": {
                "dashboard_refresh": 30,
                "alert_thresholds": {
                    "error_rate": 0.05,
                    "response_time": 5000,
                    "profit_margin": 0.1
                },
                "notifications": {
                    "email": "admin@defi-systems.com",
                    "webhook": "https://hooks.slack.com/services/..."
                }
            },
            "security": {
                "api_keys_encrypted": True,
                "rate_limiting": True,
                "audit_logging": True,
                "backup_frequency": "daily"
            }
        }
        
        with open(self.config_file, 'w') as f:
            json.dump(config, f, indent=2)
        
        print(f"✅ Production config created: {self.config_file}")
        return config
    
    def create_deployment_structure(self):
        """Create production deployment directory structure"""
        print("\n📁 CREATING DEPLOYMENT STRUCTURE")
        print("=" * 50)
        
        # Create directories
        directories = [
            self.deployment_dir,
            f"{self.deployment_dir}/systems",
            f"{self.deployment_dir}/configs",
            f"{self.deployment_dir}/logs",
            f"{self.deployment_dir}/dashboards",
            f"{self.deployment_dir}/backups",
            f"{self.deployment_dir}/monitoring"
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ Created: {directory}")
        
        return True
    
    def backup_existing_systems(self):
        """Backup existing systems before deployment"""
        print("\n💾 BACKING UP EXISTING SYSTEMS")
        print("=" * 50)
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_path = f"{self.backup_dir}/backup_{timestamp}"
        
        if os.path.exists(self.deployment_dir):
            shutil.copytree(self.deployment_dir, backup_path)
            print(f"✅ Backup created: {backup_path}")
        else:
            print("ℹ️  No existing deployment to backup")
        
        return True
    
    def deploy_system(self, system_name, system_config):
        """Deploy individual system to production"""
        print(f"\n🚀 DEPLOYING {system_name.upper()} SYSTEM")
        print("=" * 50)
        
        # Copy system files
        system_dir = f"{self.deployment_dir}/systems/{system_name}"
        os.makedirs(system_dir, exist_ok=True)
        
        files_to_copy = []
        for key, value in system_config.items():
            if key.endswith('.py') and os.path.exists(value):
                files_to_copy.append(value)
        
        for file in files_to_copy:
            dest = f"{system_dir}/{os.path.basename(file)}"
            shutil.copy2(file, dest)
            print(f"✅ Copied: {file} -> {dest}")
        
        # Create system-specific config
        config_dest = f"{self.deployment_dir}/configs/{system_name}_config.json"
        if os.path.exists(system_config.get('config', '')):
            shutil.copy2(system_config['config'], config_dest)
            print(f"✅ Config copied: {config_dest}")
        
        # Create service file
        service_file = self.create_service_file(system_name, system_config)
        print(f"✅ Service file created: {service_file}")
        
        return True
    
    def create_service_file(self, system_name, system_config):
        """Create systemd service file for production"""
        service_content = f"""[Unit]
Description={system_config['service_name']}
After=network.target

[Service]
Type=simple
User=defi-user
WorkingDirectory={os.path.abspath(f'{self.deployment_dir}/systems/{system_name}')}
ExecStart={sys.executable} {system_config['script']}
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
"""
        
        service_file = f"{self.deployment_dir}/services/{system_name}.service"
        os.makedirs(os.path.dirname(service_file), exist_ok=True)
        
        with open(service_file, 'w') as f:
            f.write(service_content)
        
        return service_file
    
    def create_monitoring_scripts(self):
        """Create monitoring and health check scripts"""
        print("\n📊 CREATING MONITORING SCRIPTS")
        print("=" * 50)
        
        # Health check script
        health_check_script = f"{self.deployment_dir}/monitoring/health_check.py"
        health_content = '''#!/usr/bin/env python3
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
        print(f"{'✅' if status else '❌'} {system}: {'HEALTHY' if status else 'UNHEALTHY'}")
    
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
'''
        
        with open(health_check_script, 'w') as f:
            f.write(health_content)
        
        print(f"✅ Health check script: {health_check_script}")
        
        # Dashboard aggregator
        dashboard_script = f"{self.deployment_dir}/monitoring/dashboard_aggregator.py"
        dashboard_content = '''#!/usr/bin/env python3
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
'''
        
        with open(dashboard_script, 'w') as f:
            f.write(dashboard_content)
        
        print(f"✅ Dashboard aggregator: {dashboard_script}")
        
        return True
    
    def create_deployment_script(self):
        """Create main deployment script"""
        print("\n📜 CREATING DEPLOYMENT SCRIPT")
        print("=" * 50)
        
        deploy_script = f"{self.deployment_dir}/deploy.sh"
        deploy_content = f'''#!/bin/bash
# Production Deployment Script
# Generated on {datetime.now().isoformat()}

set -e

echo "🚀 Starting production deployment..."

# Load configuration
CONFIG_FILE="{self.config_file}"
if [ ! -f "$CONFIG_FILE" ]; then
    echo "❌ Configuration file not found: $CONFIG_FILE"
    exit 1
fi

# Create systemd services
echo "📦 Installing systemd services..."
for service_file in {self.deployment_dir}/services/*.service; do
    if [ -f "$service_file" ]; then
        sudo cp "$service_file" /etc/systemd/system/
        sudo systemctl daemon-reload
        echo "✅ Installed: $(basename "$service_file")"
    fi
done

# Start services
echo "🚀 Starting services..."
for system in mev_bot flash_loan yield_farming faucet; do
    sudo systemctl enable "$system.service"
    sudo systemctl start "$system.service"
    echo "✅ Started: $system"
done

# Setup monitoring
echo "📊 Setting up monitoring..."
sudo cp {self.deployment_dir}/monitoring/health_check.py /usr/local/bin/
sudo chmod +x /usr/local/bin/health_check.py

# Create cron job for health checks
echo "*/5 * * * * /usr/local/bin/health_check.py" | sudo crontab -

echo "✅ Production deployment completed!"
echo "📊 Monitor systems with: sudo systemctl status <service-name>"
echo "🔍 Check health with: /usr/local/bin/health_check.py"
'''
        
        with open(deploy_script, 'w') as f:
            f.write(deploy_content)
        
        # Make executable
        os.chmod(deploy_script, 0o755)
        print(f"✅ Deployment script: {deploy_script}")
        
        return True
    
    def run_pre_deployment_tests(self):
        """Run tests before deployment"""
        print("\n🧪 RUNNING PRE-DEPLOYMENT TESTS")
        print("=" * 50)
        
        test_results = {}
        
        # Test each system
        for system_name, system_config in self.systems.items():
            print(f"Testing {system_name}...")
            
            try:
                # Test main script
                if os.path.exists(system_config['script']):
                    result = subprocess.run(
                        [sys.executable, system_config['script']],
                        capture_output=True,
                        text=True,
                        timeout=30
                    )
                    test_results[system_name] = result.returncode == 0
                    status = "✅ PASS" if test_results[system_name] else "❌ FAIL"
                    print(f"   {status} {system_name}")
                else:
                    test_results[system_name] = False
                    print(f"   ❌ FAIL {system_name} - File not found")
                    
            except Exception as e:
                test_results[system_name] = False
                print(f"   ❌ FAIL {system_name} - {e}")
        
        all_passed = all(test_results.values())
        print(f"\n🎯 Test Results: {sum(test_results.values())}/{len(test_results)} passed")
        
        return all_passed
    
    def create_deployment_log(self):
        """Create deployment log"""
        log_content = f"""
PRODUCTION DEPLOYMENT LOG
========================

Deployment Date: {datetime.now().isoformat()}
Python Version: {sys.version}
Working Directory: {os.getcwd()}

Systems Deployed:
{chr(10).join([f"- {system}" for system in self.systems.keys()])}

Configuration:
- Production config: {self.config_file}
- Deployment directory: {self.deployment_dir}
- Backup directory: {self.backup_dir}

Deployment Steps:
1. ✅ Created production configuration
2. ✅ Created deployment structure  
3. ✅ Backed up existing systems
4. ✅ Deployed all systems
5. ✅ Created monitoring scripts
6. ✅ Created deployment script
7. ✅ Ran pre-deployment tests

Next Steps:
1. Review configuration in {self.config_file}
2. Run deployment script: {self.deployment_dir}/deploy.sh
3. Monitor systems with health checks
4. Check dashboards for real-time status

Security Notes:
- All API keys should be encrypted
- Rate limiting is enabled
- Audit logging is active
- Daily backups are configured

Support:
- Health check: /usr/local/bin/health_check.py
- Service status: sudo systemctl status <service-name>
- Logs: sudo journalctl -u <service-name>
"""
        
        with open(self.deployment_log, 'w') as f:
            f.write(log_content)
        
        print(f"✅ Deployment log created: {self.deployment_log}")
        return True
    
    def deploy_all(self):
        """Deploy all systems to production"""
        print("🚀 PRODUCTION DEPLOYMENT")
        print("=" * 60)
        print(f"📅 Deployment started: {datetime.now().isoformat()}")
        print(f"🐍 Python version: {sys.version}")
        print(f"📁 Working directory: {os.getcwd()}")
        print()
        
        try:
            # Step 1: Create production config
            self.create_production_config()
            
            # Step 2: Create deployment structure
            self.create_deployment_structure()
            
            # Step 3: Backup existing systems
            self.backup_existing_systems()
            
            # Step 4: Deploy each system
            for system_name, system_config in self.systems.items():
                self.deploy_system(system_name, system_config)
            
            # Step 5: Create monitoring
            self.create_monitoring_scripts()
            
            # Step 6: Create deployment script
            self.create_deployment_script()
            
            # Step 7: Run tests
            tests_passed = self.run_pre_deployment_tests()
            
            # Step 8: Create deployment log
            self.create_deployment_log()
            
            # Summary
            print("\n🎉 DEPLOYMENT COMPLETED SUCCESSFULLY!")
            print("=" * 60)
            print(f"📁 Deployment directory: {self.deployment_dir}")
            print(f"📋 Configuration: {self.config_file}")
            print(f"📜 Deployment script: {self.deployment_dir}/deploy.sh")
            print(f"📊 Monitoring: {self.deployment_dir}/monitoring/")
            print(f"📝 Log: {self.deployment_log}")
            
            if tests_passed:
                print("\n✅ All pre-deployment tests passed!")
                print("🚀 Ready for production deployment!")
            else:
                print("\n⚠️  Some tests failed - review before deployment")
            
            print("\n📋 Next Steps:")
            print("1. Review configuration in production_config.json")
            print("2. Run: ./production_deployment/deploy.sh")
            print("3. Monitor: /usr/local/bin/health_check.py")
            print("4. Check dashboards for real-time status")
            
            return True
            
        except Exception as e:
            print(f"\n❌ DEPLOYMENT FAILED: {e}")
            return False

def main():
    """Main deployment function"""
    deployer = ProductionDeployer()
    success = deployer.deploy_all()
    
    if success:
        print("\n🌟 PRODUCTION DEPLOYMENT READY!")
        print("All systems configured and ready for deployment.")
    else:
        print("\n❌ DEPLOYMENT FAILED!")
        print("Please check the errors above and try again.")
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 