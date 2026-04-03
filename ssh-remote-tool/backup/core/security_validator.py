#!/usr/bin/env python3
"""
Input validation and security utilities for SSH operations
"""

import re
import shlex
import os
from typing import Optional, Tuple, List
from pathlib import Path
from enum import Enum


class ValidationError(Exception):
    """Raised when input validation fails"""
    pass


class RiskLevel(Enum):
    """Risk level of commands"""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class InputValidator:
    """Validate and sanitize user inputs"""

    # Dangerous shell characters
    DANGEROUS_CHARS = [';', '&&', '||', '`', '$(', '|', '\n', '\r', '\x00']

    # Maximum lengths
    MAX_PATH_LENGTH = 4096
    MAX_COMMAND_LENGTH = 10000
    MAX_HOSTNAME_LENGTH = 253
    MAX_USERNAME_LENGTH = 32

    # Blocked path patterns
    BLOCKED_PATH_PATTERNS = [
        r'\.\./.*',  # Path traversal
        r'\.\.\\.*',  # Windows path traversal
    ]

    # Blocked remote paths for file operations
    BLOCKED_REMOTE_PATHS = [
        '/etc/passwd', '/etc/shadow', '/etc/sudoers',
        '/root/.ssh', '/root/.ssh/id_rsa', '/root/.ssh/id_ed25519',
        '/etc/ssh', '/usr/bin', '/usr/sbin', '/bin', '/sbin'
    ]

    # Safe file extensions
    SAFE_EXTENSIONS = {'.txt', '.log', '.csv', '.json', '.xml', '.yaml', '.yml',
                      '.md', '.py', '.js', '.ts', '.html', '.css', '.sh', '.bat'}

    # Maximum file size for transfers (100 MB)
    MAX_FILE_SIZE = 100 * 1024 * 1024

    @staticmethod
    def validate_path(path: str) -> str:
        """
        Validate and sanitize file path

        Args:
            path: Path to validate

        Returns:
            Sanitized path

        Raises:
            ValidationError: If validation fails
        """
        if not path:
            raise ValidationError("Path cannot be empty")

        # Remove null bytes
        path = path.replace('\x00', '')

        # Check length
        if len(path) > InputValidator.MAX_PATH_LENGTH:
            raise ValidationError(f"Path too long: {len(path)} > {InputValidator.MAX_PATH_LENGTH}")

        # Check for dangerous characters in paths (for commands)
        # Note: Allow some characters for legitimate paths
        if '`' in path or '$(' in path:
            raise ValidationError("Path contains command injection characters")

        # Check for path traversal patterns
        for pattern in InputValidator.BLOCKED_PATH_PATTERNS:
            if re.search(pattern, path):
                raise ValidationError("Path traversal detected")

        return path

    @staticmethod
    def validate_hostname(hostname: str) -> str:
        """
        Validate hostname or IP address

        Args:
            hostname: Hostname to validate

        Returns:
            Validated hostname

        Raises:
            ValidationError: If validation fails
        """
        if not hostname:
            raise ValidationError("Hostname cannot be empty")

        hostname = hostname.strip()

        # Check length
        if len(hostname) > InputValidator.MAX_HOSTNAME_LENGTH:
            raise ValidationError(f"Hostname too long: {len(hostname)}")

        # Check for IP address format
        ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        if re.match(ip_pattern, hostname):
            # Validate each octet
            octets = hostname.split('.')
            for octet in octets:
                if not 0 <= int(octet) <= 255:
                    raise ValidationError(f"Invalid IP address: {hostname}")
            return hostname

        # Check for valid hostname
        hostname_pattern = r'^[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z0-9]([a-zA-Z0-9\-]{0,61}[a-zA-Z0-9])?)*$'
        if not re.match(hostname_pattern, hostname):
            raise ValidationError(f"Invalid hostname: {hostname}")

        return hostname

    @staticmethod
    def validate_username(username: str) -> str:
        """
        Validate username

        Args:
            username: Username to validate

        Returns:
            Validated username

        Raises:
            ValidationError: If validation fails
        """
        if not username:
            raise ValidationError("Username cannot be empty")

        username = username.strip()

        # Check length
        if len(username) > InputValidator.MAX_USERNAME_LENGTH:
            raise ValidationError(f"Username too long: {len(username)}")

        # Check for valid characters
        if not re.match(r'^[a-zA-Z0-9_\-\.]+$', username):
            raise ValidationError(f"Invalid username: {username}")

        return username

    @staticmethod
    def validate_command(command: str) -> str:
        """
        Validate command string (basic validation)

        Args:
            command: Command to validate

        Returns:
            Validated command

        Raises:
            ValidationError: If validation fails
        """
        if not command:
            raise ValidationError("Command cannot be empty")

        # Remove null bytes
        command = command.replace('\x00', '')

        # Check length
        if len(command) > InputValidator.MAX_COMMAND_LENGTH:
            raise ValidationError(f"Command too long: {len(command)}")

        return command

    @staticmethod
    def quote_shell_arg(arg: str) -> str:
        """
        Safely quote argument for shell

        Args:
            arg: Argument to quote

        Returns:
            Safely quoted argument
        """
        return shlex.quote(arg)

    @staticmethod
    def validate_port(port: int) -> int:
        """
        Validate port number

        Args:
            port: Port number

        Returns:
            Validated port

        Raises:
            ValidationError: If validation fails
        """
        if not isinstance(port, int):
            raise ValidationError("Port must be an integer")

        if not 1 <= port <= 65535:
            raise ValidationError(f"Port out of range: {port}")

        return port

    @staticmethod
    def validate_mode(mode: str) -> str:
        """
        Validate Unix permission mode

        Args:
            mode: Mode string (e.g., '755', '644')

        Returns:
            Validated mode

        Raises:
            ValidationError: If validation fails
        """
        if not re.match(r'^[0-7]{3,4}$', mode):
            raise ValidationError(f"Invalid mode: {mode}")

        return mode

    @staticmethod
    def validate_file_operation(local_path: str, remote_path: str,
                                operation: str) -> Tuple[bool, str]:
        """
        Validate file transfer operation

        Args:
            local_path: Local file path
            remote_path: Remote file path
            operation: 'upload' or 'download'

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Validate remote path against blocked patterns
        for blocked in InputValidator.BLOCKED_REMOTE_PATHS:
            if remote_path == blocked or remote_path.startswith(blocked + '/'):
                return False, f"Access denied to sensitive path: {remote_path}"

        # Prevent path traversal
        if '../' in remote_path or '..\\' in remote_path:
            return False, "Path traversal detected"

        # For uploads, check local file
        if operation == 'upload':
            if not os.path.exists(local_path):
                return False, f"Local file not found: {local_path}"

            file_size = os.path.getsize(local_path)
            if file_size > InputValidator.MAX_FILE_SIZE:
                return False, f"File too large: {file_size} bytes"

            # Check file extension (warn but allow)
            ext = Path(local_path).suffix.lower()
            if ext and ext not in InputValidator.SAFE_EXTENSIONS:
                # Just warn, don't block
                pass

        # Only allow uploads to safe locations
        if operation == 'upload':
            if not (remote_path.startswith('/home/') or
                    remote_path.startswith('/tmp/') or
                    remote_path.startswith('~/') or
                    remote_path.startswith('./')):
                return False, "Upload denied: can only upload to /home/, /tmp/, ~/, or ./"

        return True, "OK"


class CommandValidator:
    """Validate and categorize commands by risk"""

    # Commands that are inherently dangerous
    DANGEROUS_COMMANDS = {
        # File deletion
        'rm': RiskLevel.HIGH,
        'shred': RiskLevel.HIGH,

        # Disk operations
        'dd': RiskLevel.CRITICAL,
        'mkfs': RiskLevel.CRITICAL,
        'fdisk': RiskLevel.CRITICAL,
        'format': RiskLevel.CRITICAL,

        # System control
        'shutdown': RiskLevel.CRITICAL,
        'reboot': RiskLevel.CRITICAL,
        'poweroff': RiskLevel.CRITICAL,
        'halt': RiskLevel.CRITICAL,
        'systemctl': RiskLevel.HIGH,
        'service': RiskLevel.HIGH,

        # User management
        'passwd': RiskLevel.HIGH,
        'usermod': RiskLevel.HIGH,
        'userdel': RiskLevel.CRITICAL,
        'useradd': RiskLevel.HIGH,

        # Permission changes
        'chmod': RiskLevel.MEDIUM,
        'chown': RiskLevel.MEDIUM,
        'chgrp': RiskLevel.MEDIUM,

        # Firewall
        'iptables': RiskLevel.CRITICAL,
        'ufw': RiskLevel.HIGH,
        'firewall-cmd': RiskLevel.HIGH,

        # Scheduling
        'crontab': RiskLevel.HIGH,
        'at': RiskLevel.HIGH,
        'batch': RiskLevel.HIGH,

        # Network tools
        'wget': RiskLevel.MEDIUM,
        'curl': RiskLevel.MEDIUM,
        'nc': RiskLevel.HIGH,
        'netcat': RiskLevel.HIGH,
        'telnet': RiskLevel.MEDIUM,

        # Privilege escalation
        'sudo': RiskLevel.CRITICAL,
        'su': RiskLevel.CRITICAL,
        'doas': RiskLevel.CRITICAL,

        # Package managers
        'apt': RiskLevel.HIGH,
        'apt-get': RiskLevel.HIGH,
        'yum': RiskLevel.HIGH,
        'dnf': RiskLevel.HIGH,
        'pacman': RiskLevel.HIGH,
        'pip': RiskLevel.MEDIUM,
    }

    # Blocked command patterns
    BLOCKED_PATTERNS = [
        r'rm\s+-rf\s+/',
        r'rm\s+-rf\s+/\*',
        r'dd\s+if=/dev/zero',
        r'mkfs.*dev/sd',
        r':\(\)\s*{\s*:\s*\|\s*:\s*&\s*}\s*;',  # Fork bomb
        r'>\s*/dev/sd',  # Overwriting disks
        r'chmod\s+000',  # Removing all permissions
    ]

    # Commands that are always safe
    SAFE_COMMANDS = {
        'ls', 'pwd', 'cd', 'echo', 'head', 'tail', 'less', 'more',
        'grep', 'find', 'wc', 'sort', 'uniq', 'cut', 'awk', 'sed',
        'date', 'uptime', 'whoami', 'id', 'hostname', 'uname',
        'df', 'du', 'free', 'top', 'htop', 'ps',
        'nvidia-smi',  # GPU status
        'python', 'python3', 'node', 'npm',  # Development
    }

    def __init__(self, allow_dangerous: bool = False):
        """
        Initialize validator

        Args:
            allow_dangerous: Whether to allow dangerous commands
        """
        self.allow_dangerous = allow_dangerous
        self.approved_commands: set = set()

    def analyze_command(self, command: str) -> Tuple[bool, str, RiskLevel]:
        """
        Analyze command for security risks

        Args:
            command: Command to analyze

        Returns:
            Tuple of (is_allowed, reason, risk_level)
        """
        # Extract base command
        parts = command.strip().split()
        if not parts:
            return False, "Empty command", RiskLevel.MEDIUM

        base_cmd = parts[0]

        # Check blocked patterns first
        for pattern in self.BLOCKED_PATTERNS:
            if re.search(pattern, command):
                return False, f"Blocked command pattern: {pattern}", RiskLevel.CRITICAL

        # Check if always safe
        if base_cmd in self.SAFE_COMMANDS:
            return True, "Command is safe", RiskLevel.SAFE

        # Check if dangerous
        if base_cmd in self.DANGEROUS_COMMANDS:
            risk_level = self.DANGEROUS_COMMANDS[base_cmd]

            if not self.allow_dangerous:
                return False, (
                    f"Dangerous command '{base_cmd}' requires explicit approval. "
                    f"Set allow_dangerous=True to authorize."
                ), risk_level

            # Check if explicitly approved
            if command not in self.approved_commands:
                return False, (
                    f"Command '{base_cmd}' requires explicit approval. "
                    f"Use approve_command() first."
                ), risk_level

            return True, f"Dangerous command approved: {base_cmd}", risk_level

        # Unknown command - medium risk
        return True, "Unknown command - proceed with caution", RiskLevel.MEDIUM

    def approve_command(self, command: str):
        """
        Approve a dangerous command for execution

        Args:
            command: Command to approve
        """
        self.approved_commands.add(command)

    def revoke_approval(self, command: str):
        """
        Revoke approval for a command

        Args:
            command: Command to revoke
        """
        self.approved_commands.discard(command)

    def clear_all_approvals(self):
        """Clear all command approvals"""
        self.approved_commands.clear()

    def is_safe_command(self, command: str) -> bool:
        """
        Check if command is in the safe list

        Args:
            command: Command to check

        Returns:
            True if command is safe
        """
        base_cmd = command.strip().split()[0] if command.strip().split() else ''
        return base_cmd in self.SAFE_COMMANDS

    def is_dangerous_command(self, command: str) -> bool:
        """
        Check if command is dangerous

        Args:
            command: Command to check

        Returns:
            True if command is dangerous
        """
        base_cmd = command.strip().split()[0] if command.strip().split() else ''
        return base_cmd in self.DANGEROUS_COMMANDS


# Global validator instances
validator = InputValidator()
command_validator = CommandValidator(allow_dangerous=False)
