#!/bin/bash
# MCP Installer Launcher for Linux/macOS
# This script launches the MCP installer CLI

echo "========================================"
echo "MCP Server Installer"
echo "========================================"
echo

# Get script directory
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "[FAIL] Python 3 is not installed"
    echo "Please install Python 3.8+ from your package manager"
    exit 1
fi

# Run MCP installer
echo "[OK] Starting MCP installer..."
python3 mcp_installer.py "$@"

# Check exit code
if [ $? -ne 0 ]; then
    echo
    echo "[FAIL] Installation failed"
    exit 1
fi
