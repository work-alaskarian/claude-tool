#!/bin/bash
# PM2 Background Service Launcher for Linux/macOS
# This script starts MCP servers using PM2 in background

echo "========================================"
echo "MCP Server Background Service (PM2)"
echo "========================================"
echo

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    echo "[FAIL] Node.js is not installed"
    echo "Please install Node.js from https://nodejs.org/"
    exit 1
fi

# Check if PM2 is installed
if ! command -v pm2 &> /dev/null; then
    echo "[INFO] PM2 is not installed. Installing PM2..."
    sudo npm install -g pm2
    if [ $? -ne 0 ]; then
        echo "[FAIL] Failed to install PM2"
        exit 1
    fi
fi

# Check if ecosystem file exists
if [ ! -f "ecosystem.config.cjs" ]; then
    echo "[INFO] PM2 ecosystem file not found. Please run install_mcp.sh first."
    exit 1
fi

# Make Python files executable
chmod +x working/*.py 2>/dev/null

# Start PM2 services
echo "[OK] Starting MCP servers with PM2..."
pm2 start ecosystem.config.cjs

if [ $? -eq 0 ]; then
    echo "[OK] MCP servers started successfully"
    echo
    echo "To view status:"
    echo "  pm2 status"
    echo
    echo "To view logs:"
    echo "  pm2 logs"
    echo
    echo "To stop services:"
    echo "  pm2 stop all"
    echo
    echo "To restart services:"
    echo "  pm2 restart all"
    echo

    # Save PM2 process list
    pm2 save

    echo "[INFO] To enable PM2 startup on system boot, run:"
    echo "  pm2 startup"
    echo "  (then run the command it shows you)"
    echo

    # Show status
    pm2 status
else
    echo "[FAIL] Failed to start MCP servers"
    exit 1
fi
