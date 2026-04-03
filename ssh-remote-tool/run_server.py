#!/usr/bin/env python3
"""
SSH Remote Tool - MCP Server Launcher

Run this script to start the MCP server for Claude Desktop.
"""

import sys
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ssh_remote.server import mcp

if __name__ == "__main__":
    mcp.run()
