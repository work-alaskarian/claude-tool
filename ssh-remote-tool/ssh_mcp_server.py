"""
SSH MCP Server - Real-time SSH tools for Claude
This server provides SSH functionality to Claude through MCP
"""

import asyncio
import sys
from pathlib import Path
from typing import Any

# Add parent directory to path to import ssh_manager
sys.path.insert(0, str(Path(__file__).parent.parent))

from ssh_manager import SSHManager
from config import ConfigManager
from pydantic import BaseModel, Field
from mcp.server import FastMCP

# Initialize config manager
config_manager = ConfigManager()

# Create MCP server with FastMCP
mcp = FastMCP("SSH Remote Tool")


class CommandResult(BaseModel):
    """Result of SSH command execution"""
    success: bool = Field(description="Whether the command succeeded")
    exit_code: int = Field(description="Process exit code")
    stdout: str = Field(description="Standard output")
    stderr: str = Field(description="Standard error output")


class GPUInfo(BaseModel):
    """GPU information from nvidia-smi"""
    name: str = Field(description="GPU name")
    memory_total_mb: int = Field(description="Total memory in MB")
    memory_used_mb: int = Field(description="Used memory in MB")
    memory_free_mb: int = Field(description="Free memory in MB")
    utilization_percent: int = Field(description="GPU utilization percentage")
    temperature_c: int = Field(description="GPU temperature in Celsius")


class SystemInfo(BaseModel):
    """System information"""
    hostname: str = Field(description="System hostname")
    os: str = Field(description="Operating system")
    cpu_cores: int = Field(description="Number of CPU cores")
    memory_total_gb: float = Field(description="Total memory in GB")
    disk_used_gb: float = Field(description="Used disk space in GB")
    disk_total_gb: float = Field(description="Total disk space in GB")
    gpu_present: bool = Field(description="Whether GPU is present")


class FileTransferResult(BaseModel):
    """Result of file transfer operation"""
    success: bool = Field(description="Whether the transfer succeeded")
    message: str = Field(description="Human-readable result message")
    local_path: str = Field(description="Local file path")
    remote_path: str = Field(description="Remote file path")


def get_ssh_connection(username: str, host: str = None, password: str = None, port: int = 22) -> SSHManager:
    """Get or create SSH connection"""
    # If host not provided, try to find from config
    if not host:
        for name, info in config_manager.list_hosts().items():
            if info['username'] == username:
                host = info['host']
                port = info.get('port', 22)
                if not password:
                    password = info.get('password')
                break

    if not host:
        raise ValueError(f"No host found for username {username}. Please provide host parameter.")

    if not password:
        raise ValueError(f"No password saved for {username}@{host}. Please provide password parameter.")

    return SSHManager(host, username, password, port)


@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None, password: str = None) -> CommandResult:
    """Execute a command on remote SSH server

    Args:
        username: SSH username (must match saved config or provide host)
        command: Command to execute
        host: Remote host IP or hostname (optional if username is saved)
        password: SSH password (optional if saved in config)

    Returns:
        CommandResult with exit code, stdout, and stderr
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, message = ssh.connect()
        if not success:
            return CommandResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Connection failed: {message}"
            )

        exit_code, stdout, stderr = ssh.execute_command(command)

        return CommandResult(
            success=exit_code == 0,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr
        )
    finally:
        ssh.close()


@mcp.tool()
def ssh_gpu_status(username: str, host: str = None, password: str = None) -> GPUInfo:
    """Get GPU status from remote server using nvidia-smi

    Args:
        username: SSH username
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        GPUInfo with GPU details
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, message = ssh.connect()
        if not success:
            raise RuntimeError(f"Connection failed: {message}")

        # Get GPU info using nvidia-smi
        exit_code, stdout, _ = ssh.execute_command(
            "nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu "
            "--format=csv,noheader,nounits"
        )

        if exit_code != 0 or not stdout:
            raise RuntimeError("nvidia-smi command failed or GPU not available")

        parts = stdout.strip().split(', ')
        return GPUInfo(
            name=parts[0],
            memory_total_mb=int(parts[1]),
            memory_used_mb=int(parts[2]),
            memory_free_mb=int(parts[3]),
            utilization_percent=int(parts[4]),
            temperature_c=int(parts[5])
        )
    finally:
        ssh.close()


@mcp.tool()
def ssh_system_info(username: str, host: str = None, password: str = None) -> SystemInfo:
    """Get system information from remote server

    Args:
        username: SSH username
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        SystemInfo with system details
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, message = ssh.connect()
        if not success:
            raise RuntimeError(f"Connection failed: {message}")

        # Get hostname
        _, hostname, _ = ssh.execute_command("hostname")
        hostname = hostname.strip() if hostname.strip() else "unknown"

        # Get OS info
        _, os_info, _ = ssh.execute_command("uname -srs")
        os_info = os_info.strip() if os_info.strip() else "unknown"

        # Get CPU cores
        _, cpu_cores, _ = ssh.execute_command("nproc")
        try:
            cpu_cores = int(cpu_cores.strip()) if cpu_cores.strip() else 1
        except ValueError:
            cpu_cores = 1

        # Get memory
        _, mem_info, _ = ssh.execute_command("free -g | grep Mem | awk '{print $2}'")
        try:
            memory_total_gb = float(mem_info.strip()) if mem_info.strip() else 1.0
        except ValueError:
            memory_total_gb = 1.0

        # Get disk info
        _, disk_info, _ = ssh.execute_command("df -h / | tail -1 | awk '{print $3, $2}'")
        disk_parts = disk_info.strip().split() if disk_info.strip() else ["0", "0"]
        try:
            disk_used_gb = float(disk_parts[0].rstrip('G')) if len(disk_parts) > 0 else 0.0
            disk_total_gb = float(disk_parts[1].rstrip('G')) if len(disk_parts) > 1 else 0.0
        except (ValueError, IndexError):
            disk_used_gb = 0.0
            disk_total_gb = 0.0

        # Check for GPU
        _, gpu_check, _ = ssh.execute_command("which nvidia-smi")
        gpu_present = gpu_check.strip() != "" and gpu_check.strip() != "/usr/bin/which:"

        return SystemInfo(
            hostname=hostname,
            os=os_info,
            cpu_cores=cpu_cores,
            memory_total_gb=memory_total_gb,
            disk_used_gb=disk_used_gb,
            disk_total_gb=disk_total_gb,
            gpu_present=gpu_present
        )
    finally:
        ssh.close()


@mcp.tool()
def ssh_mkdir(username: str, path: str, parents: bool = True, mode: str = "755",
              host: str = None, password: str = None) -> CommandResult:
    """Create directory on remote server

    Args:
        username: SSH username
        path: Directory path to create
        parents: Create parent directories if needed
        mode: Permission mode (default: 755)
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        CommandResult
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, message = ssh.connect()
        if not success:
            return CommandResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Connection failed: {message}"
            )

        exit_code, stdout, stderr = ssh.mkdir(path, parents=parents, mode=mode)

        return CommandResult(
            success=exit_code == 0,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr
        )
    finally:
        ssh.close()


@mcp.tool()
def ssh_list_files(username: str, path: str = "~", host: str = None, password: str = None) -> list[str]:
    """List files in directory on remote server

    Args:
        username: SSH username
        path: Directory path to list (default: home directory)
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        List of file/directory names
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, message = ssh.connect()
        if not success:
            return []

        exit_code, stdout, _ = ssh.execute_command(f"ls -1 {path}")

        if exit_code != 0:
            return []

        return [line for line in stdout.strip().split('\n') if line]
    finally:
        ssh.close()


@mcp.tool()
def ssh_upload_file(username: str, local_path: str, remote_path: str,
                    host: str = None, password: str = None) -> FileTransferResult:
    """Upload file from local machine to remote server

    Args:
        username: SSH username
        local_path: Path to local file to upload
        remote_path: Destination path on remote server
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        FileTransferResult with success status and message
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, conn_message = ssh.connect()
        if not success:
            return FileTransferResult(
                success=False,
                message=f"Connection failed: {conn_message}",
                local_path=local_path,
                remote_path=remote_path
            )

        success, message = ssh.upload_file(local_path, remote_path)

        return FileTransferResult(
            success=success,
            message=message,
            local_path=local_path,
            remote_path=remote_path
        )
    finally:
        ssh.close()


@mcp.tool()
def ssh_download_file(username: str, remote_path: str, local_path: str,
                      host: str = None, password: str = None) -> FileTransferResult:
    """Download file from remote server to local machine

    Args:
        username: SSH username
        remote_path: Path to file on remote server
        local_path: Destination path on local machine
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        FileTransferResult with success status and message
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection result
        success, conn_message = ssh.connect()
        if not success:
            return FileTransferResult(
                success=False,
                message=f"Connection failed: {conn_message}",
                local_path=local_path,
                remote_path=remote_path
            )

        success, message = ssh.download_file(remote_path, local_path)

        return FileTransferResult(
            success=success,
            message=message,
            local_path=local_path,
            remote_path=remote_path
        )
    finally:
        ssh.close()


class RsyncResult(BaseModel):
    """Result of rsync synchronization operation"""
    success: bool = Field(description="Whether the sync succeeded")
    direction: str = Field(description="Sync direction (push/pull)")
    local_path: str = Field(description="Local directory path")
    remote_path: str = Field(description="Remote directory path")
    files_transferred: int = Field(description="Number of files transferred")
    total_size: str = Field(description="Total size transferred")
    speed: str = Field(description="Transfer speed")
    message: str = Field(description="Human-readable result message")
    output: str = Field(description="Full rsync output")


@mcp.tool()
def ssh_rsync_sync(username: str, local_path: str, remote_path: str, direction: str = "push",
                   delete: bool = False, exclude: list[str] = None, dry_run: bool = False,
                   host: str = None, password: str = None) -> RsyncResult:
    """Sync directories between local and remote using rsync over SSH

    This tool uses rsync to efficiently synchronize directories. Only transfers changed files!

    Args:
        username: SSH username
        local_path: Local directory path
        remote_path: Remote directory path
        direction: Sync direction - "push" (local→remote) or "pull" (remote→local)
        delete: Delete files in destination that are not in source (default: False)
        exclude: List of patterns to exclude (e.g., ["node_modules", ".git", "*.log"])
        dry_run: Show what would happen without actually syncing (default: False)
        host: Remote host IP or hostname (optional)
        password: SSH password (optional)

    Returns:
        RsyncResult with transfer statistics and status
    """
    import subprocess
    import shutil

    # Check if rsync is available
    if not shutil.which("rsync"):
        return RsyncResult(
            success=False,
            direction=direction,
            local_path=local_path,
            remote_path=remote_path,
            files_transferred=0,
            total_size="0 B",
            speed="0 B/s",
            message="rsync is not installed on this system",
            output="Please install rsync:\n" +
                   "  Windows: Install Git for Windows from https://git-scm.com/download/win\n" +
                   "  Linux: sudo apt install rsync\n" +
                   "  macOS: brew install rsync"
        )

    ssh = get_ssh_connection(username, host, password)

    try:
        # Get host info for rsync
        if not host:
            # Try to get host from config
            for name, info in config_manager.list_hosts().items():
                if info['username'] == username:
                    host = info['host']
                    break

        # Build rsync command
        rsync_cmd = ["rsync", "-avz"]

        if delete:
            rsync_cmd.append("--delete")

        if dry_run:
            rsync_cmd.append("--dry-run")

        if exclude:
            for pattern in exclude:
                rsync_cmd.extend(["--exclude", pattern])

        # Build source and destination
        if direction == "push":
            # Local to remote
            source = local_path
            # Use SSH for remote destination
            dest = f"{username}@{host}:{remote_path}"
        else:
            # Remote to local
            source = f"{username}@{host}:{remote_path}"
            dest = local_path

        rsync_cmd.extend([source, dest])

        # Execute rsync
        result = subprocess.run(
            rsync_cmd,
            capture_output=True,
            text=True,
            timeout=300  # 5 minute timeout
        )

        # Parse output
        output_lines = result.stdout.split('\n')
        files_transferred = 0
        total_size = "0 B"
        speed = "0 B/s"

        for line in output_lines:
            if "Number of files:" in line:
                match = line.split("Number of files:")[1].strip()
                if match.isdigit():
                    files_transferred = int(match)
            if "Total transferred file size:" in line:
                total_size = line.split("Total transferred file size:")[1].strip()
            if "sent" in line and "received" in line:
                parts = line.split()
                for i, part in enumerate(parts):
                    if "bytes/sec" in part:
                        speed = f"{parts[i-2]} {parts[i-1]}/s"

        if result.returncode == 0:
            message = f"Rsync completed: {direction} {local_path} → {remote_path}"
            if dry_run:
                message = f"Rsync dry-run: {direction} {local_path} → {remote_path}"
        else:
            message = f"Rsync failed: {result.stderr}"

        return RsyncResult(
            success=result.returncode == 0,
            direction=direction,
            local_path=local_path,
            remote_path=remote_path,
            files_transferred=files_transferred,
            total_size=total_size,
            speed=speed,
            message=message,
            output=result.stdout
        )

    except subprocess.TimeoutExpired:
        return RsyncResult(
            success=False,
            direction=direction,
            local_path=local_path,
            remote_path=remote_path,
            files_transferred=0,
            total_size="0 B",
            speed="0 B/s",
            message="Rsync timed out after 5 minutes",
            output="Transfer took too long. Try syncing smaller directories."
        )
    except Exception as e:
        return RsyncResult(
            success=False,
            direction=direction,
            local_path=local_path,
            remote_path=remote_path,
            files_transferred=0,
            total_size="0 B",
            speed="0 B/s",
            message=f"Rsync error: {str(e)}",
            output=str(e)
        )


if __name__ == "__main__":
    # This runs when the server is started by Claude Desktop or other MCP clients

    print("SSH MCP Server starting...", file=sys.stderr)
    print("Available tools:", file=sys.stderr)
    print("  - ssh_execute: Execute commands on remote server", file=sys.stderr)
    print("  - ssh_gpu_status: Get GPU information", file=sys.stderr)
    print("  - ssh_system_info: Get system information", file=sys.stderr)
    print("  - ssh_mkdir: Create directories", file=sys.stderr)
    print("  - ssh_list_files: List files", file=sys.stderr)
    print("  - ssh_upload_file: Upload file from local to remote", file=sys.stderr)
    print("  - ssh_download_file: Download file from remote to local", file=sys.stderr)
    print("  - ssh_rsync_sync: Sync directories using rsync (NEW!)", file=sys.stderr)

    # Run the server using stdio
    mcp.run(transport="stdio")
