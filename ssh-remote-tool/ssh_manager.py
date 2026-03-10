#!/usr/bin/env python3
"""
SSH Remote Manager - Core SSH connection and command execution handler
"""

import paramiko
import time
import socket
from typing import Optional, List, Tuple


class SSHManager:
    """Manages SSH connections and command execution"""

    def __init__(self, host: str, username: str, password: str, port: int = 22):
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.client: Optional[paramiko.SSHClient] = None
        self.shell: Optional[paramiko.Channel] = None

    def connect(self, timeout: int = 30) -> Tuple[bool, str]:
        """
        Establish SSH connection to remote host

        Args:
            timeout: Connection timeout in seconds

        Returns:
            Tuple of (success: bool, message: str)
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
                allow_agent=False
            )
            return True, f"Connected to {self.host}"
        except socket.timeout:
            return False, f"Connection timeout to {self.host}:{self.port} (timeout={timeout}s)"
        except paramiko.AuthenticationException:
            return False, f"Authentication failed for {self.username}@{self.host}"
        except paramiko.SSHException as e:
            return False, f"SSH error: {str(e)}"
        except Exception as e:
            return False, f"Connection error: {str(e)}"

    def execute_command(self, command: str, timeout: int = 120) -> Tuple[int, str, str]:
        """
        Execute a single command on remote host

        Args:
            command: Command to execute
            timeout: Command timeout in seconds

        Returns:
            Tuple of (exit_code, stdout, stderr)
        """
        if not self.client:
            return -1, "", "Not connected to remote host"

        try:
            stdin, stdout, stderr = self.client.exec_command(command, timeout=timeout)
            exit_code = stdout.channel.recv_exit_status()
            stdout_str = stdout.read().decode('utf-8', errors='ignore')
            stderr_str = stderr.read().decode('utf-8', errors='ignore')
            return exit_code, stdout_str, stderr_str
        except paramiko.SSHException as e:
            return -1, "", f"Command execution error: {str(e)}"
        except socket.timeout:
            return -1, "", f"Command timeout after {timeout} seconds"
        except Exception as e:
            return -1, "", f"Unexpected error: {str(e)}"

    def execute_commands(self, commands: List[str], stop_on_error: bool = False) -> List[dict]:
        """
        Execute multiple commands in sequence

        Args:
            commands: List of commands to execute
            stop_on_error: Stop execution if a command fails

        Returns:
            List of results with command, exit_code, stdout, stderr
        """
        results = []
        for cmd in commands:
            exit_code, stdout, stderr = self.execute_command(cmd)
            results.append({
                'command': cmd,
                'exit_code': exit_code,
                'stdout': stdout,
                'stderr': stderr,
                'success': exit_code == 0
            })
            if stop_on_error and exit_code != 0:
                break
        return results

    def mkdir(self, path: str, parents: bool = True, mode: str = '755') -> Tuple[int, str, str]:
        """
        Create directory on remote host

        Args:
            path: Directory path to create
            parents: Create parent directories if needed (-p flag)
            mode: Permission mode (e.g., '755', '644')

        Returns:
            Tuple of (exit_code, stdout, stderr)
        """
        cmd = f"mkdir -{'p' if parents else ''} -m {mode} {path}"
        return self.execute_command(cmd)

    def file_exists(self, path: str) -> bool:
        """Check if file or directory exists on remote host"""
        exit_code, _, _ = self.execute_command(f"test -e {path}")
        return exit_code == 0

    def upload_file(self, local_path: str, remote_path: str) -> Tuple[bool, str]:
        """
        Upload file from local to remote host using SCP/SFTP

        Args:
            local_path: Path to local file
            remote_path: Destination path on remote host

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.client:
            return False, "Not connected to remote host"

        try:
            sftp = self.client.open_sftp()
            sftp.put(local_path, remote_path)
            sftp.close()
            return True, f"Uploaded {local_path} to {remote_path}"
        except FileNotFoundError:
            return False, f"Local file not found: {local_path}"
        except PermissionError:
            return False, f"Permission denied for {remote_path}"
        except Exception as e:
            return False, f"Upload failed: {str(e)}"

    def download_file(self, remote_path: str, local_path: str) -> Tuple[bool, str]:
        """
        Download file from remote host to local using SCP/SFTP

        Args:
            remote_path: Path to file on remote host
            local_path: Destination path on local machine

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.client:
            return False, "Not connected to remote host"

        try:
            sftp = self.client.open_sftp()
            sftp.get(remote_path, local_path)
            sftp.close()
            return True, f"Downloaded {remote_path} to {local_path}"
        except FileNotFoundError:
            return False, f"Remote file not found: {remote_path}"
        except PermissionError:
            return False, f"Permission denied for {local_path}"
        except Exception as e:
            return False, f"Download failed: {str(e)}"

    def get_shell(self) -> paramiko.Channel:
        """
        Open interactive shell session

        Returns:
            SSH channel for interactive use
        """
        if not self.client:
            raise ConnectionError("Not connected to remote host")

        self.shell = self.client.invoke_shell()
        self.shell.settimeout(0.1)  # Non-blocking for interactive use
        return self.shell

    def close(self):
        """Close SSH connection"""
        if self.shell:
            self.shell.close()
            self.shell = None
        if self.client:
            self.client.close()
            self.client = None

    def __enter__(self):
        """Context manager entry"""
        success, msg = self.connect()
        if not success:
            raise ConnectionError(msg)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
