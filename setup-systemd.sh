#!/bin/bash
set -e

# Get the absolute path of this script's directory (repository root)
PROJECT_HOME="$(cd "$(dirname "$0")" && pwd)"

echo "Setting up systemd service with PROJECT_HOME=$PROJECT_HOME"

# Replace the template with actual paths
sed -e "s|Environment=PROJECT_HOME=.*|Environment=PROJECT_HOME=$PROJECT_HOME|" \
    -e "s|\${PROJECT_HOME}|$PROJECT_HOME|g" \
    "$PROJECT_HOME/systemd/recorder.service" | \
    sudo tee /etc/systemd/system/recorder.service > /dev/null

# Reload systemd and enable the service
sudo systemctl daemon-reload
echo "Service installed successfully"
echo "To start the service, run:"
echo "  sudo systemctl start recorder.service"
echo ""
echo "To enable auto-start on boot, run:"
echo "  sudo systemctl enable recorder.service"
echo ""
echo "To check the status, run:"
echo "  sudo systemctl status recorder.service"
