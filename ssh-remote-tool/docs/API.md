# SSH MCP Server - API Reference

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [MCP Tools](#mcp-tools)
3. [Data Models](#data-models)
4. [Error Handling](#error-handling)
5. [Authentication](#authentication)
6. [Examples](#examples)

---

## Overview

The SSH MCP Server provides 8 tools through the Model Context Protocol (MCP). Each tool accepts structured input parameters and returns validated output using Pydantic models.

### Tool Call Pattern

All tools follow this pattern:

```python
result = tool_name(
    username: str,      # Required: SSH username
    ...: ...,           # Tool-specific parameters
    host: str = None,   # Optional: Override host from config
    password: str = None  # Optional: Override password from config
)
```

### Credential Resolution

1. **Explicit Parameters:** Use provided `host` and `password`
2. **Config Lookup:** Match `username` against saved hosts
3. **Error:** Raise error if credentials not found

---

## MCP Tools

### ssh_execute

Execute a command on remote SSH server.

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `username` | str | Yes | SSH username (must match config or provide host) |
| `command` | str | Yes | Command to execute on remote server |
| `host` | str | No | Remote host IP or hostname (optional if username saved) |
| `password` | str | No | SSH password (optional if saved in config) |

**Returns:** `CommandResult`

```python
{
    "success": bool,      # Whether the command succeeded
    "exit_code": int,     # Process exit code (0 = success)
    "stdout": str,        # Standard output
    "stderr": str         # Standard error output
}
```

**Examples:**

```python
# Simple command
result = ssh_execute(
    username="myuser",
    command="whoami",
    host="192.168.1.100"
)
print(result.stdout)  # Output: myuser

# Complex command with pipes
result = ssh_execute(
    username="myuser",
    command="cat /var/log/app.log | grep ERROR | tail -10",
    host="192.168.1.100"
)

# Command from saved config
result = ssh_execute(
    username="myuser",  # Matches saved host
    command="df -h"
)
```

**Error Conditions:**

- Connection timeout (30 seconds)
- Authentication failure
- Command execution timeout (120 seconds)
- Invalid command syntax

**Use Cases:**

- System administration tasks
- Log file analysis
- Process management
- File system operations

---

### ssh_gpu_status

Get GPU status from remote server using nvidia-smi.

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `username` | str | Yes | SSH username |
| `host` | str | No | Remote host IP or hostname |
| `password` | str | No | SSH password |

**Returns:** `GPUInfo`

```python
{
    "name": str,                # GPU name (e.g., "NVIDIA RTX 4060")
    "memory_total_mb": int,     # Total memory in MB
    "memory_used_mb": int,      # Used memory in MB
    "memory_free_mb": int,      # Free memory in MB
    "utilization_percent": int,  # GPU utilization (0-100)
    "temperature_c": int        # GPU temperature in Celsius
}
```

**Examples:**

```python
# Check GPU status
gpu = ssh_gpu_status(
    username="myuser",
    host="192.168.1.100"
)
print(f"GPU: {gpu.name}")
print(f"Temperature: {gpu.temperature_c}°C")
print(f"Memory: {gpu.memory_used_mb}/{gpu.memory_total_mb} MB")
print(f"Utilization: {gpu.utilization_percent}%")
```

**Error Conditions:**

- nvidia-smi not found on remote server
- No GPU present on server
- Permission denied for nvidia-smi

**Requirements:**

- Remote server must have nvidia-smi installed
- GPU drivers must be properly configured
- User must have permission to run nvidia-smi

**Use Cases:**

- ML training monitoring
- GPU resource allocation
- Temperature monitoring
- Memory usage tracking

---

### ssh_system_info

Get system information from remote server.

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `username` | str | Yes | SSH username |
| `host` | str | No | Remote host IP or hostname |
| `password` | str | No | SSH password |

**Returns:** `SystemInfo`

```python
{
    "hostname": str,          # System hostname
    "os": str,                # Operating system
    "cpu_cores": int,         # Number of CPU cores
    "memory_total_gb": float, # Total memory in GB
    "disk_used_gb": float,    # Used disk space in GB
    "disk_total_gb": float,   # Total disk space in GB
    "gpu_present": bool       # Whether GPU is present
}
```

**Examples:**

```python
# Get system information
sys_info = ssh_system_info(
    username="myuser",
    host="192.168.1.100"
)
print(f"Host: {sys_info.hostname}")
print(f"OS: {sys_info.os}")
print(f"CPU: {sys_info.cpu_cores} cores")
print(f"RAM: {sys_info.memory_total_gb} GB")
print(f"Disk: {sys_info.disk_used_gb}/{sys_info.disk_total_gb} GB")
print(f"GPU: {'Yes' if sys_info.gpu_present else 'No'}")
```

**Error Conditions:**

- Commands not found (nproc, free, df)
- Permission denied for system commands
- Unexpected command output format

**Use Cases:**

- Server inventory
- Resource planning
- System monitoring
- Capacity management

---

### ssh_mkdir

Create directory on remote server.

**Parameters:**

| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `username` | str | Yes | - | SSH username |
| `path` | str | Yes | - | Directory path to create |
| `parents` | bool | No | True | Create parent directories if needed |
| `mode` | str | No | "755" | Permission mode (octal) |
| `host` | str | No | - | Remote host IP or hostname |
| `password` | str | No | - | SSH password |

**Returns:** `CommandResult`

```python
{
    "success": bool,
    "exit_code": int,
    "stdout": str,
    "stderr": str
}
```

**Examples:**

```python
# Create single directory
result = ssh_mkdir(
    username="myuser",
    path="/tmp/testdir",
    host="192.168.1.100"
)

# Create with parent directories
result = ssh_mkdir(
    username="myuser",
    path="/opt/myapp/data/logs",
    parents=True
)

# Create with custom permissions
result = ssh_mkdir(
    username="myuser",
    path="/var/myapp",
    mode="750"
)
```

**Error Conditions:**

- Permission denied
- Invalid path
- Disk full
- Read-only file system

**Use Cases:**

- Application deployment
- Log directory setup
- Data directory creation
- Backup folder structure

---

### ssh_list_files

List files in directory on remote server.

**Parameters:**

| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `username` | str | Yes | - | SSH username |
| `path` | str | No | "~" | Directory path to list |
| `host` | str | No | - | Remote host IP or hostname |
| `password` | str | No | - | SSH password |

**Returns:** `list[str]`

```python
[
    "file1.txt",
    "file2.log",
    "directory1",
    "directory2"
]
```

**Examples:**

```python
# List home directory
files = ssh_list_files(
    username="myuser",
    host="192.168.1.100"
)

# List specific directory
files = ssh_list_files(
    username="myuser",
    path="/var/log",
    host="192.168.1.100"
)

# List and filter
files = ssh_list_files(username="myuser", path="/tmp")
log_files = [f for f in files if f.endswith('.log')]
```

**Error Conditions:**

- Directory not found
- Permission denied
- Invalid path

**Use Cases:**

- File browsing
- Log file discovery
- Backup verification
- Directory inspection

---

### ssh_upload_file

Upload file from local machine to remote server.

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `username` | str | Yes | SSH username |
| `local_path` | str | Yes | Path to local file to upload |
| `remote_path` | str | Yes | Destination path on remote server |
| `host` | str | No | Remote host IP or hostname |
| `password` | str | No | SSH password |

**Returns:** `FileTransferResult`

```python
{
    "success": bool,       # Whether the transfer succeeded
    "message": str,        # Human-readable result message
    "local_path": str,     # Local file path
    "remote_path": str     # Remote file path
}
```

**Examples:**

```python
# Upload single file
result = ssh_upload_file(
    username="myuser",
    local_path="/local/config.txt",
    remote_path="/remote/config.txt",
    host="192.168.1.100"
)

# Upload to home directory
result = ssh_upload_file(
    username="myuser",
    local_path="./app.py",
    remote_path="~/app.py"
)

# Upload with absolute path
result = ssh_upload_file(
    username="myuser",
    local_path="C:\\Users\\User\\file.txt",  # Windows
    remote_path="/tmp/file.txt"
)
```

**Error Conditions:**

- Local file not found
- Permission denied on remote
- Disk full on remote
- Network interruption

**Use Cases:**

- Application deployment
- Configuration updates
- Log file transfer
- Data synchronization

---

### ssh_download_file

Download file from remote server to local machine.

**Parameters:**

| Name | Type | Required | Description |
|------|------|----------|-------------|
| `username` | str | Yes | SSH username |
| `remote_path` | str | Yes | Path to file on remote server |
| `local_path` | str | Yes | Destination path on local machine |
| `host` | str | No | Remote host IP or hostname |
| `password` | str | No | SSH password |

**Returns:** `FileTransferResult`

```python
{
    "success": bool,
    "message": str,
    "local_path": str,
    "remote_path": str
}
```

**Examples:**

```python
# Download log file
result = ssh_download_file(
    username="myuser",
    remote_path="/var/log/app.log",
    local_path="./app.log",
    host="192.168.1.100"
)

# Download to home directory
result = ssh_download_file(
    username="myuser",
    remote_path="/remote/data.json",
    local_path="~/data.json"
)

# Download with absolute path
result = ssh_download_file(
    username="myuser",
    remote_path="/tmp/output.txt",
    local_path="C:\\Users\\User\\output.txt"
)
```

**Error Conditions:**

- Remote file not found
- Permission denied on local
- Disk full locally
- Network interruption

**Use Cases:**

- Log retrieval
- Backup downloads
- Data extraction
- Configuration export

---

### ssh_rsync_sync

Sync directories between local and remote using rsync over SSH.

**Parameters:**

| Name | Type | Required | Default | Description |
|------|------|----------|---------|-------------|
| `username` | str | Yes | - | SSH username |
| `local_path` | str | Yes | - | Local directory path |
| `remote_path` | str | Yes | - | Remote directory path |
| `direction` | str | No | "push" | "push" (local→remote) or "pull" (remote→local) |
| `delete` | bool | No | False | Delete files not in source |
| `exclude` | list[str] | No | None | Patterns to exclude |
| `dry_run` | bool | No | False | Show what would happen |
| `host` | str | No | - | Remote host IP or hostname |
| `password` | str | No | - | SSH password |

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

**Examples:**

```python
# Push local to remote
result = ssh_rsync_sync(
    username="myuser",
    local_path="./project",
    remote_path="/remote/project",
    direction="push",
    exclude=["node_modules", ".git"],
    host="192.168.1.100"
)

# Pull remote to local
result = ssh_rsync_sync(
    username="myuser",
    local_path="./backup",
    remote_path="/remote/data",
    direction="pull"
)

# Dry run to preview
result = ssh_rsync_sync(
    username="myuser",
    local_path="./src",
    remote_path="/remote/src",
    dry_run=True
)

# Delete extra files on destination
result = ssh_rsync_sync(
    username="myuser",
    local_path="./prod",
    remote_path="/remote/prod",
    delete=True
)
```

**Error Conditions:**

- rsync not installed locally
- Permission denied
- Invalid paths
- Network timeout (5 minutes)

**Requirements:**

- rsync must be installed on local machine
- SSH access to remote server

**Use Cases:**

- Deployment synchronization
- Backup synchronization
- Project directory sync
- Website updates

---

## Data Models

### CommandResult

Result of SSH command execution.

```python
class CommandResult(BaseModel):
    success: bool = Field(description="Whether the command succeeded")
    exit_code: int = Field(description="Process exit code")
    stdout: str = Field(description="Standard output")
    stderr: str = Field(description="Standard error output")
```

**Fields:**
- `success`: True if exit_code == 0
- `exit_code`: 0 for success, non-zero for failure
- `stdout`: Standard output from command
- `stderr`: Standard error output from command

### GPUInfo

GPU information from nvidia-smi.

```python
class GPUInfo(BaseModel):
    name: str = Field(description="GPU name")
    memory_total_mb: int = Field(description="Total memory in MB")
    memory_used_mb: int = Field(description="Used memory in MB")
    memory_free_mb: int = Field(description="Free memory in MB")
    utilization_percent: int = Field(description="GPU utilization percentage")
    temperature_c: int = Field(description="GPU temperature in Celsius")
```

**Fields:**
- `name`: GPU model name (e.g., "NVIDIA RTX 4060")
- `memory_total_mb`: Total GPU memory
- `memory_used_mb`: Currently used memory
- `memory_free_mb`: Available memory
- `utilization_percent`: GPU utilization (0-100)
- `temperature_c`: Current temperature

### SystemInfo

System information.

```python
class SystemInfo(BaseModel):
    hostname: str = Field(description="System hostname")
    os: str = Field(description="Operating system")
    cpu_cores: int = Field(description="Number of CPU cores")
    memory_total_gb: float = Field(description="Total memory in GB")
    disk_used_gb: float = Field(description="Used disk space in GB")
    disk_total_gb: float = Field(description="Total disk space in GB")
    gpu_present: bool = Field(description="Whether GPU is present")
```

**Fields:**
- `hostname`: System hostname
- `os`: Operating system name and version
- `cpu_cores`: Number of CPU cores
- `memory_total_gb`: Total system memory
- `disk_used_gb`: Used disk space (root partition)
- `disk_total_gb`: Total disk space
- `gpu_present`: True if nvidia-smi is available

### FileTransferResult

Result of file transfer operation.

```python
class FileTransferResult(BaseModel):
    success: bool = Field(description="Whether the transfer succeeded")
    message: str = Field(description="Human-readable result message")
    local_path: str = Field(description="Local file path")
    remote_path: str = Field(description="Remote file path")
```

**Fields:**
- `success`: True if transfer completed
- `message`: Success or error message
- `local_path`: Local file path
- `remote_path`: Remote file path

### RsyncResult

Result of rsync synchronization operation.

```python
class RsyncResult(BaseModel):
    success: bool = Field(description="Whether the sync succeeded")
    direction: str = Field(description="Sync direction (push/pull)")
    local_path: str = Field(description="Local directory path")
    remote_path: str = Field(description="Remote directory path")
    files_transferred: int = Field(description="Number of files transferred")
    total_size: str = Field(description="Total size transferred")
    speed: str = Field(description="Transfer speed")
    message: str = Field(description="Human-readable result message")
    output: str = Field(description="Full rsync output")
```

**Fields:**
- `success`: True if sync completed
- `direction`: "push" or "pull"
- `local_path`: Local directory path
- `remote_path`: Remote directory path
- `files_transferred`: Number of files transferred
- `total_size`: Total size transferred (human-readable)
- `speed`: Transfer speed
- `message`: Summary message
- `output`: Full rsync output for debugging

---

## Error Handling

### Error Types

All tools return structured error information:

1. **Connection Errors**
   - Timeout: "Connection timeout to {host}:{port}"
   - Refused: "Connection refused"
   - Unreachable: "Host unreachable"

2. **Authentication Errors**
   - Failed: "Authentication failed for {username}@{host}"
   - No credentials: "No password saved for {username}@{host}"

3. **Command Errors**
   - Timeout: "Command timeout after {timeout} seconds"
   - Not found: "Command not found: {command}"
   - Permission denied: "Permission denied"

4. **File Transfer Errors**
   - Not found: "Local file not found: {path}"
   - Permission denied: "Permission denied for {path}"
   - Disk full: "No space left on device"

### Error Handling Pattern

```python
result = ssh_execute(username="user", command="ls", host="host")

if result.success:
    print(f"Output: {result.stdout}")
else:
    print(f"Error: {result.stderr}")
    print(f"Exit code: {result.exit_code}")
```

---

## Authentication

### Password Authentication

Current implementation uses password authentication:

```python
result = ssh_execute(
    username="myuser",
    command="whoami",
    host="192.168.1.100",
    password="mypassword"  # Or omit to use saved config
)
```

### Configuration-Based Authentication

Save credentials in `~/.ssh-remote/config.yaml`:

```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    password: mypassword
    port: 22
```

Then use without explicit credentials:

```python
result = ssh_execute(
    username="myuser",  # Matches saved host
    command="whoami"
)
```

### Future: SSH Key Authentication

Planned for version 2.0:

```python
# Future API
result = ssh_execute(
    username="myuser",
    command="whoami",
    auth=SSHKeyAuth("/path/to/key", passphrase="optional")
)
```

---

## Examples

### Complete Workflow

```python
# 1. Get system information
sys_info = ssh_system_info(
    username="myuser",
    host="192.168.1.100"
)
print(f"Connected to {sys_info.hostname}")

# 2. Check GPU status
if sys_info.gpu_present:
    gpu = ssh_gpu_status(username="myuser", host="192.168.1.100")
    print(f"GPU: {gpu.name} at {gpu.temperature_c}°C")

# 3. Create directory
ssh_mkdir(
    username="myuser",
    path="/opt/myapp",
    host="192.168.1.100"
)

# 4. Upload files
ssh_upload_file(
    username="myuser",
    local_path="./app.py",
    remote_path="/opt/myapp/app.py",
    host="192.168.1.100"
)

# 5. Execute command
result = ssh_execute(
    username="myuser",
    command="python /opt/myapp/app.py",
    host="192.168.1.100"
)

# 6. Download logs
ssh_download_file(
    username="myuser",
    remote_path="/var/log/myapp.log",
    local_path="./myapp.log",
    host="192.168.1.100"
)
```

### Error Handling

```python
result = ssh_execute(
    username="myuser",
    command="/bin/bash /opt/script.sh",
    host="192.168.1.100"
)

if not result.success:
    if "timeout" in result.stderr.lower():
        print("Command timed out")
    elif "permission" in result.stderr.lower():
        print("Permission denied")
    elif "not found" in result.stderr.lower():
        print("Command not found")
    else:
        print(f"Error: {result.stderr}")
    exit(1)

print(f"Success: {result.stdout}")
```

### File Synchronization

```python
# Deploy application to production
result = ssh_rsync_sync(
    username="deploy",
    local_path="./dist",
    remote_path="/var/www/app",
    direction="push",
    exclude=["*.log", ".env", "node_modules"],
    delete=True,  # Remove files not in source
    dry_run=False,
    host="prod.example.com"
)

if result.success:
    print(f"Transferred {result.files_transferred} files")
    print(f"Total size: {result.total_size}")
    print(f"Speed: {result.speed}")
else:
    print(f"Sync failed: {result.message}")
```

---

## Version Information

**Current Version:** 1.0.0
**API Stability:** Stable (1.0)
**Breaking Changes:** None in current version

For version history and migration guide, see [docs/CHANGELOG.md](CHANGELOG.md) and [docs/MIGRATION.md](MIGRATION.md).

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
