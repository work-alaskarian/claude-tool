"""
Data models for SSH MCP Server

All Pydantic models for structured output following MCP best practices.
"""

from pydantic import BaseModel, Field


class CommandResult(BaseModel):
    """Result of SSH command execution"""

    success: bool = Field(description="Whether the command succeeded")
    exit_code: int = Field(description="Process exit code (0 = success)")
    stdout: str = Field(description="Standard output from the command")
    stderr: str = Field(description="Standard error output")


class GPUInfo(BaseModel):
    """GPU information from nvidia-smi"""

    name: str = Field(description="GPU model name")
    memory_total_mb: int = Field(description="Total GPU memory in MB")
    memory_used_mb: int = Field(description="Used GPU memory in MB")
    memory_free_mb: int = Field(description="Free GPU memory in MB")
    utilization_percent: int = Field(description="GPU utilization percentage")
    temperature_c: int = Field(description="GPU temperature in Celsius")


class SystemInfo(BaseModel):
    """System information from remote server"""

    hostname: str = Field(description="Server hostname")
    os: str = Field(description="Operating system")
    cpu_cores: int = Field(description="Number of CPU cores")
    memory_total_gb: float = Field(description="Total RAM in GB")
    disk_used_gb: float = Field(description="Used disk space in GB")
    disk_total_gb: float = Field(description="Total disk space in GB")
    gpu_present: bool = Field(description="Whether GPU is available")


class FileTransferResult(BaseModel):
    """Result of file transfer operation"""

    success: bool = Field(description="Whether the transfer succeeded")
    message: str = Field(description="Human-readable result message")
    local_path: str = Field(description="Local file path")
    remote_path: str = Field(description="Remote file path")


class FileListResult(BaseModel):
    """Result of directory listing"""

    path: str = Field(description="Directory path that was listed")
    files: list[str] = Field(description="List of file and directory names")
    count: int = Field(description="Total number of items")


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
