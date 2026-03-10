# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Workspace Structure

This is a workspace directory containing a single project:

- **`ssh-remote-tool/`** - Python-based SSH management system with MCP server integration

All development work happens in the `ssh-remote-tool/` subdirectory. Change to that directory first:

```bash
cd ssh-remote-tool
```

## Quick Start

### Install Dependencies
```bash
cd ssh-remote-tool
pip install -r requirements.txt
```

### Test MCP Server
```bash
py test_mcp_server.py
```

### Configure Claude Desktop
```bash
py setup_claude.py
```

## Core Files

| File | Purpose |
|------|---------|
| `ssh_manager.py` | Core SSH connection wrapper around paramiko |
| `config.py` | YAML configuration management for saved hosts |
| `ssh_mcp_server.py` | MCP server providing tools to Claude Desktop |
| `ssh_cli.py` | Full-featured Click-based CLI |
| `ssh.py` | Quick command interface |
| `shell.py` | Interactive shell with persistent connection |
| `keep.py` | Auto-reconnecting persistent shell |

## MCP Tools Available

The MCP server (`ssh_mcp_server.py`) provides these tools to Claude Desktop:

1. `ssh_execute` - Execute any command on remote server
2. `ssh_gpu_status` - Get GPU info via nvidia-smi
3. `ssh_system_info` - Get system info (hostname, CPU, RAM, disk, GPU presence)
4. `ssh_mkdir` - Create directories
5. `ssh_list_files` - List directory contents
6. `ssh_upload_file` - Upload file from local to remote
7. `ssh_download_file` - Download file from remote to local
8. `ssh_rsync_sync` - Sync directories using rsync

## Configuration

Host credentials are stored in `~/.ssh-remote/config.yaml`:

```yaml
hosts:
  myserver:
    host: 192.168.0.199
    username: alaskarian
    password: <password>
    port: 22
```

## CLI Usage Examples

```bash
# From workspace root
cd ssh-remote-tool

# Quick command
py ssh.py alaskarian "whoami"

# Interactive shell
py shell.py alaskarian

# Persistent connection (auto-reconnect)
py keep.py alaskarian

# Full CLI with explicit host
py ssh_cli.py exec -h 192.168.0.199 -u alaskarian "ls -la"
```

## Architecture Notes

- `SSHManager` class wraps paramiko with context manager support
- `ConfigManager` handles YAML config storage
- All MCP tools accept optional `host` and `password` parameters, falling back to saved config
- Windows console compatibility: Use `[OK]`/`[FAIL]` instead of Unicode symbols
- Passwords stored in plain text in `~/.ssh-remote/config.yaml` (document security consideration)

For detailed documentation, see `ssh-remote-tool/CLAUDE.md`.
