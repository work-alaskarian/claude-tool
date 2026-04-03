"""
SSH Client - Handles SSH connections and command execution

A clean wrapper around paramiko for SSH operations.
"""

import paramiko
from typing import Optional, Tuple


class SSHClient:
    """
    Simple SSH client for executing commands and transferring files.

    This wrapper provides a clean interface to paramiko for:
    - Command execution
    - File upload/download (SFTP)
    - Directory operations
    """

    def __init__(self, host: str, username: str, password: str, port: int = 22):
        """
        Initialize SSH client

        Args:
            host: Server hostname or IP
            username: SSH username
            password: SSH password
            port: SSH port (default: 22)
        """
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.client: Optional[paramiko.SSHClient] = None
        self._connected = False

    def connect(self, timeout: int = 30) -> None:
        """
        Establish SSH connection

        Args:
            timeout: Connection timeout in seconds

        Raises:
            ConnectionError: If connection fails
        """
        try:
            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                timeout=timeout,
                banner_timeout=timeout,
                auth_timeout=timeout,
                look_for_keys=False,
                allow_agent=False,
            )
            self._connected = True
        except Exception as e:
            raise ConnectionError(f"SSH connection failed: {str(e)}")

    def execute_command(
        self, command: str, timeout: int = 120
    ) -> Tuple[int, str, str]:
        """
        Execute a command on the remote server

        Args:
            command: Command to execute
            timeout: Command timeout in seconds

        Returns:
            Tuple of (exit_code, stdout, stderr)
        """
        if not self._connected:
            return -1, "", "Not connected to server"

        try:
            stdin, stdout, stderr = self.client.exec_command(
                command, timeout=timeout
            )
            exit_code = stdout.channel.recv_exit_status()
            stdout_str = stdout.read().decode("utf-8", errors="ignore")
            stderr_str = stderr.read().decode("utf-8", errors="ignore")
            return exit_code, stdout_str, stderr_str
        except Exception as e:
            return -1, "", f"Command execution error: {str(e)}"

    def mkdir(
        self, path: str, parents: bool = True, mode: str = "755"
    ) -> Tuple[int, str, str]:
        """
        Create directory on remote server

        Args:
            path: Directory path to create
            parents: Create parent directories if needed
            mode: Permission mode (e.g., "755")

        Returns:
            Tuple of (exit_code, stdout, stderr)
        """
        p_flag = "-p" if parents else ""
        cmd = f"mkdir {p_flag} -m {mode} {path}"
        return self.execute_command(cmd)

    def upload_file(
        self, local_path: str, remote_path: str
    ) -> Tuple[bool, str]:
        """
        Upload file to remote server using SFTP

        Args:
            local_path: Local file path
            remote_path: Remote destination path

        Returns:
            Tuple of (success, message)
        """
        if not self._connected:
            return False, "Not connected to server"

        try:
            sftp = self.client.open_sftp()
            sftp.put(local_path, remote_path)
            sftp.close()
            return True, f"Uploaded {local_path} to {remote_path}"
        except FileNotFoundError:
            return False, f"Local file not found: {local_path}"
        except Exception as e:
            return False, f"Upload failed: {str(e)}"

    def download_file(
        self, remote_path: str, local_path: str
    ) -> Tuple[bool, str]:
        """
        Download file from remote server using SFTP

        Args:
            remote_path: Remote file path
            local_path: Local destination path

        Returns:
            Tuple of (success, message)
        """
        if not self._connected:
            return False, "Not connected to server"

        try:
            sftp = self.client.open_sftp()
            sftp.get(remote_path, local_path)
            sftp.close()
            return True, f"Downloaded {remote_path} to {local_path}"
        except FileNotFoundError:
            return False, f"Remote file not found: {remote_path}"
        except Exception as e:
            return False, f"Download failed: {str(e)}"

    def close(self) -> None:
        """Close SSH connection"""
        if self.client:
            self.client.close()
            self._connected = False

    def __enter__(self):
        """Context manager entry"""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
