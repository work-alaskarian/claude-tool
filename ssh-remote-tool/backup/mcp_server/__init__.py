"""
SSH Remote MCP Server - Version 2.0

A modular MCP server providing SSH tools to Claude Desktop and Claude CLI.
"""

__version__ = "2.0.0"
__author__ = "SSH MCP Server Contributors"

from mcp_server.main import mcp

__all__ = ["mcp", "__version__"]
