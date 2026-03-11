# Security Hardening Implementation Guide

## Quick Reference

This guide provides specific code implementations to fix the security vulnerabilities identified in the security audit report.

---

## Table of Contents
1. [Credential Encryption](#1-credential-encryption)
2. [Host Key Verification](#2-host-key-verification)
3. [Input Validation](#3-input-validation)
4. [Command Validation](#4-command-validation)
5. [File Operation Security](#5-file-operation-security)
6. [Audit Logging](#6-audit-logging)
7. [Rate Limiting](#7-rate-limiting)
8. [Authorization Layer](#8-authorization-layer)
9. [Session Management](#9-session-management)
10. [Testing Security Fixes](#10-testing-security-fixes)

---

## 1. Credential Encryption

### Implementation Steps

#### Step 1: Install dependencies
```bash
pip install keyring cryptography
```

#### Step 2: Create secure config manager

Create `secure_config.py`:

```python
#!/usr/bin/env python3
"""
Secure configuration manager with encrypted credential storage
"""

import yaml
import os
import keyring
import base64
from pathlib import Path
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
import getpass


class SecureConfigManager:
    """Manages SSH connection configurations with encrypted credentials"""

    def __init__(self, config_path: str = None, master_password: str = None):
        if config_path is None:
            # Use XDG config directory
            xdg_config = os.environ.get('XDG_CONFIG_HOME',
                                      os.path.join(Path.home(), '.config'))
            config_path = os.path.join(xdg_config, 'ssh-remote', 'config.yaml')

        self.config_path = config_path
        self.config_dir = os.path.dirname(config_path)
        self.config: Dict[str, Any] = {}
        self.cipher: Optional[Fernet] = None

        self._ensure_config_dir()
        self._setup_encryption(master_password)
        self.load()

    def _ensure_config_dir(self):
        """Create config directory with secure permissions"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir, mode=0o700)

    def _setup_encryption(self, master_password: str = None):
        """Setup encryption cipher"""
        # Try system keyring first
        encryption_key = keyring.get_password("ssh-remote", "encryption-key")

        if encryption_key:
            # Use key from keyring
            key_bytes = base64.urlsafe_b64decode(encryption_key.encode())
            self.cipher = Fernet(key_bytes)
        elif master_password:
            # Derive key from master password
            self._setup_key_from_password(master_password)
        else:
            # Generate new key and save to keyring
            new_key = Fernet.generate_key()
            encryption_key = base64.urlsafe_b64encode(new_key).decode()

            try:
                keyring.set_password("ssh-remote", "encryption-key", encryption_key)
                self.cipher = Fernet(new_key)
            except Exception as e:
                # Fallback to password-based encryption
                print("Warning: Could not access system keyring")
                print("Please provide a master password for encryption:")
                master_password = getpass.getpass("Master password: ")
                self._setup_key_from_password(master_password)

    def _setup_key_from_password(self, password: str):
        """Derive encryption key from password using PBKDF2"""
        # Use a fixed salt for simplicity (in production, use random salt per installation)
        salt = b'ssh-remote-tool-salt-2025'
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        self.cipher = Fernet(key)

    def _encrypt_password(self, password: str) -> str:
        """Encrypt password before storing"""
        if not password:
            return None
        encrypted = self.cipher.encrypt(password.encode())
        return base64.urlsafe_b64encode(encrypted).decode()

    def _decrypt_password(self, encrypted: str) -> str:
        """Decrypt password from storage"""
        if not encrypted:
            return None
        try:
            decoded = base64.urlsafe_b64decode(encrypted.encode())
            return self.cipher.decrypt(decoded).decode()
        except Exception:
            # Password might be in old plaintext format
            return encrypted

    def load(self):
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = {'hosts': {}, 'version': '2.0'}

    def save(self):
        """Save configuration to file with secure permissions"""
        # Set restrictive umask before saving
        old_umask = os.umask(0o077)

        try:
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False)
        finally:
            os.umask(old_umask)

    def add_host(self, name: str, host: str, username: str, password: str = None, port: int = 22):
        """Add or update a host configuration with encrypted password"""
        self.config['hosts'][name] = {
            'host': host,
            'username': username,
            'port': port
        }
        if password:
            self.config['hosts'][name]['password'] = self._encrypt_password(password)
        self.save()

    def get_host(self, name: str) -> Optional[Dict[str, Any]]:
        """Get host configuration by name with decrypted password"""
        host_info = self.config.get('hosts', {}).get(name)
        if host_info and 'password' in host_info:
            host_info = host_info.copy()
            host_info['password'] = self._decrypt_password(host_info['password'])
        return host_info

    def list_hosts(self) -> Dict[str, Dict[str, Any]]:
        """List all configured hosts (without passwords)"""
        hosts = {}
        for name, info in self.config.get('hosts', {}).items():
            hosts[name] = {
                'host': info['host'],
                'username': info['username'],
                'port': info.get('port', 22)
            }
        return hosts

    def remove_host(self, name: str) -> bool:
        """Remove a host configuration"""
        if name in self.config.get('hosts', {}):
            del self.config['hosts'][name]
            self.save()
            return True
        return False

    def migrate_old_config(self, old_config_path: str):
        """Migrate old plaintext config to encrypted format"""
        if not os.path.exists(old_config_path):
            return

        print(f"Migrating configuration from {old_config_path}...")

        with open(old_config_path, 'r') as f:
            old_config = yaml.safe_load(f) or {}

        for name, info in old_config.get('hosts', {}).items():
            self.add_host(
                name,
                info['host'],
                info['username'],
                info.get('password'),
                info.get('port', 22)
            )

        # Backup old config
        backup_path = old_config_path + '.backup'
        os.rename(old_config_path, backup_path)
        print(f"Migration complete. Old config backed up to {backup_path}")
```

#### Step 3: Migration script

Create `scripts/migrate_to_encrypted.py`:

```python
#!/usr/bin/env python3
"""
Migration script to convert existing plaintext config to encrypted format
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from secure_config import SecureConfigManager


def main():
    old_config_path = os.path.join(Path.home(), '.ssh-remote', 'config.yaml')

    if not os.path.exists(old_config_path):
        print("No existing configuration found.")
        return

    print("=" * 60)
    print("SSH Remote Tool - Security Migration")
    print("=" * 60)
    print()
    print("This script will migrate your existing SSH configuration")
    print("to use encrypted credential storage.")
    print()
    print("Your passwords will be encrypted and stored securely.")
    print()

    response = input("Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Migration cancelled.")
        return

    # Optionally set master password
    master_password = input("Master password (press Enter to use system keyring): ")
    master_password = master_password or None

    # Create new secure config
    new_config_path = os.path.join(
        os.environ.get('XDG_CONFIG_HOME',
                      os.path.join(Path.home(), '.config')),
        'ssh-remote',
        'config.yaml'
    )

    secure_manager = SecureConfigManager(new_config_path, master_password)

    # Migrate old config
    secure_manager.migrate_old_config(old_config_path)

    print()
    print("Migration complete!")
    print(f"New config location: {new_config_path}")
    print(f"Old config backed up to: {old_config_path}.backup")
    print()
    print("Please verify your configuration works and then")
    print("manually delete the backup file.")


if __name__ == '__main__':
    main()
```

---

## 2. Host Key Verification

### Implementation

Create `secure_ssh_manager.py`:

```python
#!/usr/bin/env python3
"""
Secure SSH Manager with proper host key verification
"""

import paramiko
import time
import socket
import warnings
from typing import Optional, Tuple, List
from pathlib import Path


class SecurityWarning(UserWarning):
    """Security-related warning"""
    pass


class SecureSSHManager:
    """Manages SSH connections with security best practices"""

    def __init__(self, host: str, username: str, password: str,
                 port: int = 22, strict_host_key_checking: bool = True):
        self.host = host
        self.username = username
        self.password = password
        self.port = port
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
                warnings.warn(f"Failed to load known_hosts: {e}", SecurityWarning)
        return host_keys

    def _save_host_key(self, key: paramiko.PKey):
        """Save new host key to known_hosts"""
        try:
            host_keys = self._load_known_hosts()
            host_keys.add(self.host, self.port, key)
            host_keys.save(str(self.known_hosts_file))
        except Exception as e:
            warnings.warn(f"Failed to save host key: {e}", SecurityWarning)

    def _get_server_host_key(self) -> paramiko.PKey:
        """Get and verify server host key"""
        # Create a temporary connection to get the host key
        temp_client = paramiko.SSHClient()
        temp_client.set_missing_host_key_policy(paramiko.WarningPolicy())

        try:
            temp_client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                timeout=10,
                look_for_keys=False,
                allow_agent=False
            )
            transport = temp_client.get_transport()
            if transport:
                return transport.get_remote_server_key()
        finally:
            temp_client.close()

        return None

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
                        self.client.set_missing_host_key_policy(paramiko.RejectPolicy())
                    else:
                        # Unknown host - need user confirmation
                        server_key = self._get_server_host_key()
                        if server_key:
                            key_fingerprint = self._get_key_fingerprint(server_key)

                            return False, (
                                f"Host key verification failed for {self.host}:{self.port}\n"
                                f"The authenticity of host '{self.host}' can't be established.\n"
                                f"{server_key.get_name()} key fingerprint is {key_fingerprint}\n"
                                f"Please add the host key to {self.known_hosts_file} first."
                            )
                        else:
                            return False, f"Could not verify host key for {self.host}"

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
                    # Non-strict mode (not recommended)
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

    def _get_key_fingerprint(self, key: paramiko.PKey) -> str:
        """Get SSH key fingerprint"""
        import hashlib
        key_bytes = key.asbytes()
        fingerprint = hashlib.sha256(key_bytes).digest()
        return 'SHA256:' + base64.b64encode(fingerprint).decode('utf-8').rstrip('=')

    def execute_command(self, command: str, timeout: int = 120) -> Tuple[int, str, str]:
        """Execute a single command on remote host"""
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
```

---

## 3. Input Validation

### Implementation

Create `validators.py`:

```python
#!/usr/bin/env python3
"""
Input validation utilities for SSH operations
"""

import re
import shlex
from typing import Optional, Tuple
from pathlib import Path


class ValidationError(Exception):
    """Raised when input validation fails"""
    pass


class InputValidator:
    """Validate and sanitize user inputs"""

    # Dangerous shell characters
    DANGEROUS_CHARS = [';', '&&', '||', '`', '$(', '|', '\n', '\r', '\x00']

    # Maximum lengths
    MAX_PATH_LENGTH = 4096
    MAX_COMMAND_LENGTH = 10000
    MAX_HOSTNAME_LENGTH = 253

    # Blocked path patterns
    BLOCKED_PATH_PATTERNS = [
        r'\.\./.*',  # Path traversal
        r'\.\.\\.*',  # Windows path traversal
    ]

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

        # Check for dangerous characters
        for char in InputValidator.DANGEROUS_CHARS:
            if char in path:
                raise ValidationError(f"Path contains dangerous character: {repr(char)}")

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
        if len(username) > 32:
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


# Global validator instance
validator = InputValidator()
```

---

## 4. Command Validation

### Implementation

Create `command_validator.py`:

```python
#!/usr/bin/env python3
"""
Command validation and dangerous operation detection
"""

from enum import Enum
from typing import Tuple, Set, Optional
import re


class RiskLevel(Enum):
    """Risk level of commands"""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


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
        'systemctl': RiskLevel.HIGH,  # Can stop/start services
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

        # Network tools (can be used for exfiltration)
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
        r'cat\s+/etc/passwd',
        r'cat\s+/etc/shadow',
        r'\.\./.*',  # Path traversal
    ]

    # Commands that are always safe
    SAFE_COMMANDS = {
        'ls', 'pwd', 'cd', 'echo', 'cat', 'head', 'tail', 'less', 'more',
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
        self.approved_commands: Set[str] = set()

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
                    f"Use approve=true parameter."
                ), risk_level

            # Check if explicitly approved
            if command not in self.approved_commands:
                return False, (
                    f"Command '{base_cmd}' requires explicit approval. "
                    f"First call with approve=true to authorize."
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


# Global validator instance
command_validator = CommandValidator(allow_dangerous=False)
```

---

## 5. File Operation Security

### Implementation

Add to `secure_ssh_manager.py`:

```python
class SecureFileOperations:
    """Secure file transfer operations"""

    MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB

    # Safe file extensions
    SAFE_EXTENSIONS = {'.txt', '.log', '.csv', '.json', '.xml', '.yaml', '.yml',
                      '.md', '.py', '.js', '.ts', '.html', '.css', '.sh'}

    # Blocked remote paths
    BLOCKED_REMOTE_PATHS = {
        '/etc/passwd', '/etc/shadow', '/etc/sudoers',
        '/root/.ssh', '/home/*/.ssh/id_rsa', '/home/*/.ssh/id_ed25519',
        '/etc/ssh', '/usr/bin', '/usr/sbin', '/bin', '/sbin'
    }

    def _validate_file_operation(self, local_path: str, remote_path: str,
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
        for blocked in self.BLOCKED_REMOTE_PATHS:
            if blocked.endswith('*'):
                prefix = blocked[:-1]
                if remote_path.startswith(prefix):
                    return False, f"Access denied to sensitive path: {remote_path}"
            elif remote_path == blocked or remote_path.startswith(blocked + '/'):
                return False, f"Access denied to sensitive path: {remote_path}"

        # Prevent path traversal
        if '../' in remote_path or '..\\' in remote_path:
            return False, "Path traversal detected"

        # For uploads, check local file
        if operation == 'upload':
            if not os.path.exists(local_path):
                return False, f"Local file not found: {local_path}"

            file_size = os.path.getsize(local_path)
            if file_size > self.MAX_FILE_SIZE:
                return False, f"File too large: {file_size} bytes"

        # Check file extension
        ext = Path(local_path).suffix.lower()
        if ext and ext not in self.SAFE_EXTENSIONS:
            return False, f"File type not allowed: {ext}"

        return True, "OK"

    def upload_file(self, local_path: str, remote_path: str) -> Tuple[bool, str]:
        """Upload file with validation"""
        # Validate operation
        valid, error = self._validate_file_operation(local_path, remote_path, 'upload')
        if not valid:
            return False, f"Upload blocked: {error}"

        # Only allow uploads to safe locations
        if not (remote_path.startswith('/home/') or
                remote_path.startswith('/tmp/') or
                remote_path.startswith('~/')):
            return False, "Upload denied: can only upload to /home/ or /tmp/"

        try:
            sftp = self.client.open_sftp()
            sftp.put(local_path, remote_path)
            sftp.close()
            return True, f"Uploaded {local_path} to {remote_path}"
        except Exception as e:
            return False, f"Upload failed: {str(e)}"

    def download_file(self, remote_path: str, local_path: str) -> Tuple[bool, str]:
        """Download file with validation"""
        # Validate operation
        valid, error = self._validate_file_operation(local_path, remote_path, 'download')
        if not valid:
            return False, f"Download blocked: {error}"

        try:
            sftp = self.client.open_sftp()

            # Check remote file size
            try:
                attrs = sftp.stat(remote_path)
                if attrs.st_size > self.MAX_FILE_SIZE:
                    sftp.close()
                    return False, f"Remote file too large: {attrs.st_size} bytes"
            except IOError:
                sftp.close()
                return False, f"Remote file not found: {remote_path}"

            sftp.get(remote_path, local_path)
            sftp.close()
            return True, f"Downloaded {remote_path} to {local_path}"
        except Exception as e:
            return False, f"Download failed: {str(e)}"
```

---

## 6. Audit Logging

### Implementation

Create `audit_logger.py`:

```python
#!/usr/bin/env python3
"""
Centralized audit logging for SSH operations
"""

import logging
import json
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
import os


class AuditLogger:
    """Centralized audit logging for SSH operations"""

    def __init__(self, log_file: str = None, console_output: bool = False):
        """
        Initialize audit logger

        Args:
            log_file: Path to log file (default: ~/.ssh-remote/audit.log)
            console_output: Whether to output to console
        """
        self.logger = logging.getLogger('ssh-mcp-audit')
        self.logger.setLevel(logging.INFO)

        # Clear existing handlers
        self.logger.handlers = []

        # Create formatter
        formatter = logging.Formatter(
            '%(asctime)s | %(levelname)s | %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        # File handler
        if log_file is None:
            log_dir = os.path.join(Path.home(), '.ssh-remote')
            os.makedirs(log_dir, exist_ok=True)
            log_file = os.path.join(log_dir, 'audit.log')

        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        self.logger.addHandler(file_handler)

        # Console handler (optional)
        if console_output:
            console_handler = logging.StreamHandler()
            console_handler.setFormatter(formatter)
            self.logger.addHandler(console_handler)

    def _log_event(self, event_type: str, data: Dict[str, Any]):
        """Log an event"""
        log_entry = {
            'event': event_type,
            'timestamp': datetime.utcnow().isoformat() + 'Z',
            **data
        }
        self.logger.info(json.dumps(log_entry))

    def log_authentication(self, username: str, host: str, port: int,
                          success: bool, error: Optional[str] = None):
        """Log authentication attempt"""
        self._log_event('authentication', {
            'username': username,
            'host': host,
            'port': port,
            'success': success,
            'error': error
        })

    def log_command_execution(self, username: str, host: str, command: str,
                            exit_code: int, duration_seconds: float,
                            stdout_length: int, stderr_length: int):
        """Log command execution"""
        self._log_event('command_execution', {
            'username': username,
            'host': host,
            'command': command[:1000],  # Truncate long commands
            'exit_code': exit_code,
            'duration_seconds': round(duration_seconds, 2),
            'stdout_length': stdout_length,
            'stderr_length': stderr_length
        })

    def log_file_transfer(self, username: str, host: str, operation: str,
                        local_path: str, remote_path: str,
                        size_bytes: int, success: bool, error: Optional[str] = None):
        """Log file transfer operation"""
        self._log_event('file_transfer', {
            'username': username,
            'host': host,
            'operation': operation,  # 'upload' or 'download'
            'local_path': local_path,
            'remote_path': remote_path,
            'size_bytes': size_bytes,
            'success': success,
            'error': error
        })

    def log_security_event(self, event_type: str, username: str, host: str,
                          details: str, severity: str = 'INFO'):
        """Log security-related event"""
        self._log_event('security_event', {
            'event_type': event_type,
            'username': username,
            'host': host,
            'details': details,
            'severity': severity
        })

    def log_approval(self, username: str, command: str, approver: Optional[str] = None):
        """Log command approval"""
        self._log_event('command_approval', {
            'username': username,
            'command': command[:1000],
            'approver': approver or 'self'
        })

    def log_rate_limit(self, username: str, host: str):
        """Log rate limit exceeded"""
        self._log_event('rate_limit_exceeded', {
            'username': username,
            'host': host
        })


# Global audit logger instance
audit_logger = AuditLogger()
```

---

## 7. Rate Limiting

### Implementation

Create `rate_limiter.py`:

```python
#!/usr/bin/env python3
"""
Rate limiting for SSH operations
"""

import time
from collections import defaultdict, deque
from typing import Tuple


class RateLimiter:
    """Rate limiting using sliding window algorithm"""

    def __init__(self, max_requests: int = 30, window_seconds: int = 60):
        """
        Initialize rate limiter

        Args:
            max_requests: Maximum number of requests allowed
            window_seconds: Time window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(deque)  # {identifier: deque of timestamps}

    def _cleanup_old_requests(self, identifier: str):
        """Remove requests outside the time window"""
        now = time.time()
        cutoff = now - self.window_seconds

        while self.requests[identifier] and self.requests[identifier][0] < cutoff:
            self.requests[identifier].popleft()

    def is_allowed(self, identifier: str) -> Tuple[bool, int]:
        """
        Check if request is allowed

        Args:
            identifier: Unique identifier (e.g., username@host)

        Returns:
            Tuple of (is_allowed, retry_after_seconds)
        """
        now = time.time()

        # Clean up old requests
        self._cleanup_old_requests(identifier)

        # Check if limit exceeded
        if len(self.requests[identifier]) >= self.max_requests:
            # Calculate retry time
            oldest_request = self.requests[identifier][0]
            retry_after = int(oldest_request + self.window_seconds - now) + 1
            return False, retry_after

        # Add current request
        self.requests[identifier].append(now)
        return True, 0

    def get_remaining_requests(self, identifier: str) -> int:
        """
        Get number of remaining requests

        Args:
            identifier: Unique identifier

        Returns:
            Number of remaining requests
        """
        self._cleanup_old_requests(identifier)
        return self.max_requests - len(self.requests[identifier])

    def reset(self, identifier: str):
        """Reset rate limit for identifier"""
        if identifier in self.requests:
            del self.requests[identifier]


# Global rate limiter instance
rate_limiter = RateLimiter(max_requests=30, window_seconds=60)


def check_rate_limit(identifier: str):
    """
    Decorator to check rate limit

    Args:
        identifier: Unique identifier for rate limiting
    """
    def decorator(func):
        def wrapper(*args, **kwargs):
            allowed, retry_after = rate_limiter.is_allowed(identifier)

            if not allowed:
                raise Exception(
                    f"Rate limit exceeded. Please wait {retry_after} seconds before retrying."
                )

            return func(*args, **kwargs)
        return wrapper
    return decorator
```

---

## 8. Authorization Layer

### Implementation

Create `authorization.py`:

```python
#!/usr/bin/env python3
"""
Authorization and RBAC layer
"""

from enum import Enum
from typing import Set, Dict, Optional
from functools import wraps


class Permission(Enum):
    """User permissions"""
    READ = "read"
    WRITE = "write"
    EXECUTE = "execute"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    DELETE = "delete"
    ADMIN = "admin"


class Role:
    """Define roles with permissions"""

    @staticmethod
    def guest() -> Set[Permission]:
        """Guest role - read-only"""
        return {Permission.READ}

    @staticmethod
    def user() -> Set[Permission]:
        """Standard user role"""
        return {
            Permission.READ,
            Permission.EXECUTE,
            Permission.UPLOAD,
            Permission.DOWNLOAD
        }

    @staticmethod
    def admin() -> Set[Permission]:
        """Admin role - all permissions"""
        return {
            Permission.READ,
            Permission.WRITE,
            Permission.EXECUTE,
            Permission.UPLOAD,
            Permission.DOWNLOAD,
            Permission.DELETE,
            Permission.ADMIN
        }


class AuthorizationManager:
    """Manage user authorization"""

    def __init__(self):
        # Default role for unconfigured users
        self.default_role = Role.user()

        # User-specific roles
        self.user_roles: Dict[str, Set[Permission]] = {}

    def set_user_role(self, username: str, role: Set[Permission]):
        """Set role for specific user"""
        self.user_roles[username] = role

    def get_user_permissions(self, username: str) -> Set[Permission]:
        """Get permissions for user"""
        return self.user_roles.get(username, self.default_role)

    def check_permission(self, username: str, required_permission: Permission) -> bool:
        """Check if user has required permission"""
        user_permissions = self.get_user_permissions(username)
        return required_permission in user_permissions

    def require_permission(self, permission: Permission):
        """
        Decorator to require permission

        Args:
            permission: Required permission
        """
        def decorator(func):
            @wraps(func)
            def wrapper(*args, **kwargs):
                # Extract username from kwargs or first arg
                username = kwargs.get('username')
                if not username and args:
                    username = args[0]

                if not username:
                    raise PermissionError("Username not provided")

                if not auth_manager.check_permission(username, permission):
                    raise PermissionError(
                        f"Permission denied: {permission.value} required for {username}"
                    )

                return func(*args, **kwargs)
            return wrapper
        return decorator


# Global authorization manager
auth_manager = AuthorizationManager()
```

---

## 9. Session Management

### Implementation

Create `session_manager.py`:

```python
#!/usr/bin/env python3
"""
SSH session lifecycle management
"""

import time
import threading
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class Session:
    """SSH session information"""
    session_id: str
    username: str
    host: str
    ssh_client: any  # paramiko.SSHClient
    created_at: float
    last_activity: float


class SessionManager:
    """Manage SSH session lifecycle"""

    DEFAULT_TIMEOUT = 300  # 5 minutes
    MAX_SESSION_DURATION = 3600  # 1 hour
    MAX_CONCURRENT_SESSIONS = 5

    def __init__(self):
        self.sessions: Dict[str, Session] = {}
        self.lock = threading.Lock()
        self._cleanup_thread_running = False

    def create_session(self, session_id: str, username: str, host: str,
                      ssh_client) -> Session:
        """Create a new session"""
        with self.lock:
            # Check concurrent limit
            if len(self.sessions) >= self.MAX_CONCURRENT_SESSIONS:
                raise Exception("Maximum concurrent sessions reached")

            now = time.time()
            session = Session(
                session_id=session_id,
                username=username,
                host=host,
                ssh_client=ssh_client,
                created_at=now,
                last_activity=now
            )

            self.sessions[session_id] = session
            return session

    def get_session(self, session_id: str) -> Optional[Session]:
        """Get session by ID"""
        with self.lock:
            session = self.sessions.get(session_id)

            if session:
                # Update activity
                session.last_activity = time.time()

            return session

    def close_session(self, session_id: str):
        """Close a specific session"""
        with self.lock:
            if session_id in self.sessions:
                session = self.sessions[session_id]
                session.ssh_client.close()
                del self.sessions[session_id]

    def cleanup_expired_sessions(self):
        """Close expired sessions"""
        with self.lock:
            now = time.time()

            expired_sessions = []

            for session_id, session in self.sessions.items():
                # Check for session timeout
                if now - session.last_activity > self.DEFAULT_TIMEOUT:
                    expired_sessions.append(session_id)
                # Check for max duration
                elif now - session.created_at > self.MAX_SESSION_DURATION:
                    expired_sessions.append(session_id)

            for session_id in expired_sessions:
                self.close_session(session_id)

            return len(expired_sessions)

    def get_session_info(self, session_id: str) -> Optional[dict]:
        """Get session information"""
        session = self.get_session(session_id)

        if session:
            return {
                'session_id': session.session_id,
                'username': session.username,
                'host': session.host,
                'created_at': session.created_at,
                'last_activity': session.last_activity,
                'age_seconds': time.time() - session.created_at,
                'idle_seconds': time.time() - session.last_activity
            }

        return None

    def list_sessions(self) -> list:
        """List all active sessions"""
        with self.lock:
            return [
                {
                    'session_id': s.session_id,
                    'username': s.username,
                    'host': s.host,
                    'age_seconds': time.time() - s.created_at,
                    'idle_seconds': time.time() - s.last_activity
                }
                for s in self.sessions.values()
            ]


# Global session manager
session_manager = SessionManager()
```

---

## 10. Testing Security Fixes

### Test Suite

Create `tests/test_security.py`:

```python
#!/usr/bin/env python3
"""
Security tests for SSH MCP Server
"""

import pytest
import tempfile
import os
from pathlib import Path

# Add parent directory to path
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from validators import InputValidator, ValidationError
from command_validator import CommandValidator, RiskLevel
from secure_config import SecureConfigManager
from secure_ssh_manager import SecureSSHManager


class TestInputValidation:
    """Test input validation security"""

    def test_path_validation_blocks_command_injection(self):
        """Test that command injection attempts are blocked"""
        validator = InputValidator()

        malicious_paths = [
            "/tmp; rm -rf /",
            "/tmp && cat /etc/passwd",
            "/tmp`whoami`",
            "/tmp$(whoami)",
            "/tmp\nrm -rf /",
            "/tmp\x00malicious",
        ]

        for path in malicious_paths:
            with pytest.raises(ValidationError):
                validator.validate_path(path)

    def test_path_traversal_blocked(self):
        """Test that path traversal is blocked"""
        validator = InputValidator()

        with pytest.raises(ValidationError):
            validator.validate_path("../../../../etc/passwd")

        with pytest.raises(ValidationError):
            validator.validate_path("..\\..\\..\\..\\windows\\system32")

    def test_hostname_validation(self):
        """Test hostname validation"""
        validator = InputValidator()

        # Valid hostnames
        assert validator.validate_hostname("example.com") == "example.com"
        assert validator.validate_hostname("192.168.1.1") == "192.168.1.1"
        assert validator.validate_hostname("localhost") == "localhost"

        # Invalid hostnames
        with pytest.raises(ValidationError):
            validator.validate_hostname("")

        with pytest.raises(ValidationError):
            validator.validate_hostname("host" * 100)  # Too long

        with pytest.raises(ValidationError):
            validator.validate_hostname("999.999.999.999")  # Invalid IP

    def test_command_validation_blocks_dangerous_commands(self):
        """Test that dangerous commands are blocked"""
        validator = CommandValidator(allow_dangerous=False)

        # Test dangerous commands
        allowed, reason, risk = validator.analyze_command("rm -rf /tmp/test")
        assert not allowed
        assert risk == RiskLevel.HIGH

        allowed, reason, risk = validator.analyze_command("shutdown now")
        assert not allowed
        assert risk == RiskLevel.CRITICAL

    def test_command_validation_blocks_dangerous_patterns(self):
        """Test that dangerous patterns are blocked"""
        validator = CommandValidator(allow_dangerous=False)

        # Test dangerous patterns
        allowed, reason, risk = validator.analyze_command("rm -rf /")
        assert not allowed
        assert "blocked" in reason.lower()

        allowed, reason, risk = validator.analyze_command("cat /etc/passwd")
        assert not allowed

    def test_safe_commands_allowed(self):
        """Test that safe commands are allowed"""
        validator = CommandValidator(allow_dangerous=False)

        # Test safe commands
        allowed, reason, risk = validator.analyze_command("ls -la")
        assert allowed
        assert risk == RiskLevel.SAFE

        allowed, reason, risk = validator.analyze_command("whoami")
        assert allowed
        assert risk == RiskLevel.SAFE


class TestCredentialEncryption:
    """Test credential encryption"""

    def test_password_encryption(self):
        """Test that passwords are encrypted"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.yaml")
            manager = SecureConfigManager(config_path, master_password="test123")

            # Add host with password
            manager.add_host("test", "example.com", "user", "password123")

            # Load and check that password is encrypted in file
            with open(config_path, 'r') as f:
                content = f.read()
                assert "password123" not in content

    def test_password_decryption(self):
        """Test that passwords can be decrypted"""
        with tempfile.TemporaryDirectory() as tmpdir:
            config_path = os.path.join(tmpdir, "config.yaml")
            manager = SecureConfigManager(config_path, master_password="test123")

            # Add host with password
            manager.add_host("test", "example.com", "user", "password123")

            # Get host and verify password is decrypted
            host = manager.get_host("test")
            assert host['password'] == "password123"


class TestRateLimiting:
    """Test rate limiting"""

    def test_rate_limit_enforced(self):
        """Test that rate limit is enforced"""
        from rate_limiter import RateLimiter

        limiter = RateLimiter(max_requests=3, window_seconds=60)
        identifier = "test@example.com"

        # First 3 requests should succeed
        for i in range(3):
            allowed, _ = limiter.is_allowed(identifier)
            assert allowed

        # 4th request should be blocked
        allowed, retry_after = limiter.is_allowed(identifier)
        assert not allowed
        assert retry_after > 0


class TestAuthorization:
    """Test authorization layer"""

    def test_permission_check(self):
        """Test permission checking"""
        from authorization import AuthorizationManager, Permission

        auth = AuthorizationManager()

        # Default user should have execute permission
        assert auth.check_permission("testuser", Permission.EXECUTE)

        # Default user should not have delete permission
        assert not auth.check_permission("testuser", Permission.DELETE)

    def test_admin_permissions(self):
        """Test admin role has all permissions"""
        from authorization import AuthorizationManager, Permission, Role

        auth = AuthorizationManager()
        auth.set_user_role("admin", Role.admin())

        # Admin should have all permissions
        for permission in Permission:
            assert auth.check_permission("admin", permission)


class TestAuditLogging:
    """Test audit logging"""

    def test_authentication_logging(self):
        """Test that authentication is logged"""
        from audit_logger import AuditLogger
        import tempfile

        with tempfile.NamedTemporaryFile(mode='w+', delete=False, suffix='.log') as f:
            log_file = f.name

        try:
            logger = AuditLogger(log_file=log_file)
            logger.log_authentication("testuser", "example.com", 22, success=True)

            # Read log file
            with open(log_file, 'r') as f:
                content = f.read()

            assert "authentication" in content
            assert "testuser" in content
            assert "example.com" in content
            assert '"success": true' in content

        finally:
            os.unlink(log_file)


def run_all_tests():
    """Run all security tests"""
    pytest.main([__file__, "-v"])


if __name__ == '__main__':
    run_all_tests()
```

---

## Integration Checklist

Use this checklist to integrate all security components:

- [ ] Replace `ConfigManager` with `SecureConfigManager`
- [ ] Replace `SSHManager` with `SecureSSHManager`
- [ ] Add `InputValidator` to all user inputs
- [ ] Add `CommandValidator` to command execution
- [ ] Add file operation validation
- [ ] Enable `AuditLogger`
- [ ] Enable `RateLimiter`
- [ ] Enable `AuthorizationManager`
- [ ] Enable `SessionManager`
- [ ] Run security test suite
- [ ] Update documentation
- [ ] Train users on new security features

---

## Migration Path

### Phase 1: Critical Fixes (Week 1)
```bash
# Install dependencies
pip install keyring cryptography

# Run migration script
python scripts/migrate_to_encrypted.py

# Test new config manager
python -c "from secure_config import SecureConfigManager; print('OK')"

# Test secure SSH manager
python -c "from secure_ssh_manager import SecureSSHManager; print('OK')"
```

### Phase 2: Validation & Logging (Week 2)
```bash
# Install validators
# Add to ssh_mcp_server.py:
# from validators import validator
# from command_validator import command_validator
# from audit_logger import audit_logger

# Run tests
python tests/test_security.py
```

### Phase 3: Authorization & Rate Limiting (Week 3)
```bash
# Add authorization
# from authorization import auth_manager

# Add rate limiting
# from rate_limiter import rate_limiter

# Run tests
python tests/test_security.py
```

---

## Troubleshooting

### Issue: Keyring not accessible
**Solution**: The system will fall back to master password encryption.

### Issue: Migration script fails
**Solution**: Check file permissions and manually backup config before running.

### Issue: Tests fail
**Solution**: Ensure all dependencies are installed: `pip install -r requirements.txt`

---

This guide provides all the code needed to implement comprehensive security hardening for the SSH MCP Server. Follow the phases systematically and test each component before moving to the next.
