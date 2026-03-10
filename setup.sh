#!/bin/bash

# Setup script for SSH MCP Server development environment
# Run: ./setup.sh

set -e

echo "Setting up SSH MCP Server development environment..."

# Check Python version
python_version=$(python3 --version 2>&1 | awk '{print $2}')
echo "Detected Python version: $python_version"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
cd ssh-remote-tool
pip install -r requirements.txt

# Install development dependencies
echo "Installing development dependencies..."
pip install black flake8 mypy pytest pytest-cov pre-commit

# Install pre-commit hooks
echo "Installing pre-commit hooks..."
cd ..
pre-commit install

# Create config directory
echo "Creating config directory..."
mkdir -p ~/.ssh-remote

echo ""
echo "Setup complete!"
echo ""
echo "To activate the virtual environment, run:"
echo "  source venv/bin/activate"
echo ""
echo "To run tests:"
echo "  python ssh-remote-tool/test_mcp_server.py"
echo ""
echo "To format code:"
echo "  black ssh-remote-tool/"
echo ""
echo "To run linting:"
echo "  flake8 ssh-remote-tool/"
