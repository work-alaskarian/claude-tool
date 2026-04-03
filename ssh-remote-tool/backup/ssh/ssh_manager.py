#!/usr/bin/env python3
"""
SSH Manager with security hardening and proper host key verification
"""

import paramiko
import time
import socket
import os
import base64
import hashlib
from typing import Optional, Tuple, List
from pathlib import Path

# Import security validators
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))
from core.security_validator import InputValidator, ValidationError


class SecurityWarning(UserWarning):
    """Security-related warning"""
    pass


class SSHManager:
    """
    Manages SSH connections with security best practices

    This class provides secure SSH connections with:
    - Proper host key verification
    - Input validation
    - Secure file operations
    - Command validation support
    """

    def __init__(self, host: str, username: str, password: str,
                 port: int = 22, strict_host_key_checking: bool = True):
        """
        Initialize SSH manager

        Args:
            host: Remote host address
            username: SSH username
            password: SSH password
            port: SSH port (default: 22)
            strict_host_key_checking: Enable strict host key verification (default: True)
        """
        # Validate inputs
        validator = InputValidator()
        self.host = validator.validate_hostname(host)
        self.username = validator.validate_username(username)
        self.password = password  # Password is not validated to allow special chars
        self.port = validator.validate_port(port)
        self.strict_host_key_checking = strict_host_key_checking

        self.client: Optional[paramiko.SSHClient] = None
        self.shell: Optional[paramiko.Channel] = None
        self.known_hosts_file = Path.home() / '.ssh' / 'known_hosts'

    def _load_known_hosts(self) -> paramiko.HostKeys:
        """Load known hosts from file"""
        host_keys = paramiko.HostKeys()
        if self.known_hosts_file.exists():
            try:
                host_keys.load(str(self.known_hosts_file))
            except Exception as e:
                import warnings
                warnings.warn(f"Failed to load known_hosts: {e}", SecurityWarning)
        return host_keys

    def _get_key_fingerprint(self, key: paramiko.PKey) -> str:
        """Get SSH key fingerprint"""
        key_bytes = key.asbytes()
        fingerprint = hashlib.sha256(key_bytes).digest()
        return 'SHA256:' + base64.b64encode(fingerprint).decode('utf-8').rstrip('=')

    def connect(self, timeout: int = 30, max_retries: int = 3,
               backoff_factor: float = 2.0) -> Tuple[bool, str]:
        """
        Establish SSH connection with proper host key verification

        Args:
            timeout: Connection timeout in seconds
            max_retries: Number of retry attempts
            backoff_factor: Exponential backoff multiplier

        Returns:
            Tuple of (success: bool, message: str)
        """
        for attempt in range(max_retries):
            try:
                self.client = paramiko.SSHClient()

                # Load known hosts
                host_keys = self._load_known_hosts()

                # Check if we know this host
                known_key = host_keys.get(self.host, self.port)

                if self.strict_host_key_checking:
                    if known_key:
                        # We know this host - verify the key
                        self.client.load_host_keys(str(self.known_hosts_file))
                        # Use RejectPolicy for unknown hosts
                        self.client.set_missing_host_key_policy(paramiko.RejectPolicy())
                    else:
                        # Unknown host - for now, use RejectPolicy to require manual setup
                        # In production, you'd want to prompt the user to accept the key
                        import warnings
                        warnings.warn(
                            f"Unknown host {self.host}. Add host key first using: "
                            f"ssh-keyscan {self.host} >> ~/.ssh/known_hosts",
                            SecurityWarning
                        )
                        return False, (
                            f"Host key verification failed for {self.host}:{self.port}\n"
                            f"The authenticity of host '{self.host}' can't be established.\n"
                            f"Please add the host key to {self.known_hosts_file} first:\n"
                            f"  ssh-keyscan {self.host} >> ~/.ssh/known_hosts"
                        )

                    # Connect with verification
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

                else:
                    # Non-strict mode (not recommended, but may be needed for some use cases)
                    import warnings
                    warnings.warn(
                        f"Host key checking disabled for {self.host} - INSECURE!",
                        SecurityWarning
                    )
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

                    return True, f"Connected to {self.host} (INSECURE - no host key verification)"

            except socket.timeout:
                if attempt == max_retries - 1:
                    return False, f"Connection timeout to {self.host}:{self.port} after {max_retries} attempts"
                # Exponential backoff
                wait_time = backoff_factor ** attempt
                time.sleep(wait_time)

            except paramiko.AuthenticationException:
                return False, f"Authentication failed for {self.username}@{self.host}"

            except paramiko.SSHException as e:
                if "host key" in str(e).lower():
                    return False, f"Host key verification failed: {str(e)}"
                return False, f"SSH error: {str(e)}"

            except Exception as e:
                return False, f"Connection error: {str(e)}"

        return False, "Max retries exceeded"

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
        # Validate path
        validator = InputValidator()
        try:
            path = validator.validate_path(path)
            validator.validate_mode(mode)
        except ValidationError as e:
            return -1, "", f"Validation error: {str(e)}"

        # Quote the path to prevent injection
        safe_path = validator.quote_shell_arg(path)
        cmd = f"mkdir -{'p' if parents else ''} -m {mode} {safe_path}"
        return self.execute_command(cmd)

    def file_exists(self, path: str) -> bool:
        """Check if file or directory exists on remote host"""
        validator = InputValidator()
        try:
            path = validator.validate_path(path)
        except ValidationError:
            return False

        safe_path = validator.quote_shell_arg(path)
        exit_code, _, _ = self.execute_command(f"test -e {safe_path}")
        return exit_code == 0

    def upload_file(self, local_path: str, remote_path: str) -> Tuple[bool, str]:
        """
        Upload file from local to remote host using SFTP

        Args:
            local_path: Path to local file
            remote_path: Destination path on remote host

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.client:
            return False, "Not connected to remote host"

        # Validate file operation
        validator = InputValidator()
        try:
            local_path = validator.validate_path(local_path)
            remote_path = validator.validate_path(remote_path)

            # Check file operation security
            valid, error = validator.validate_file_operation(local_path, remote_path, 'upload')
            if not valid:
                return False, f"Upload blocked: {error}"
        except ValidationError as e:
            return False, f"Validation error: {str(e)}"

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
        Download file from remote host to local using SFTP

        Args:
            remote_path: Path to file on remote host
            local_path: Destination path on local machine

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.client:
            return False, "Not connected to remote host"

        # Validate file operation
        validator = InputValidator()
        try:
            local_path = validator.validate_path(local_path)
            remote_path = validator.validate_path(remote_path)

            # Check file operation security
            valid, error = validator.validate_file_operation(local_path, remote_path, 'download')
            if not valid:
                return False, f"Download blocked: {error}"
        except ValidationError as e:
            return False, f"Validation error: {str(e)}"

        try:
            sftp = self.client.open_sftp()

            # Check remote file size
            try:
                attrs = sftp.stat(remote_path)
                if attrs.st_size > InputValidator.MAX_FILE_SIZE:
                    sftp.close()
                    return False, f"Remote file too large: {attrs.st_size} bytes"
            except IOError:
                sftp.close()
                return False, f"Remote file not found: {remote_path}"

            sftp.get(remote_path, local_path)
            sftp.close()
            return True, f"Downloaded {remote_path} to {local_path}"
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
