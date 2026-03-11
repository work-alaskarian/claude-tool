#!/bin/bash
# PM2 Background Service Stop Script for Linux/macOS

echo "========================================"
echo "Stop MCP Server Background Services"
echo "========================================"
echo

# Stop all PM2 services
pm2 stop all
echo "[OK] PM2 services stopped"

# Optionally delete services
read -p "Delete services from PM2? (yes/no): " delete
if [ "$delete" = "yes" ]; then
    pm2 delete all
    pm2 save
    echo "[OK] PM2 services deleted"
fi
