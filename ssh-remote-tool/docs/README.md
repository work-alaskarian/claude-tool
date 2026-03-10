# SSH MCP Server - Comprehensive Documentation

**Version:** 1.0
**Status:** Production Ready
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [Quick Start](#quick-start)
3. [Architecture](#architecture)
4. [Installation](#installation)
5. [Configuration](#configuration)
6. [API Reference](#api-reference)
7. [Security Best Practices](#security-best-practices)
8. [Troubleshooting](#troubleshooting)
9. [Contributing](#contributing)

---

## Overview

The SSH MCP Server is a Model Context Protocol (MCP) server that provides SSH capabilities to Claude Desktop and Claude CLI. It enables seamless remote server operations directly from Claude's interface.

### Key Features

- **Remote Command Execution** - Run commands on any SSH-accessible server
- **GPU Monitoring** - Query GPU status via nvidia-smi
- **System Information** - Retrieve system metrics (CPU, RAM, disk, hostname)
- **File Operations** - Upload, download, and manage remote files
- **Directory Synchronization** - Sync directories using rsync
- **Persistent Configuration** - Save connection credentials securely
- **Multiple Interfaces** - CLI tools, MCP server, and programmatic API

### What is MCP?

The Model Context Protocol (MCP) is a standardized protocol that enables AI assistants like Claude to interact with external tools and services. This server implements MCP to expose SSH functionality.

---

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- SSH access to a remote server

### Installation

1. **Clone or navigate to the project:**
```bash
cd ssh-remote-tool
```

2. **Install dependencies:**
```bash
pip install -r requirements.txt
```

3. **Configure your first SSH connection:**
```bash
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u username
```

4. **Test the connection:**
```bash
python ssh_cli.py exec -h 192.168.1.100 -u username "whoami"
```

### Using with Claude Desktop

1. **Configure Claude Desktop:**
```bash
python setup_claude.py
```

2. **Restart Claude Desktop**

3. **Start using SSH tools in Claude:**
   - Ask: "Execute 'ls -la' on myserver"
   - Ask: "Check the GPU status on myserver"
   - Ask: "Upload file.txt to /tmp/ on myserver"

### Using with Claude CLI

1. **Ensure MCP server is configured** (see [Configuration](#configuration))

2. **Start Claude CLI:**
```bash
claude
```

3. **Use SSH tools directly:**
   - "Execute 'df -h' on myserver"
   - "Get system info for myserver"
   - "Create directory /tmp/test on myserver"

---

## Architecture

### System Diagram

```
┌─────────────────────────────────────────────────────────────────┐
│                         Claude Desktop/CLI                      │
└────────────────────────────┬────────────────────────────────────┘
                             │ MCP Protocol (stdio)
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      SSH MCP Server                             │
│                      (ssh_mcp_server.py)                        │
├─────────────────────────────────────────────────────────────────┤
│  MCP Tools Layer                                               │
│  ├─ ssh_execute()                                              │
│  ├─ ssh_gpu_status()                                           │
│  ├─ ssh_system_info()                                          │
│  ├─ ssh_mkdir()                                                │
│  ├─ ssh_list_files()                                           │
│  ├─ ssh_upload_file()                                          │
│  ├─ ssh_download_file()                                        │
│  └─ ssh_rsync_sync()                                           │
├─────────────────────────────────────────────────────────────────┤
│  Connection Management (get_ssh_connection)                    │
│  ├─ Config lookup                                              │
│  ├─ Credential resolution                                      │
│  └─ Connection factory                                         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                      SSH Engine                                 │
│                      (ssh_manager.py)                           │
├─────────────────────────────────────────────────────────────────┤
│  SSHManager Class                                              │
│  ├─ connect() / close()                                        │
│  ├─ execute_command()                                          │
│  ├─ execute_commands()                                         │
│  ├─ mkdir()                                                    │
│  ├─ upload_file() / download_file()                            │
│  └─ get_shell()                                                │
└────────────────────────────┬────────────────────────────────────┘
                             │ Paramiko (SSH Protocol)
                             ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Remote Server                                │
│              (Your SSH-accessible server)                       │
└─────────────────────────────────────────────────────────────────┘
```

### Component Interactions

```
┌──────────────┐     ┌──────────────┐     ┌──────────────┐
│   Claude     │────▶│ MCP Server   │────▶│ SSH Manager  │
│  Desktop/CLI │     │              │     │              │
└──────────────┘     └──────┬───────┘     └──────┬───────┘
                            │                     │
                            │                     ▼
                            │              ┌──────────────┐
                            │              │   Config     │
                            │              │   Manager    │
                            │              └──────┬───────┘
                            │                     │
                            └─────────────────────┘
                                   (credentials)
```

### Data Flow

1. **User Request** → Claude Desktop/CLI
2. **MCP Call** → SSH MCP Server (via stdio)
3. **Credential Lookup** → Config Manager (YAML file)
4. **SSH Connection** → SSH Manager (paramiko)
5. **Command Execution** → Remote Server
6. **Result Processing** → Pydantic Models
7. **Response** → Claude Desktop/CLI

### Core Components

#### 1. MCP Server Layer (`ssh_mcp_server.py`)

**Responsibilities:**
- Expose SSH functionality as MCP tools
- Handle incoming tool requests
- Validate parameters and credentials
- Return structured responses

**Key Classes:**
- `CommandResult` - Standard command execution result
- `GPUInfo` - GPU status information
- `SystemInfo` - System metrics
- `FileTransferResult` - File transfer outcome
- `RsyncResult` - Directory synchronization result

#### 2. SSH Engine (`ssh_manager.py`)

**Responsibilities:**
- Manage SSH connections using paramiko
- Execute commands on remote servers
- Handle file transfers (SFTP)
- Provide context manager for resource cleanup

**Key Methods:**
```python
connect(timeout=10) -> Tuple[bool, str]
execute_command(command) -> Tuple[int, str, str]
execute_commands(commands) -> List[Tuple[int, str, str]]
mkdir(path, parents=True, mode="755") -> Tuple[int, str, str]
upload_file(local_path, remote_path) -> Tuple[bool, str]
download_file(remote_path, local_path) -> Tuple[bool, str]
```

#### 3. Configuration Layer (`config.py`)

**Responsibilities:**
- Persistent storage of host credentials
- YAML-based configuration management
- Auto-creation of configuration directories

**Storage Location:** `~/.ssh-remote/config.yaml`

**Key Methods:**
```python
add_host(name, host, username, password, port)
get_host(name) -> Dict
list_hosts() -> Dict
remove_host(name)
add_script(name, commands)
get_script(name) -> List
```

#### 4. CLI Interfaces

**Multiple interfaces for different workflows:**
- `ssh_cli.py` - Full-featured CLI with all options
- `ssh.py` - Quick command execution
- `shell.py` - Interactive shell
- `keep.py` - Persistent connection with auto-reconnect
- `session.py` - Tmux-based session persistence

---

## Installation

### System Requirements

- **Python:** 3.8 or higher
- **Operating System:** Windows, Linux, macOS
- **Network:** SSH access to remote servers

### Dependencies

```bash
pip install -r requirements.txt
```

**Core dependencies:**
- `paramiko>=3.0.0` - SSH connectivity
- `click>=8.1.0` - CLI framework
- `rich>=13.0.0` - Terminal formatting
- `pyyaml>=6.0` - Configuration file parsing
- `mcp` - Model Context Protocol server framework
- `pydantic` - Data validation

### Claude Desktop Setup

**Windows:**
```bash
python setup_claude.py
```

This updates `%APPDATA%\Claude\claude_desktop_config.json` with the SSH MCP server configuration.

**Manual Configuration:**

Edit `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python",
      "args": [
        "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool\\ssh_mcp_server.py"
      ]
    }
  }
}
```

### Claude CLI Setup

The Claude CLI automatically discovers MCP servers from the same configuration file as Claude Desktop. No additional setup is required beyond the Desktop configuration.

### Verification

**Test MCP Server:**
```bash
python test_mcp_server.py
```

**List Available Tools:**
```bash
python test_mcp_list_tools.py
```

**Test File Transfer:**
```bash
python test_file_transfer.py
```

---

## Configuration

### Configuration File

**Location:** `~/.ssh-remote/config.yaml`

**Structure:**
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    password: mypassword  # Optional
    port: 22              # Optional, defaults to 22
  production:
    host: prod.example.com
    username: deploy
    port: 2222

scripts:
  deploy:
    - git pull origin main
    - npm install
    - npm run build
    - systemctl restart myapp
```

### Adding Hosts

**Using CLI:**
```bash
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u myuser
```

**Manually:**
Edit `~/.ssh-remote/config.yaml`:
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    password: mypassword  # Optional, will prompt if omitted
    port: 22
```

### Listing Hosts

```bash
python ssh_cli.py config list-hosts
```

### Removing Hosts

```bash
python ssh_cli.py config remove-host myserver
```

### Credential Management

**Current Method (Plain Text):**
Passwords are stored in plain text in `~/.ssh-remote/config.yaml`. This is convenient but not secure.

**Recommendations:**
- Use SSH keys instead of passwords when possible (future feature)
- Restrict file permissions: `chmod 600 ~/.ssh-remote/config.yaml`
- Don't commit configuration files to version control
- Use environment variables for sensitive credentials

**Future Enhancement:**
Encryption support for stored passwords is planned for a future release.

### MCP Server Configuration

**For Claude Desktop:**
The MCP server is configured in Claude's configuration file (see [Claude Desktop Setup](#claude-desktop-setup)).

**For Claude CLI:**
No additional configuration needed - uses the same config as Desktop.

---

## API Reference

### MCP Tools

#### ssh_execute

Execute a command on remote SSH server.

**Parameters:**
- `username` (str, required): SSH username
- `command` (str, required): Command to execute
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `CommandResult`
```python
{
  "success": bool,
  "exit_code": int,
  "stdout": str,
  "stderr": str
}
```

**Example:**
```python
result = ssh_execute(
    username="myuser",
    command="ls -la /tmp",
    host="192.168.1.100"
)
```

#### ssh_gpu_status

Get GPU status from remote server using nvidia-smi.

**Parameters:**
- `username` (str, required): SSH username
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `GPUInfo`
```python
{
  "name": str,              # GPU name
  "memory_total_mb": int,   # Total memory in MB
  "memory_used_mb": int,    # Used memory in MB
  "memory_free_mb": int,    # Free memory in MB
  "utilization_percent": int,  # GPU utilization percentage
  "temperature_c": int      # GPU temperature in Celsius
}
```

**Example:**
```python
gpu_info = ssh_gpu_status(username="myuser", host="192.168.1.100")
print(f"GPU: {gpu_info.name}, Temp: {gpu_info.temperature_c}°C")
```

#### ssh_system_info

Get system information from remote server.

**Parameters:**
- `username` (str, required): SSH username
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `SystemInfo`
```python
{
  "hostname": str,
  "os": str,
  "cpu_cores": int,
  "memory_total_gb": float,
  "disk_used_gb": float,
  "disk_total_gb": float,
  "gpu_present": bool
}
```

**Example:**
```python
sys_info = ssh_system_info(username="myuser", host="192.168.1.100")
print(f"Host: {sys_info.hostname}, CPU: {sys_info.cpu_cores} cores")
```

#### ssh_mkdir

Create directory on remote server.

**Parameters:**
- `username` (str, required): SSH username
- `path` (str, required): Directory path to create
- `parents` (bool, optional): Create parent directories (default: True)
- `mode` (str, optional): Permission mode (default: "755")
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `CommandResult`

**Example:**
```python
result = ssh_mkdir(
    username="myuser",
    path="/opt/myapp/data",
    parents=True,
    mode="750",
    host="192.168.1.100"
)
```

#### ssh_list_files

List files in directory on remote server.

**Parameters:**
- `username` (str, required): SSH username
- `path` (str, optional): Directory path to list (default: "~")
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `list[str]` - List of file/directory names

**Example:**
```python
files = ssh_list_files(username="myuser", path="/tmp", host="192.168.1.100")
for file in files:
    print(file)
```

#### ssh_upload_file

Upload file from local machine to remote server.

**Parameters:**
- `username` (str, required): SSH username
- `local_path` (str, required): Path to local file to upload
- `remote_path` (str, required): Destination path on remote server
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `FileTransferResult`
```python
{
  "success": bool,
  "message": str,
  "local_path": str,
  "remote_path": str
}
```

**Example:**
```python
result = ssh_upload_file(
    username="myuser",
    local_path="/local/file.txt",
    remote_path="/remote/file.txt",
    host="192.168.1.100"
)
```

#### ssh_download_file

Download file from remote server to local machine.

**Parameters:**
- `username` (str, required): SSH username
- `remote_path` (str, required): Path to file on remote server
- `local_path` (str, required): Destination path on local machine
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `FileTransferResult`

**Example:**
```python
result = ssh_download_file(
    username="myuser",
    remote_path="/remote/file.txt",
    local_path="/local/file.txt",
    host="192.168.1.100"
)
```

#### ssh_rsync_sync

Sync directories between local and remote using rsync over SSH.

**Parameters:**
- `username` (str, required): SSH username
- `local_path` (str, required): Local directory path
- `remote_path` (str, required): Remote directory path
- `direction` (str, optional): "push" or "pull" (default: "push")
- `delete` (bool, optional): Delete files not in source (default: False)
- `exclude` (list[str], optional): Patterns to exclude
- `dry_run` (bool, optional): Show what would happen (default: False)
- `host` (str, optional): Remote host IP or hostname
- `password` (str, optional): SSH password

**Returns:** `RsyncResult`
```python
{
  "success": bool,
  "direction": str,
  "local_path": str,
  "remote_path": str,
  "files_transferred": int,
  "total_size": str,
  "speed": str,
  "message": str,
  "output": str
}
```

**Example:**
```python
result = ssh_rsync_sync(
    username="myuser",
    local_path="/local/project",
    remote_path="/remote/project",
    direction="push",
    exclude=["node_modules", ".git"],
    host="192.168.1.100"
)
```

### Pydantic Models

#### CommandResult
```python
class CommandResult(BaseModel):
    success: bool      # Whether the command succeeded
    exit_code: int     # Process exit code
    stdout: str        # Standard output
    stderr: str        # Standard error output
```

#### GPUInfo
```python
class GPUInfo(BaseModel):
    name: str                    # GPU name
    memory_total_mb: int         # Total memory in MB
    memory_used_mb: int          # Used memory in MB
    memory_free_mb: int          # Free memory in MB
    utilization_percent: int     # GPU utilization percentage
    temperature_c: int           # GPU temperature in Celsius
```

#### SystemInfo
```python
class SystemInfo(BaseModel):
    hostname: str              # System hostname
    os: str                    # Operating system
    cpu_cores: int             # Number of CPU cores
    memory_total_gb: float     # Total memory in GB
    disk_used_gb: float        # Used disk space in GB
    disk_total_gb: float       # Total disk space in GB
    gpu_present: bool          # Whether GPU is present
```

#### FileTransferResult
```python
class FileTransferResult(BaseModel):
    success: bool       # Whether the transfer succeeded
    message: str        # Human-readable result message
    local_path: str     # Local file path
    remote_path: str    # Remote file path
```

#### RsyncResult
```python
class RsyncResult(BaseModel):
    success: bool               # Whether the sync succeeded
    direction: str              # Sync direction (push/pull)
    local_path: str             # Local directory path
    remote_path: str            # Remote directory path
    files_transferred: int      # Number of files transferred
    total_size: str             # Total size transferred
    speed: str                  # Transfer speed
    message: str                # Human-readable result message
    output: str                 # Full rsync output
```

---

## Security Best Practices

### Credential Storage

**Current Implementation:**
- Passwords stored in plain text in `~/.ssh-remote/config.yaml`
- Convenient for development and testing
- NOT recommended for production environments

**Recommendations:**
1. **File Permissions:**
   ```bash
   chmod 600 ~/.ssh-remote/config.yaml
   chmod 700 ~/.ssh-remote/
   ```

2. **Environment Variables:**
   Use environment variables for sensitive data:
   ```bash
   export SSH_REMOTE_PASSWORD="your_password"
   ```

3. **SSH Keys (Future Feature):**
   SSH key authentication is planned for a future release, which will be more secure than password authentication.

### Host Verification

**Current Implementation:**
- Uses `paramiko.AutoAddPolicy()` which automatically accepts unknown host keys
- Convenient but vulnerable to man-in-the-middle attacks

**Recommendations:**
1. **Verify Host Keys Manually:**
   Connect manually first to verify and accept host keys:
   ```bash
   ssh user@host
   ```

2. **Use Known Hosts File (Future Feature):**
   Implement known_hosts verification in a future release.

### Dangerous Operations

**File Operations:**
- Always verify paths before file transfers
- Use `dry_run=True` with rsync to preview changes
- Be cautious with `delete=True` in rsync operations

**Command Execution:**
- Validate commands before execution
- Escape user input to prevent command injection
- Use stop-on-error for multi-command scripts

### Audit Logging

**Current Implementation:**
- No built-in audit logging
- Commands are logged by remote server's auth.log

**Recommendations:**
1. **Monitor Remote Logs:**
   ```bash
   tail -f /var/log/auth.log
   ```

2. **Implement Local Logging (Future Feature):**
   Add optional logging of all operations for audit purposes.

### Network Security

1. **Use SSH Keys:** When available, use SSH key authentication instead of passwords
2. **Limit Access:** Restrict SSH access to specific IP addresses
3. **Use Firewall:** Configure firewall to limit SSH access
4. **Keep Updated:** Keep paramiko and dependencies updated

### Windows-Specific Considerations

1. **Path Separators:** Use forward slashes in Python, backslashes in Windows commands
2. **Encoding:** The codebase avoids Unicode characters that fail on Windows console
3. **Python Alias:** Use `py` instead of `python` on Windows

---

## Troubleshooting

### Common Issues

#### Connection Timeout

**Symptom:**
```
Error: Connection timeout to 192.168.1.100:22
```

**Solutions:**
1. Check if host is reachable:
   ```bash
   ping 192.168.1.100
   ```

2. Verify SSH port is open:
   ```bash
   telnet 192.168.1.100 22
   ```

3. Check firewall settings on both local and remote machines

4. Increase timeout:
   ```python
   ssh.connect(timeout=30)
   ```

#### Authentication Failed

**Symptom:**
```
Error: Authentication failed for user@192.168.1.100
```

**Solutions:**
1. Verify username and password
2. Check if account is locked:
   ```bash
   ssh user@host
   ```

3. Ensure password authentication is enabled on server:
   ```bash
   # On remote server, check /etc/ssh/sshd_config
   PasswordAuthentication yes
   ```

4. Try manual SSH connection to verify credentials

#### Command Not Found

**Symptom:**
```
Error: nvidia-smi: command not found
```

**Solutions:**
1. Check if command exists on remote server:
   ```bash
   ssh user@host "which nvidia-smi"
   ```

2. Install missing software on remote server

3. Use full path to command if needed

#### File Transfer Errors

**Symptom:**
```
Error: Permission denied when uploading file
```

**Solutions:**
1. Check write permissions on remote directory:
   ```bash
   ssh user@host "ls -la /remote/path"
   ```

2. Ensure remote directory exists:
   ```bash
   ssh user@host "mkdir -p /remote/path"
   ```

3. Check disk space on remote server

#### Configuration Issues

**Symptom:**
```
Error: No host found for username
```

**Solutions:**
1. List saved hosts:
   ```bash
   python ssh_cli.py config list-hosts
   ```

2. Add host if missing:
   ```bash
   python ssh_cli.py config add-host myhost -h 192.168.1.100 -u myuser
   ```

3. Provide host and password explicitly if config is not set up

### Debug Mode

**Enable Verbose Logging:**

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

**Check MCP Server Logs:**

The MCP server logs to stderr. Check Claude Desktop logs:

**Windows:**
```
%APPDATA%\Claude\logs\
```

**macOS:**
```
~/Library/Logs/Claude/
```

### Test Suite

Run the test suite to diagnose issues:

```bash
# Test all MCP tools
python test_mcp_server.py

# Test MCP server stdio
python test_mcp_stdio.py

# Test file transfer
python test_file_transfer.py

# List available tools
python test_mcp_list_tools.py
```

### Getting Help

1. **Check Documentation:** Review this documentation and project README
2. **Review Logs:** Check MCP server logs and remote server logs
3. **Test Manually:** Try manual SSH connection to isolate issues
4. **Open Issue:** Report bugs on GitHub with:
   - Error messages
   - Configuration details
   - Steps to reproduce
   - Log files

---

## Contributing

### Code Style

- **PEP 8:** Follow Python style guide
- **Type Hints:** Use type hints for all function parameters and returns
- **Docstrings:** Include docstrings for all public methods and functions
- **Black:** Consider using Black for code formatting

### Testing

1. **Write Tests:** Add tests for new features in `test_mcp_server.py`
2. **Test Locally:** Run tests before committing
3. **Live Testing:** Some tests require live SSH connections
4. **Mock Tests:** Add unit tests with mocks where possible

### Pull Request Process

1. **Fork** the repository
2. **Create** a feature branch
3. **Make** your changes
4. **Add** tests for new functionality
5. **Ensure** all tests pass
6. **Submit** a pull request with:
   - Clear description of changes
   - Related issue number
   - Testing instructions

### Adding New MCP Tools

1. **Define Pydantic Model** (if new return type needed):
   ```python
   class NewResult(BaseModel):
       success: bool = Field(description="...")
       # ... other fields
   ```

2. **Create Tool Function:**
   ```python
   @mcp.tool()
   def ssh_new_tool(username: str, param: str,
                    host: str = None, password: str = None) -> NewResult:
       """Tool description

       Args:
           username: SSH username
           param: Parameter description
           host: Remote host (optional)
           password: SSH password (optional)

       Returns:
           NewResult with ...
       """
       ssh = get_ssh_connection(username, host, password)
       try:
           # Implementation
           return NewResult(...)
       finally:
           ssh.close()
   ```

3. **Add Test** in `test_mcp_server.py`

4. **Update Documentation** (this file and README.md)

### Development Setup

```bash
# Clone repository
git clone <repository-url>

# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Install development dependencies
pip install pytest black mypy
```

### Project Structure

```
ssh-remote-tool/
├── ssh_mcp_server.py      # MCP server implementation
├── ssh_manager.py         # SSH connection management
├── config.py              # Configuration management
├── ssh_cli.py             # Full-featured CLI
├── ssh.py                 # Quick command interface
├── shell.py               # Interactive shell
├── keep.py                # Persistent connection
├── session.py             # Tmux-based sessions
├── requirements.txt       # Python dependencies
├── test_mcp_server.py     # MCP tool tests
├── test_mcp_stdio.py      # MCP stdio tests
├── test_file_transfer.py  # File transfer tests
├── setup_claude.py        # Claude Desktop setup
├── docs/                  # Documentation
│   └── README.md          # This file
└── README.md              # Project README
```

---

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions, please visit the GitHub repository.

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
