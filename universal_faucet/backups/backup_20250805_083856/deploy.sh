#!/bin/bash
# Production Deployment Script
# Generated on 2025-08-04T11:09:32.664914

set -e

echo "Starting production deployment..."

# Load configuration
CONFIG_FILE="production_config.json"
if [ ! -f "$CONFIG_FILE" ]; then
    echo "Configuration file not found: $CONFIG_FILE"
    exit 1
fi

# Create systemd services
echo "Installing systemd services..."
for service_file in production_deployment/services/*.service; do
    if [ -f "$service_file" ]; then
        sudo cp "$service_file" /etc/systemd/system/
        sudo systemctl daemon-reload
        echo "Installed: $(basename "$service_file")"
    fi
done

# Start services
echo "Starting services..."
for system in mev_bot flash_loan yield_farming faucet; do
    sudo systemctl enable "$system.service"
    sudo systemctl start "$system.service"
    echo "Started: $system"
done

# Setup monitoring
echo "Setting up monitoring..."
sudo cp production_deployment/monitoring/health_check.py /usr/local/bin/
sudo chmod +x /usr/local/bin/health_check.py

# Create cron job for health checks
echo "*/5 * * * * /usr/local/bin/health_check.py" | sudo crontab -

echo "Production deployment completed!"
echo "Monitor systems with: sudo systemctl status <service-name>"
echo "Check health with: /usr/local/bin/health_check.py"
