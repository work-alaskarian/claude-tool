"""
SSH Remote Tool - MCP Server for SSH Operations

A clean, modern MCP server for managing SSH connections and executing commands
on remote servers through Claude Desktop and other MCP clients.
"""

__version__ = "2.0.0"
__author__ = "SSH Remote Tool Team"

from .server import mcp

__all__ = ["mcp"]
