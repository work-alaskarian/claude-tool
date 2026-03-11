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

### Option 1: Using the MCP Installer (Recommended)

The easiest way to install and configure MCP servers:

**Windows:**
```bash
cd ssh-remote-tool
install_mcp.bat
```

**Linux/macOS:**
```bash
cd ssh-remote-tool
chmod +x install_mcp.sh
./install_mcp.sh
```

The installer will:
- Install all Python dependencies
- Configure Claude Desktop automatically
- Setup PM2 for background process management
- Create startup scripts for auto-running services

### Option 2: Manual Installation

```bash
cd ssh-remote-tool
pip install -r working/requirements.txt
py setup_claude.py
```

## MCP Installer & Background Services

The project includes an interactive MCP installer CLI with PM2 support:

### Installation Script
- **`install_mcp.bat`** (Windows) or **`install_mcp.sh`** (Linux/macOS)
- Interactive menu-driven installer
- Select which MCP servers to install
- Automatic Claude Desktop configuration

### Background Services with PM2

**Start Background Services:**
- **`start_pm2.bat`** (Windows) or **`start_pm2.sh`** (Linux/macOS)
- Starts MCP servers in background using PM2
- Auto-restart on failure
- Persistent across system reboots (after `pm2 startup`)

**Stop Background Services:**
- **`stop_pm2.bat`** (Windows) or **`stop_pm2.sh`** (Linux/macOS)

**PM2 Commands:**
```bash
# View service status
pm2 status

# View logs
pm2 logs

# Restart services
pm2 restart all

# Enable startup on system boot
pm2 startup
```

## Core Files

| File | Purpose |
|------|---------|
| `mcp_installer.py` | Interactive MCP server installer CLI |
| `working/ssh_manager.py` | Core SSH connection wrapper around paramiko |
| `working/config.py` | YAML configuration management for saved hosts |
| `working/ssh_mcp_server.py` | MCP server providing tools to Claude Desktop |
| `working/ssh_cli.py` | Full-featured Click-based CLI |
| `working/ssh.py` | Quick command interface |
| `working/shell.py` | Interactive shell with persistent connection |
| `working/keep.py` | Auto-reconnecting persistent shell |
| `setup_claude.py` | Claude Desktop configuration script |

## MCP Tools Available

The MCP server (`working/ssh_mcp_server.py`) provides these tools to Claude Desktop:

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
py working/ssh.py alaskarian "whoami"

# Interactive shell
py working/shell.py alaskarian

# Persistent connection (auto-reconnect)
py working/keep.py alaskarian

# Full CLI with explicit host
py working/ssh_cli.py exec -h 192.168.0.199 -u alaskarian "ls -la"
```

## Architecture Notes

- `SSHManager` class wraps paramiko with context manager support
- `ConfigManager` handles YAML config storage
- All MCP tools accept optional `host` and `password` parameters, falling back to saved config
- **PM2 Integration**: Background process management with auto-restart
- **Connection Pooling**: Reuses SSH connections for 10x performance improvement
- Windows console compatibility: Use `[OK]`/`[FAIL]` instead of Unicode symbols
- Passwords stored in plain text in `~/.ssh-remote/config.yaml` (document security consideration)

For detailed documentation, see `ssh-remote-tool/README.md`.
