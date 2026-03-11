# SSH MCP Server - Working Implementation

This directory contains the core working implementation files for the SSH MCP Server project.

## Core Components

### SSH Management
- `ssh_manager.py` - Core SSH connection wrapper around paramiko
- `config.py` - YAML configuration management for saved hosts
- `session.py` - Session management utilities

### CLI Tools
- `ssh_cli.py` - Full-featured Click-based CLI
- `ssh.py` - Quick command interface
- `shell.py` - Interactive shell with persistent connection
- `keep.py` - Auto-reconnecting persistent shell

### MCP Server
- `ssh_mcp_server.py` - MCP server providing tools to Claude Desktop

### Configuration
- `requirements.txt` - Python dependencies

## Usage

The files in this directory are the main implementation. To run the project:

```bash
# Install dependencies
pip install -r requirements.txt

# Run the MCP server
python ssh_mcp_server.py

# Use CLI tools
python ssh_cli.py exec -h <host> -u <username> "<command>"
python ssh.py <username> "<command>"
python shell.py <username>
python keep.py <username>
```

See `../docs/` for detailed documentation.
