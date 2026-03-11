# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

SSH Remote Tool is a Python-based SSH management system with multiple interfaces:

1. **CLI Tools** - Multiple command-line interfaces for different SSH workflows
2. **MCP Server** - Model Context Protocol server providing SSH tools to Claude Desktop
3. **Core Library** - Reusable SSH connection and configuration management

The architecture separates concerns: `ssh_manager.py` handles connections, `config.py` manages saved credentials, and various CLI interfaces provide different user experiences.

## Development Commands

### Installation
```bash
pip install -r requirements.txt
```

### Testing MCP Server
```bash
py test_mcp_server.py
```
Tests all 5 MCP tools (ssh_execute, ssh_gpu_status, ssh_system_info, ssh_mkdir, ssh_list_files) against the configured server. Requires saved credentials in `~/.ssh-remote/config.yaml`.

### Configure Claude Desktop
```bash
py setup_claude.py
```
Automatically configures Claude Desktop to use the SSH MCP server by updating `%APPDATA%\Claude\claude_desktop_config.json`.

### CLI Usage Examples
```bash
# Quick commands
py ssh.py alaskarian "whoami"

# Interactive shell
py shell.py alaskarian

# Persistent connection (recommended)
py keep.py alaskarian

# Full CLI
py ssh_cli.py exec -h 192.168.0.199 -u alaskarian "ls -la"
py ssh_cli.py config add-host myserver -h 192.168.0.199 -u alaskarian
```

## Architecture

### Core Components

**ssh_manager.py**
- `SSHManager` class wraps paramiko for SSH connections
- Key methods: `connect()`, `execute_command()`, `execute_commands()`, `mkdir()`, `file_exists()`, `get_shell()`
- Returns tuples: `(success: bool, message: str)` for connection, `(exit_code, stdout, stderr)` for commands
- Supports context manager: `with SSHManager(...) as ssh:`

**config.py**
- `ConfigManager` class handles YAML configuration in `~/.ssh-remote/config.yaml`
- Stores host configurations (host, username, password, port) and scripts
- Key methods: `add_host()`, `get_host()`, `list_hosts()`, `add_script()`, `get_script()`

### CLI Interfaces

**ssh_cli.py** (Full-featured)
- Click-based CLI with subcommands: `exec`, `shell`, `mkdir`, `script`, `config`
- Handles multiple commands in one invocation
- Supports script files (one command per line, `#` for comments)

**ssh.py** (Quick commands)
- Simplified interface: `py ssh.py <username> [commands...]`
- Prompts for connection details on first use
- Executes commands and exits

**shell.py** (Interactive shell)
- Continuous command input with persistent connection
- Special commands: `gpu` (GPU status), `sys` (system info), `help`, `clear`, `exit`
- Displays current directory in prompt

**keep.py** (Persistent connection)
- Auto-reconnect on connection drops
- Commands: `disconnect` (safe disconnect), `exit` (close), `help`, `clear`
- Recommended for long-running tasks

**session.py** (Tmux-based)
- Attempts to use tmux for true session persistence
- Requires tmux installation on remote server

### MCP Server (ssh_mcp_server.py)

FastMCP-based server providing 5 tools to Claude Desktop:

1. **ssh_execute(username, command, host?, password?)** - Execute any command
2. **ssh_gpu_status(username, host?, password?)** - Get GPU info via nvidia-smi
3. **ssh_system_info(username, host?, password?)** - Get system info (hostname, CPU, RAM, disk, GPU presence)
4. **ssh_mkdir(username, path, parents?, mode?, host?, password?)** - Create directories
5. **ssh_list_files(username, path?, host?, password?)** - List directory contents

All tools use Pydantic models for structured output. Credentials are loaded from saved config (`~/.ssh-remote/config.yaml`) by matching username, or can be provided explicitly.

### Configuration Storage

Host configurations stored in `~/.ssh-remote/config.yaml`:
```yaml
hosts:
  popos:
    host: 192.168.0.199
    username: alaskarian
    password: devloper2001  # Optional
    port: 22
```

### Windows Compatibility

The codebase avoids Unicode box-drawing characters and checkmarks that fail on Windows console encoding (cp1252). Use `[OK]`, `[FAIL]` instead of `✓`, `✗`.

## Testing Approach

Tests are integration tests that connect to a live SSH server. The test suite (`test_mcp_server.py`) imports tool functions directly from `ssh_mcp_server.py` and tests against the configured server (currently alaskarian@192.168.0.199).

Tests verify:
- Command execution (simple and complex)
- GPU status parsing (nvidia-smi CSV format)
- System info gathering
- Directory creation
- File listing
- Connection reuse from saved config

## MCP Server Development

When adding new MCP tools:

1. Define Pydantic model for structured output (if applicable)
2. Create tool function with `@mcp.tool()` decorator
3. Use `get_ssh_connection()` to load credentials from config
4. Return structured data (Pydantic models are automatically serialized)
5. Add test in `test_mcp_server.py`
6. Update `MCP_SETUP.md` documentation

Tools should accept optional `host` and `password` parameters, defaulting to saved config when username matches a stored host.

## Important Notes

- Passwords are stored in plain text in `~/.ssh-remote/config.yaml` - document this security consideration
- The project uses `py` instead of `python` for Windows compatibility (alias setup may vary)
- Interactive shell implementations differ per tool due to Windows limitations with stdin/stdout
- GPU commands assume nvidia-smi is available on remote server
- The MCP server uses stdio transport for communication with Claude Desktop
