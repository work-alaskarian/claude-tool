"""
SSH MCP Server - Main FastMCP Server

This is the main MCP server that exposes SSH tools to Claude Desktop
and other MCP clients using FastMCP.
"""

import subprocess
import sys
from typing import Optional

from mcp.server.fastmcp import FastMCP
from pydantic import BaseModel, Field

from .config import ConfigManager
from .models import (
    CommandResult,
    FileListResult,
    FileTransferResult,
    GPUInfo,
    RsyncResult,
    SystemInfo,
)
from .ssh_client import SSHClient

# Create MCP server with FastMCP
mcp = FastMCP(
    name="SSH Remote Tool",
    instructions="Expert SSH server management tool. Execute commands, transfer files, "
    "and monitor remote Linux/Unix systems. All operations require username and either "
    "saved credentials or explicit host/password parameters.",
)

# Initialize config manager for saved credentials
_config_manager: Optional[ConfigManager] = None


def get_config_manager() -> ConfigManager:
    """Get or create config manager singleton"""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


def get_ssh_client(
    username: str, host: Optional[str] = None, password: Optional[str] = None, port: int = 22
) -> SSHClient:
    """
    Get SSH client, using saved credentials if available

    Args:
        username: SSH username
        host: Server hostname/IP (optional if saved)
        password: SSH password (optional if saved)
        port: SSH port (default: 22)

    Returns:
        Connected SSHClient instance

    Raises:
        ValueError: If connection parameters are missing
        ConnectionError: If connection fails
    """
    config = get_config_manager()

    # Try to find saved credentials
    if not host or not password:
        saved = config.find_host_by_username(username)
        if saved:
            host = host or saved.get("host")
            password = password or saved.get("password")
            port = saved.get("port", 22)

    if not host:
        raise ValueError(
            f"No host found for username '{username}'. "
            "Provide host parameter or save credentials first."
        )

    if not password:
        raise ValueError(
            f"No password saved for {username}@{host}. "
            "Provide password parameter or save credentials first."
        )

    # Create and connect client
    client = SSHClient(host, username, password, port)
    client.connect()
    return client


@mcp.tool()
def ssh_execute(
    username: str,
    command: str,
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> CommandResult:
    """
    Execute a shell command on a remote SSH server

    Use this tool to:
    - Run any shell command on a Linux/Unix server
    - Check server status (systemctl, service status, etc.)
    - Query system information
    - Execute administrative tasks

    Args:
        username: SSH login username (e.g., "root", "ubuntu")
        command: Shell command to execute (e.g., "ls -la", "systemctl status nginx")
        host: Server IP or hostname (optional if saved in config)
        password: SSH password (optional if saved in config)

    Returns:
        CommandResult with exit code, stdout, and stderr
    """
    try:
        with get_ssh_client(username, host, password) as client:
            exit_code, stdout, stderr = client.execute_command(command)
            return CommandResult(
                success=exit_code == 0,
                exit_code=exit_code,
                stdout=stdout,
                stderr=stderr,
            )
    except Exception as e:
        return CommandResult(
            success=False, exit_code=-1, stdout="", stderr=str(e)
        )


@mcp.tool()
def ssh_gpu_status(
    username: str,
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> GPUInfo:
    """
    Get GPU information from remote server using nvidia-smi

    Retrieves detailed GPU stats including memory, utilization, and temperature.

    Args:
        username: SSH username
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        GPUInfo with detailed GPU statistics
    """
    with get_ssh_client(username, host, password) as client:
        cmd = (
            "nvidia-smi --query-gpu=name,memory.total,memory.used,"
            "memory.free,utilization.gpu,temperature.gpu "
            "--format=csv,noheader,nounits"
        )
        exit_code, stdout, stderr = client.execute_command(cmd)

        if exit_code != 0 or not stdout:
            raise RuntimeError(f"nvidia-smi failed: {stderr}")

        parts = stdout.strip().split(", ")
        return GPUInfo(
            name=parts[0],
            memory_total_mb=int(parts[1]),
            memory_used_mb=int(parts[2]),
            memory_free_mb=int(parts[3]),
            utilization_percent=int(parts[4]),
            temperature_c=int(parts[5]),
        )


@mcp.tool()
def ssh_system_info(
    username: str,
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> SystemInfo:
    """
    Get system information from remote server

    Retrieves hostname, OS, CPU cores, memory, disk space, and GPU presence.

    Args:
        username: SSH username
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        SystemInfo with detailed system statistics
    """
    with get_ssh_client(username, host, password) as client:
        # Get hostname
        _, hostname, _ = client.execute_command("hostname")
        hostname = hostname.strip() or "unknown"

        # Get OS info
        _, os_info, _ = client.execute_command("uname -srs")
        os_info = os_info.strip() or "unknown"

        # Get CPU cores
        _, cpu_cores, _ = client.execute_command("nproc")
        try:
            cpu_cores = int(cpu_cores.strip()) if cpu_cores.strip() else 1
        except ValueError:
            cpu_cores = 1

        # Get memory in GB
        _, mem_info, _ = client.execute_command("free -g | grep Mem | awk '{print $2}'")
        try:
            memory_total_gb = float(mem_info.strip()) if mem_info.strip() else 1.0
        except ValueError:
            memory_total_gb = 1.0

        # Get disk info
        _, disk_info, _ = client.execute_command("df -h / | tail -1 | awk '{print $3, $2}'")
        disk_parts = disk_info.strip().split() if disk_info.strip() else ["0", "0"]
        try:
            disk_used_gb = float(disk_parts[0].rstrip("G")) if disk_parts else 0.0
            disk_total_gb = float(disk_parts[1].rstrip("G")) if len(disk_parts) > 1 else 0.0
        except (ValueError, IndexError):
            disk_used_gb = 0.0
            disk_total_gb = 0.0

        # Check for GPU
        _, gpu_check, _ = client.execute_command("which nvidia-smi")
        gpu_present = gpu_check.strip() != "" and gpu_check.strip() != "/usr/bin/which:"

        return SystemInfo(
            hostname=hostname,
            os=os_info,
            cpu_cores=cpu_cores,
            memory_total_gb=memory_total_gb,
            disk_used_gb=disk_used_gb,
            disk_total_gb=disk_total_gb,
            gpu_present=gpu_present,
        )


@mcp.tool()
def ssh_mkdir(
    username: str,
    path: str,
    parents: bool = True,
    mode: str = "755",
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> CommandResult:
    """
    Create directory on remote server

    Args:
        username: SSH username
        path: Directory path to create
        parents: Create parent directories if needed
        mode: Permission mode (default: "755")
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        CommandResult with mkdir status
    """
    try:
        with get_ssh_client(username, host, password) as client:
            exit_code, stdout, stderr = client.mkdir(path, parents=parents, mode=mode)
            return CommandResult(
                success=exit_code == 0, exit_code=exit_code, stdout=stdout, stderr=stderr
            )
    except Exception as e:
        return CommandResult(
            success=False, exit_code=-1, stdout="", stderr=str(e)
        )


@mcp.tool()
def ssh_list_files(
    username: str,
    path: str = "~",
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> FileListResult:
    """
    List files in directory on remote server

    Args:
        username: SSH username
        path: Directory path to list (default: home directory)
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        FileListResult with list of files and count
    """
    with get_ssh_client(username, host, password) as client:
        exit_code, stdout, _ = client.execute_command(f"ls -1 {path}")

        if exit_code != 0:
            return FileListResult(path=path, files=[], count=0)

        files = [line for line in stdout.strip().split("\n") if line]
        return FileListResult(path=path, files=files, count=len(files))


@mcp.tool()
def ssh_upload_file(
    username: str,
    local_path: str,
    remote_path: str,
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> FileTransferResult:
    """
    Upload file from local machine to remote server

    Args:
        username: SSH username
        local_path: Path to local file
        remote_path: Destination path on remote server
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        FileTransferResult with upload status
    """
    try:
        with get_ssh_client(username, host, password) as client:
            success, message = client.upload_file(local_path, remote_path)
            return FileTransferResult(
                success=success,
                message=message,
                local_path=local_path,
                remote_path=remote_path,
            )
    except Exception as e:
        return FileTransferResult(
            success=False,
            message=str(e),
            local_path=local_path,
            remote_path=remote_path,
        )


@mcp.tool()
def ssh_download_file(
    username: str,
    remote_path: str,
    local_path: str,
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> FileTransferResult:
    """
    Download file from remote server to local machine

    Args:
        username: SSH username
        remote_path: Path to file on remote server
        local_path: Destination path on local machine
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        FileTransferResult with download status
    """
    try:
        with get_ssh_client(username, host, password) as client:
            success, message = client.download_file(remote_path, local_path)
            return FileTransferResult(
                success=success,
                message=message,
                local_path=local_path,
                remote_path=remote_path,
            )
    except Exception as e:
        return FileTransferResult(
            success=False,
            message=str(e),
            local_path=local_path,
            remote_path=remote_path,
        )


@mcp.tool()
def ssh_rsync_sync(
    username: str,
    local_path: str,
    remote_path: str,
    direction: str = "push",
    delete: bool = False,
    exclude: list[str] | None = None,
    dry_run: bool = False,
    host: Optional[str] = None,
    password: Optional[str] = None,
) -> RsyncResult:
    """
    Sync directories using rsync over SSH

    Efficiently sync directories between local and remote using rsync.
    Only transfers changed files!

    Args:
        username: SSH username
        local_path: Local directory path
        remote_path: Remote directory path
        direction: "push" (local→remote) or "pull" (remote→local)
        delete: Delete files in destination not in source
        exclude: List of patterns to exclude (e.g., ["node_modules", ".git"])
        dry_run: Show what would happen without syncing
        host: Server IP or hostname (optional if saved)
        password: SSH password (optional if saved)

    Returns:
        RsyncResult with transfer statistics
    """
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
            message="rsync not installed. Install: apt install rsync or brew install rsync",
            output="",
        )

    config = get_config_manager()

    # Get host info if not provided
    if not host:
        saved = config.find_host_by_username(username)
        if saved:
            host = saved.get("host")

    if not host:
        raise ValueError(f"No host found for username '{username}'")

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
        source = local_path
        dest = f"{username}@{host}:{remote_path}"
    else:
        source = f"{username}@{host}:{remote_path}"
        dest = local_path

    rsync_cmd.extend([source, dest])

    try:
        # Execute rsync
        result = subprocess.run(
            rsync_cmd, capture_output=True, text=True, timeout=300
        )

        # Parse output
        files_transferred = 0
        total_size = "0 B"
        speed = "0 B/s"

        for line in result.stdout.split("\n"):
            if "Number of files:" in line:
                parts = line.split("Number of files:")[1].strip()
                if parts.isdigit():
                    files_transferred = int(parts)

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
            output=result.stdout,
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
            output="",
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
            output="",
        )


if __name__ == "__main__":
    # Run the MCP server
    print("SSH MCP Server v2.0 starting...", file=sys.stderr)
    print("Tools available:", file=sys.stderr)
    print("  - ssh_execute: Execute commands", file=sys.stderr)
    print("  - ssh_gpu_status: Get GPU info", file=sys.stderr)
    print("  - ssh_system_info: Get system info", file=sys.stderr)
    print("  - ssh_mkdir: Create directories", file=sys.stderr)
    print("  - ssh_list_files: List files", file=sys.stderr)
    print("  - ssh_upload_file: Upload files", file=sys.stderr)
    print("  - ssh_download_file: Download files", file=sys.stderr)
    print("  - ssh_rsync_sync: Sync directories", file=sys.stderr)

    mcp.run()
