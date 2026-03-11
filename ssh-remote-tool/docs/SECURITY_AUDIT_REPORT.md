# SSH MCP Server - Security Audit Report

**Audit Date:** 2025-03-10
**Auditor:** Security Specialist
**Project:** SSH Remote Tool - MCP Server
**Version:** 1.0.0

---

## Executive Summary

This security audit identified **CRITICAL vulnerabilities** in the SSH MCP Server implementation that require immediate attention. The most severe issues involve plaintext credential storage, missing host key verification, and lack of input validation that could lead to command injection attacks.

### Risk Summary

| Severity | Count | Status |
|----------|-------|--------|
| Critical | 4 | Requires Immediate Fix |
| High | 5 | Should Fix Soon |
| Medium | 3 | Plan to Fix |
| Low | 2 | Consider Fixing |

---

## 1. CRITICAL VULNERABILITIES

### 1.1 Plaintext Password Storage 🚨
**Severity:** CRITICAL
**CVE Score:** 9.8 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H)

**Location:** `config.py:37-50`, `config.py:49-50`

**Issue:**
```python
def save(self):
    """Save configuration to file"""
    with open(self.config_path, 'w') as f:
        yaml.dump(self.config, f, default_flow_style=False)

def add_host(self, name: str, host: str, username: str, password: str = None, port: int = 22):
    """Add or update a host configuration"""
    self.config['hosts'][name] = {
        'host': host,
        'username': username,
        'port': port
    }
    if password:
        self.config['hosts'][name]['password'] = password  # ← PLAINTEXT!
    self.save()
```

**Impact:**
- Passwords stored in `~/.ssh-remote/config.yaml` in plaintext
- Any user/process with read access can steal credentials
- Credentials persist in filesystem indefinitely
- Backup/software includes credentials
- No rotation mechanism

**Affected Files:**
- `~/.ssh-remote/config.yaml` (world-readable by default on some systems)

**Recommendation:**
```python
# Implement encrypted credential storage
import keyring
from cryptography.fernet import Fernet
import base64

class SecureConfigManager(ConfigManager):
    def __init__(self, config_path: str = None):
        super().__init__(config_path)
        self._setup_encryption()

    def _setup_encryption(self):
        """Setup encryption key from system keyring or generate new"""
        self.encryption_key = keyring.get_password("ssh-remote", "master-key")
        if not self.encryption_key:
            self.encryption_key = base64.urlsafe_b64encode(Fernet.generate_key()).decode()
            keyring.set_password("ssh-remote", "master-key", self.encryption_key)
        self.cipher = Fernet(self.encryption_key.encode())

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
        decoded = base64.urlsafe_b64decode(encrypted.encode())
        return self.cipher.decrypt(decoded).decode()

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
        """Get host configuration with decrypted password"""
        host_info = super().get_host(name)
        if host_info and 'password' in host_info:
            host_info['password'] = self._decrypt_password(host_info['password'])
        return host_info
```

**Alternative Recommendations:**
1. **SSH Keys Only** - Remove password support entirely
2. **System Keyring** - Use platform keyring (keyring library)
3. **Environment Variables** - Load from secure env vars
4. **External Secret Store** - HashiCorp Vault, AWS Secrets Manager

---

### 1.2 Missing Host Key Verification 🚨
**Severity:** CRITICAL
**CVE Score:** 8.6 (CVSS:3.1/AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H)

**Location:** `ssh_manager.py:35`

**Issue:**
```python
def connect(self, timeout: int = 30) -> Tuple[bool, str]:
    try:
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())  # ← DANGEROUS!
```

**Impact:**
- **Man-in-the-Middle (MITM) Attacks** - No verification of remote host identity
- Accepts ANY host key automatically
- Stores unknown host keys without user confirmation
- No validation against known_hosts file
- Enables credential interception and session hijacking

**Attack Scenario:**
1. Attacker positions themselves between client and server
2. Attacker presents own SSH host key
3. Client accepts attacker's key (AutoAddPolicy)
4. Attacker intercepts all communications
5. Attacker captures credentials and session data

**Recommendation:**
```python
import paramiko
from pathlib import Path

class SecureSSHManager(SSHManager):
    def __init__(self, host: str, username: str, password: str, port: int = 22,
                 strict_host_key_checking: bool = True):
        super().__init__(host, username, password, port)
        self.strict_host_key_checking = strict_host_key_checking
        self.known_hosts_file = Path.home() / '.ssh' / 'known_hosts'

    def connect(self, timeout: int = 30) -> Tuple[bool, str]:
        """Connect with proper host key verification"""
        try:
            self.client = paramiko.SSHClient()

            if self.strict_host_key_checking:
                # Load known_hosts file
                try:
                    self.client.load_host_keys(str(self.known_hosts_file))
                except FileNotFoundError:
                    pass  # First time connecting

                # Use RejectPolicy for security
                self.client.set_missing_host_key_policy(paramiko.RejectPolicy())

                # Try to connect with verification
                try:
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
                except paramiko.SSHException as e:
                    if "unknown server" in str(e).lower():
                        # Host key not found - require explicit confirmation
                        return False, f"Host key verification failed for {self.host}. " \
                                     f"Add host key to {self.known_hosts_file} first."
                    raise
            else:
                # Fallback to AutoAddPolicy only if explicitly disabled
                import warnings
                warnings.warn(
                    f"Host key checking disabled for {self.host} - INSECURE!",
                    SecurityWarning
                )
                self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
                return super().connect(timeout)

        except Exception as e:
            return False, f"Connection error: {str(e)}"
```

**Additional Hardening:**
1. Implement host key fingerprint confirmation for first-time connections
2. Log all new host key acceptances
3. Support for SSH certificate authorities
4. Periodic host key rotation

---

### 1.3 Command Injection Vulnerability 🚨
**Severity:** CRITICAL
**CVE Score:** 9.1 (CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:N)

**Location:** `ssh_manager.py:121-122`, `ssh_manager.py:126`

**Issue:**
```python
def mkdir(self, path: str, parents: bool = True, mode: str = '755') -> Tuple[int, str, str]:
    cmd = f"mkdir -{'p' if parents else ''} -m {mode} {path}"  # ← UNSAFE!
    return self.execute_command(cmd)

def file_exists(self, path: str) -> bool:
    exit_code, _, _ = self.execute_command(f"test -e {path}")  # ← UNSAFE!
```

**Impact:**
- No input sanitization on user-provided paths
- Shell metacharacters allow command injection
- Can execute arbitrary commands on remote server

**Attack Examples:**
```bash
# Path traversal
path = "/tmp/test; rm -rf /"  # Executes: mkdir -p -m 755 /tmp/test; rm -rf /

# Command chaining
path = "/tmp/test && cat /etc/passwd"

# Backtick execution
path = "/tmp/test`whoami`"

# Variable substitution
path = "${HOME}/.ssh/id_rsa"
```

**Recommendation:**
```python
import shlex
import re

class SecureSSHManager(SSHManager):
    def _validate_path(self, path: str) -> str:
        """Validate and sanitize file path"""
        # Remove any null bytes
        path = path.replace('\x00', '')

        # Check for dangerous patterns
        dangerous_patterns = [';', '&&', '||', '`', '$(', '|', '\n', '\r']
        for pattern in dangerous_patterns:
            if pattern in path:
                raise ValueError(f"Invalid path: contains dangerous character '{pattern}'")

        # Prevent absolute path attacks
        if path.startswith('/') and '../' in path:
            raise ValueError("Invalid path: path traversal detected")

        # Validate path length
        if len(path) > 4096:
            raise ValueError("Path too long")

        return path

    def mkdir(self, path: str, parents: bool = True, mode: str = '755') -> Tuple[int, str, str]:
        """Create directory with proper input validation"""
        # Validate path
        path = self._validate_path(path)

        # Validate mode
        if not re.match(r'^[0-7]{3,4}$', mode):
            raise ValueError(f"Invalid mode: {mode}")

        # Use argument array instead of string concatenation
        cmd_parts = ['mkdir']
        if parents:
            cmd_parts.append('-p')
        cmd_parts.extend(['-m', mode, shlex.quote(path)])

        cmd = ' '.join(cmd_parts)
        return self.execute_command(cmd)

    def file_exists(self, path: str) -> bool:
        """Check file existence with proper validation"""
        path = self._validate_path(path)
        exit_code, _, _ = self.execute_command(f"test -e {shlex.quote(path)}")
        return exit_code == 0
```

**Best Practices:**
1. Always use parameterized commands when possible
2. Whitelist allowed characters
3. Use shlex.quote() for shell escaping
4. Implement path validation layer
5. Log all command execution attempts

---

### 1.4 Unsafe File Operations 🚨
**Severity:** CRITICAL
**CVE Score:** 8.8 (CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H)

**Location:** `ssh_manager.py:129-153`, `ssh_manager.py:155-179`, `ssh_mcp_server.py:306-342`

**Issue:**
```python
def upload_file(self, local_path: str, remote_path: str) -> Tuple[bool, str]:
    # No validation of local or remote paths
    sftp.put(local_path, remote_path)  # ← Can overwrite ANY file!

def download_file(self, remote_path: str, local_path: str) -> Tuple[bool, str]:
    # No validation of local or remote paths
    sftp.get(remote_path, local_path)  # ← Can download sensitive files!
```

**Impact:**
- No path validation allows overwriting system files
- Can download sensitive files (SSH keys, credentials)
- No file type/size restrictions
- No virus scanning
- No quarantine for downloaded files

**Attack Scenarios:**
```bash
# Upload malicious script to system location
local_path = "malicious.sh"
remote_path = "/etc/profile.d/malicious.sh"  # Executes on next login

# Download SSH keys
remote_path = "/root/.ssh/id_rsa"
local_path = "stolen_key"

# Download configuration files with secrets
remote_path = "/etc/shadow"
local_path = "shadow_file"

# Path traversal
remote_path = "../../../../etc/passwd"
```

**Recommendation:**
```python
import os
import magic  # python-magic library

class SecureSSHManager(SSHManager):
    # Allowlist of safe file extensions
    SAFE_EXTENSIONS = {'.txt', '.log', '.csv', '.json', '.xml', '.yaml', '.yml'}

    # Maximum file size (100 MB)
    MAX_FILE_SIZE = 100 * 1024 * 1024

    # Blocked paths (system-critical)
    BLOCKED_REMOTE_PATHS = {
        '/etc/passwd', '/etc/shadow', '/etc/sudoers',
        '/root/.ssh', '/home/*/.ssh/id_*',
        '/etc/ssh', '/usr/bin', '/usr/sbin', '/bin', '/sbin'
    }

    def _validate_file_operation(self, local_path: str, remote_path: str, operation: str):
        """Validate file transfer operations"""
        # Check local file size
        if operation == 'upload':
            if not os.path.exists(local_path):
                raise FileNotFoundError(f"Local file not found: {local_path}")

            file_size = os.path.getsize(local_path)
            if file_size > self.MAX_FILE_SIZE:
                raise ValueError(f"File too large: {file_size} bytes (max: {self.MAX_FILE_SIZE})")

            # Check file type (basic)
            import magic
            mime = magic.from_file(local_path, mime=True)
            if mime in {'application/x-dosexec', 'application/x-executable'}:
                raise ValueError(f"Executable files not allowed: {mime}")

        # Validate remote path against blocked patterns
        for blocked in self.BLOCKED_REMOTE_PATHS:
            if blocked.endswith('*'):
                prefix = blocked[:-1]
                if remote_path.startswith(prefix):
                    raise ValueError(f"Access denied to sensitive path: {remote_path}")
            elif remote_path == blocked or remote_path.startswith(blocked + '/'):
                raise ValueError(f"Access denied to sensitive path: {remote_path}")

        # Prevent absolute path attacks
        if '../' in remote_path or '..\\' in remote_path:
            raise ValueError("Path traversal detected")

    def upload_file(self, local_path: str, remote_path: str) -> Tuple[bool, str]:
        """Upload file with validation"""
        try:
            self._validate_file_operation(local_path, remote_path, 'upload')

            # Additional validation: only allow uploading to user's home or tmp
            if not (remote_path.startswith('/home/') or remote_path.startswith('/tmp/') or
                   remote_path.startswith('~/')):
                return False, f"Upload denied: can only upload to /home/ or /tmp/"

            sftp = self.client.open_sftp()
            sftp.put(local_path, remote_path)
            sftp.close()
            return True, f"Uploaded {local_path} to {remote_path}"
        except ValueError as e:
            return False, f"Upload blocked: {str(e)}"
        except Exception as e:
            return False, f"Upload failed: {str(e)}"

    def download_file(self, remote_path: str, local_path: str) -> Tuple[bool, str]:
        """Download file with validation"""
        try:
            self._validate_file_operation(local_path, remote_path, 'download')

            # Check remote file size
            sftp = self.client.open_sftp()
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
        except ValueError as e:
            return False, f"Download blocked: {str(e)}"
        except Exception as e:
            return False, f"Download failed: {str(e)}"
```

**Additional Protections:**
1. Implement file quarantine for downloads
2. Add virus scanning integration
3. File type whitelist enforcement
4. Audit logging for all transfers
5. Rate limiting on file operations

---

## 2. HIGH SEVERITY VULNERABILITIES

### 2.1 No Audit Logging
**Severity:** HIGH
**CWE:** CWE-532: Insertion of Sensitive Information into Log File

**Issue:**
- No logging of authentication attempts
- No logging of command execution
- No logging of file transfers
- Cannot detect malicious activity
- No compliance support (SOC2, HIPAA, PCI-DSS)

**Recommendation:**
```python
import logging
from datetime import datetime
import json

class AuditLogger:
    """Centralized audit logging for SSH operations"""

    def __init__(self, log_file: str = None):
        self.logger = logging.getLogger('ssh-mcp-audit')
        self.logger.setLevel(logging.INFO)

        if log_file:
            handler = logging.FileHandler(log_file)
            handler.setFormatter(logging.Formatter(
                '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            ))
            self.logger.addHandler(handler)

    def log_authentication(self, username: str, host: str, success: bool, error: str = None):
        """Log authentication attempts"""
        self.logger.info(json.dumps({
            'event': 'authentication',
            'timestamp': datetime.utcnow().isoformat(),
            'username': username,
            'host': host,
            'success': success,
            'error': error
        }))

    def log_command_execution(self, username: str, host: str, command: str,
                            exit_code: int, duration: float):
        """Log command execution"""
        self.logger.info(json.dumps({
            'event': 'command_execution',
            'timestamp': datetime.utcnow().isoformat(),
            'username': username,
            'host': host,
            'command': command,
            'exit_code': exit_code,
            'duration_seconds': duration
        }))

    def log_file_transfer(self, username: str, host: str, operation: str,
                        local_path: str, remote_path: str, size: int):
        """Log file transfer operations"""
        self.logger.info(json.dumps({
            'event': 'file_transfer',
            'timestamp': datetime.utcnow().isoformat(),
            'username': username,
            'host': host,
            'operation': operation,  # 'upload' or 'download'
            'local_path': local_path,
            'remote_path': remote_path,
            'size_bytes': size
        }))
```

---

### 2.2 No Rate Limiting
**Severity:** HIGH
**CWE:** CWE-770: Allocation of Resources Without Limits

**Issue:**
- Unlimited command execution
- No throttling on file transfers
- Can exhaust server resources
- Vulnerable to DoS attacks

**Recommendation:**
```python
from functools import wraps
import time
from collections import defaultdict

class RateLimiter:
    """Rate limiting for SSH operations"""

    def __init__(self, max_requests: int = 10, window: int = 60):
        self.max_requests = max_requests
        self.window = window
        self.requests = defaultdict(list)

    def is_allowed(self, identifier: str) -> bool:
        """Check if request is allowed"""
        now = time.time()
        # Remove old requests
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if now - req_time < self.window
        ]

        if len(self.requests[identifier]) >= self.max_requests:
            return False

        self.requests[identifier].append(now)
        return True

    def check_rate_limit(self, func):
        """Decorator for rate limiting"""
        @wraps(func)
        def wrapper(self, *args, **kwargs):
            identifier = f"{self.username}@{self.host}"
            if not rate_limiter.is_allowed(identifier):
                raise Exception("Rate limit exceeded. Please wait.")
            return func(self, *args, **kwargs)
        return wrapper

rate_limiter = RateLimiter(max_requests=30, window=60)  # 30 requests per minute
```

---

### 2.3 No Input Validation on Commands
**Severity:** HIGH
**CWE:** CWE-20: Improper Input Validation

**Location:** `ssh_mcp_server.py:85-120` (ssh_execute function)

**Issue:**
```python
@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None, password: str = None):
    # No validation of 'command' parameter
    ssh = get_ssh_connection(username, host, password)
    exit_code, stdout, stderr = ssh.execute_command(command)  # Executes ANY command!
```

**Impact:**
- Can execute destructive commands (rm -rf /)
- Can modify system configuration
- Can install malware
- Can exfiltrate data

**Recommendation:**
```python
class CommandValidator:
    """Validate and restrict command execution"""

    # Dangerous commands that require explicit approval
    DANGEROUS_COMMANDS = {
        'rm', 'dd', 'mkfs', 'fdisk', 'format',
        'shutdown', 'reboot', 'poweroff', 'halt',
        'passwd', 'usermod', 'userdel',
        'chmod', 'chown', 'chgrp',
        'iptables', 'ufw', 'firewall-cmd',
        'crontab', 'at', 'batch',
        'wget', 'curl', 'nc', 'netcat', 'telnet',
        'sudo', 'su', 'doas',
    }

    # Blocked command patterns
    BLOCKED_PATTERNS = [
        'rm -rf /',
        'rm -rf /*',
        'dd if=/dev/zero',
        'mkfs',
        ':(){ :|:& };:',  # Fork bomb
        '>/dev/sd',  # Overwriting disks
        'chmod 000',  # Removing all permissions
    ]

    def __init__(self, allow_dangerous: bool = False):
        self.allow_dangerous = allow_dangerous
        self.approved_commands = set()

    def validate(self, command: str) -> tuple[bool, str]:
        """Validate command for execution"""
        # Check command length
        if len(command) > 10000:
            return False, "Command too long"

        # Check for blocked patterns
        for pattern in self.BLOCKED_PATTERNS:
            if pattern in command:
                return False, f"Blocked command pattern: {pattern}"

        # Extract base command
        base_cmd = command.split()[0] if command.split() else ''

        # Check if dangerous
        if base_cmd in self.DANGEROUS_COMMANDS:
            if not self.allow_dangerous:
                return False, f"Dangerous command '{base_cmd}' requires approval"
            if command not in self.approved_commands:
                return False, f"Command '{base_cmd}' requires explicit approval"

        return True, "OK"

    def approve_command(self, command: str):
        """Approve a dangerous command for execution"""
        self.approved_commands.add(command)

# Global validator
command_validator = CommandValidator(allow_dangerous=False)

@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None,
               password: str = None, approve: bool = False) -> CommandResult:
    """Execute command with validation"""

    if approve:
        command_validator.approve_command(command)

    # Validate command
    allowed, message = command_validator.validate(command)
    if not allowed:
        return CommandResult(
            success=False,
            exit_code=-1,
            stdout="",
            stderr=f"Command validation failed: {message}"
        )

    ssh = get_ssh_connection(username, host, password)
    # ... rest of execution
```

---

### 2.4 Weak Connection Timeout Handling
**Severity:** HIGH
**CWE:** CWE-400: Uncontrolled Resource Consumption

**Location:** `ssh_manager.py:23-55`

**Issue:**
```python
def connect(self, timeout: int = 30) -> Tuple[bool, str]:
    # Fixed timeout, no retry logic
    self.client.connect(..., timeout=timeout)
```

**Impact:**
- Can hang indefinitely on slow networks
- No retry logic for transient failures
- No exponential backoff
- Can consume connections

**Recommendation:**
```python
import time

class SecureSSHManager(SSHManager):
    def connect(self, timeout: int = 30, max_retries: int = 3,
               backoff_factor: float = 2.0) -> Tuple[bool, str]:
        """Connect with retry logic and exponential backoff"""

        for attempt in range(max_retries):
            try:
                return super().connect(timeout=timeout)
            except socket.timeout:
                if attempt == max_retries - 1:
                    return False, f"Connection timeout after {max_retries} attempts"

                # Exponential backoff
                wait_time = backoff_factor ** attempt
                time.sleep(wait_time)
            except Exception as e:
                return False, f"Connection error: {str(e)}"

        return False, "Max retries exceeded"
```

---

### 2.5 No Authorization Layer
**Severity:** HIGH
**CWE:** CWE-285: Improper Authorization

**Issue:**
- No RBAC (Role-Based Access Control)
- No permission checks on operations
- Any user can execute any command
- No resource quotas

**Recommendation:**
```python
from enum import Enum
from typing import Set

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
    """User roles with permissions"""

    @staticmethod
    def guest() -> Set[Permission]:
        return {Permission.READ}

    @staticmethod
    def user() -> Set[Permission]:
        return {Permission.READ, Permission.EXECUTE, Permission.UPLOAD, Permission.DOWNLOAD}

    @staticmethod
    def admin() -> Set[Permission]:
        return {Permission.READ, Permission.WRITE, Permission.EXECUTE,
                Permission.UPLOAD, Permission.DOWNLOAD, Permission.DELETE, Permission.ADMIN}

class AuthorizationManager:
    """Manage user authorization"""

    def __init__(self):
        self.user_roles = {
            'default': Role.user(),
        }

    def check_permission(self, username: str, required_permission: Permission) -> bool:
        """Check if user has required permission"""
        user_permissions = self.user_roles.get(username, Role.user())
        return required_permission in user_permissions

    def require_permission(self, permission: Permission):
        """Decorator to require permission"""
        def decorator(func):
            @wraps(func)
            def wrapper(username: str, *args, **kwargs):
                if not auth_manager.check_permission(username, permission):
                    raise PermissionError(f"Permission denied: {permission.value} required")
                return func(username=username, *args, **kwargs)
            return wrapper
        return decorator

auth_manager = AuthorizationManager()

@mcp.tool()
@auth_manager.require_permission(Permission.EXECUTE)
def ssh_execute(username: str, command: str, host: str = None,
               password: str = None) -> CommandResult:
    # ... implementation
```

---

## 3. MEDIUM SEVERITY VULNERABILITIES

### 3.1 Insufficient Error Messages
**Severity:** MEDIUM
**CWE:** CWE-209: Information Exposure Through Error Messages

**Issue:**
Error messages may leak sensitive information about system structure.

**Current:**
```python
except Exception as e:
    return False, f"Connection error: {str(e)}"  # May leak system info
```

**Recommendation:**
```python
except Exception as e:
    # Log detailed error locally
    logger.error(f"Connection error for {username}@{host}: {str(e)}")
    # Return generic error to user
    return False, "Connection failed. Please check your credentials and network."
```

---

### 3.2 No Session Management
**Severity:** MEDIUM
**CWE:** CWE-613: Insufficient Session Expiration

**Issue:**
- No session timeout
- Connections can remain open indefinitely
- No session cleanup on errors

**Recommendation:**
```python
import time
from contextlib import contextmanager

class SessionManager:
    """Manage SSH session lifecycle"""

    DEFAULT_TIMEOUT = 300  # 5 minutes
    MAX_SESSION_DURATION = 3600  # 1 hour

    def __init__(self):
        self.sessions = {}
        self.last_activity = {}

    def register_session(self, session_id: str, ssh_client):
        """Register a new session"""
        self.sessions[session_id] = ssh_client
        self.last_activity[session_id] = time.time()

    def update_activity(self, session_id: str):
        """Update last activity time"""
        if session_id in self.last_activity:
            self.last_activity[session_id] = time.time()

    def cleanup_expired_sessions(self):
        """Close expired sessions"""
        now = time.time()
        for session_id, last_activity in list(self.last_activity.items()):
            if now - last_activity > self.DEFAULT_TIMEOUT:
                self.close_session(session_id)

    def close_session(self, session_id: str):
        """Close a specific session"""
        if session_id in self.sessions:
            self.sessions[session_id].close()
            del self.sessions[session_id]
            del self.last_activity[session_id]
```

---

### 3.3 Hardcoded Configuration Paths
**Severity:** MEDIUM
**CWE:** CWE-15: External Control of System or Configuration Setting

**Location:** `config.py:16-17`

**Issue:**
```python
if config_path is None:
    config_path = os.path.join(Path.home(), '.ssh-remote', 'config.yaml')
```

**Impact:**
- Predictable config file location
- Can be targeted by malware
- No option for secure storage location

**Recommendation:**
```python
class ConfigManager:
    def __init__(self, config_path: str = None):
        if config_path is None:
            # Check environment variable first
            config_path = os.environ.get('SSH_REMOTE_CONFIG')

            # Fall back to XDG config directory
            if not config_path:
                xdg_config = os.environ.get('XDG_CONFIG_HOME',
                                          os.path.join(Path.home(), '.config'))
                config_path = os.path.join(xdg_config, 'ssh-remote', 'config.yaml')

        self.config_path = config_path
        # ... rest of initialization
```

---

## 4. LOW SEVERITY VULNERABILITIES

### 4.1 No Version Information
**Severity:** LOW
**CWE:** CWE-494: Download of Code Without Integrity Check

**Issue:**
- No version pinning in requirements
- No integrity checks for dependencies

**Recommendation:**
Use `requirements.txt` with pinned versions:
```txt
paramiko==3.4.0
pyyaml==6.0.1
pydantic==2.6.0
mcp==0.1.0
```

And use pip with hash checking:
```bash
pip install -r requirements.txt --require-hashes
```

---

### 4.2 No Unit Tests for Security Functions
**Severity:** LOW
**CWE:** CWE-693: Protection Mechanism Failure

**Issue:**
- No security-specific tests
- No fuzzing
- No penetration testing

**Recommendation:**
```python
# tests/test_security.py
import pytest
from ssh_manager import SSHManager

class TestSecurityInputValidation:
    """Test input validation security"""

    def test_command_injection_blocked(self):
        """Test that command injection attempts are blocked"""
        ssh = SSHManager("localhost", "test", "test")

        malicious_paths = [
            "/tmp; rm -rf /",
            "/tmp && cat /etc/passwd",
            "/tmp`whoami`",
            "/tmp$(whoami)",
        ]

        for path in malicious_paths:
            with pytest.raises(ValueError):
                ssh._validate_path(path)

    def test_path_traversal_blocked(self):
        """Test that path traversal is blocked"""
        ssh = SSHManager("localhost", "test", "test")

        with pytest.raises(ValueError):
            ssh._validate_path("../../../../etc/passwd")

    def test_file_size_limit(self):
        """Test that large files are rejected"""
        ssh = SSHManager("localhost", "test", "test")

        # Try to upload file larger than MAX_FILE_SIZE
        with pytest.raises(ValueError):
            ssh._validate_file_operation(
                "huge_file.bin",
                "/tmp/huge_file.bin",
                'upload'
            )
```

---

## 5. RISK ASSESSMENT MATRIX

| Vulnerability | Severity | Likelihood | Impact | Risk Score |
|---------------|----------|------------|--------|------------|
| Plaintext Password Storage | Critical | High | Critical | **9.8** |
| Missing Host Key Verification | Critical | Medium | Critical | **8.6** |
| Command Injection | Critical | High | Critical | **9.1** |
| Unsafe File Operations | Critical | High | High | **8.8** |
| No Audit Logging | High | High | High | **7.5** |
| No Rate Limiting | High | Medium | High | **7.0** |
| No Input Validation | High | High | High | **7.8** |
| Weak Timeout Handling | High | Medium | Medium | **6.5** |
| No Authorization | High | Medium | High | **7.2** |
| Information Leakage | Medium | Low | Medium | **4.5** |
| No Session Management | Medium | Medium | Medium | **5.0** |
| Hardcoded Paths | Medium | Low | Low | **3.5** |
| No Version Pinning | Low | Low | Low | **2.5** |
| No Security Tests | Low | Medium | Low | **3.0** |

---

## 6. SECURITY HARDENING ROADMAP

### Phase 1: Critical Fixes (Week 1)
1. ✅ Implement encrypted credential storage
2. ✅ Add host key verification
3. ✅ Fix command injection vulnerabilities
4. ✅ Add file operation validation

### Phase 2: High Priority (Week 2-3)
5. ✅ Implement comprehensive audit logging
6. ✅ Add rate limiting
7. ✅ Create command validation layer
8. ✅ Improve timeout handling with retries

### Phase 3: Authorization & Session Management (Week 4)
9. ✅ Implement RBAC system
10. ✅ Add session management
11. ✅ Create permission decorators

### Phase 4: Best Practices (Week 5)
12. ✅ Improve error messages
13. ✅ Add security unit tests
14. ✅ Pin dependency versions
15. ✅ Security documentation

### Phase 5: Advanced Security (Week 6+)
16. ✅ SSH key authentication support
17. ✅ Multi-factor authentication
18. ✅ Security scanning integration
19. ✅ Compliance reporting

---

## 7. SECURITY BEST PRACTICES CHECKLIST

### Credential Management
- [ ] Store passwords encrypted (keyring/vault)
- [ ] Support SSH key authentication
- [ ] Implement credential rotation
- [ ] Never log credentials
- [ ] Clear credentials from memory after use

### Network Security
- [ ] Verify host keys (RejectPolicy)
- [ ] Use SSH certificates when possible
- [ ] Implement connection timeouts
- [ ] Support for bastion/jump hosts
- [ ] SSH config file integration

### Input Validation
- [ ] Validate all user inputs
- [ ] Sanitize file paths
- [ ] Quote shell arguments
- [ ] Check file sizes
- [ ] Validate file types

### Authorization
- [ ] Implement RBAC
- [ ] Permission checks on operations
- [ ] Resource quotas per user
- [ ] Audit trail for all actions

### Logging & Monitoring
- [ ] Log all authentication attempts
- [ ] Log all command execution
- [ ] Log all file transfers
- [ ] Alert on suspicious activity
- [ ] Regular log review

### Operational Security
- [ ] Rate limiting
- [ ] Session timeouts
- [ ] Connection pooling limits
- [ ] Regular security updates
- [ ] Dependency vulnerability scanning

---

## 8. COMPLIANCE CONSIDERATIONS

### SOC 2 Type II
- Implement audit logging (CC6.1)
- Access controls (CC6.6)
- Change management (CC8.1)

### HIPAA
- Encrypt PHI at rest (§164.312(a)(2)(iv))
- Audit logs (§164.312(b))
- Access controls (§164.312(a)(1))

### PCI-DSS
- Secure authentication (Req 8)
- Track and monitor logs (Req 10)
- Regular testing (Req 11)

### GDPR
- Data protection by design (Art 25)
- Breach notification (Art 33)
- Access controls (Art 32)

---

## 9. RECOMMENDATIONS FOR DANGEROUS OPERATIONS

### Approval Workflow

Implement a tiered approval system for dangerous operations:

```python
from enum import Enum
from typing import Optional

class RiskLevel(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

class DangerousOperation:
    """Dangerous operation requiring approval"""

    OPERATIONS = {
        'file_delete': RiskLevel.HIGH,
        'system_reboot': RiskLevel.CRITICAL,
        'service_stop': RiskLevel.HIGH,
        'config_change': RiskLevel.MEDIUM,
        'user_modify': RiskLevel.HIGH,
        'firewall_change': RiskLevel.CRITICAL,
    }

    @classmethod
    def get_risk_level(cls, operation: str) -> RiskLevel:
        return cls.OPERATIONS.get(operation, RiskLevel.LOW)

    @classmethod
    def requires_approval(cls, operation: str) -> bool:
        risk = cls.get_risk_level(operation)
        return risk in {RiskLevel.HIGH, RiskLevel.CRITICAL}

class ApprovalManager:
    """Manage approval workflow"""

    def __init__(self):
        self.pending_approvals = {}
        self.approved_operations = {}

    def request_approval(self, operation: str, details: dict) -> str:
        """Request approval for dangerous operation"""
        request_id = f"{operation}_{time.time()}"
        self.pending_approvals[request_id] = {
            'operation': operation,
            'details': details,
            'timestamp': time.time(),
            'approved': False
        }
        return request_id

    def approve(self, request_id: str, approver: str) -> bool:
        """Approve a pending operation"""
        if request_id in self.pending_approvals:
            self.pending_approvals[request_id]['approved'] = True
            self.pending_approvals[request_id]['approver'] = approver
            self.approved_operations[request_id] = self.pending_approvals[request_id]
            return True
        return False

    def check_approval(self, request_id: str) -> bool:
        """Check if operation is approved"""
        return request_id in self.approved_operations

# Example usage
approval_manager = ApprovalManager()

@mcp.tool()
def ssh_delete_file(username: str, remote_path: str,
                   approval_id: Optional[str] = None) -> CommandResult:
    """Delete file on remote server (requires approval)"""

    if DangerousOperation.requires_approval('file_delete'):
        if not approval_id or not approval_manager.check_approval(approval_id):
            # Request approval
            request_id = approval_manager.request_approval('file_delete', {
                'path': remote_path,
                'user': username
            })
            return CommandResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Approval required. Request ID: {request_id}. "
                      f"Use approve('{request_id}') to approve."
            )

    # Proceed with deletion
    ssh = get_ssh_connection(username)
    exit_code, stdout, stderr = ssh.execute_command(f"rm {remote_path}")
    return CommandResult(success=exit_code==0, exit_code=exit_code,
                       stdout=stdout, stderr=stderr)

@mcp.tool()
def approve_operation(request_id: str, approver: str) -> dict:
    """Approve a dangerous operation"""
    success = approval_manager.approve(request_id, approver)
    return {
        'request_id': request_id,
        'approved': success,
        'approver': approver
    }
```

---

## 10. CONCLUSION

The SSH MCP Server has **CRITICAL security vulnerabilities** that must be addressed before production use. The most urgent issues are:

1. **Plaintext password storage** - Immediate credential theft risk
2. **Missing host key verification** - MITM attack vulnerability
3. **Command injection** - Remote code execution vulnerability
4. **Unsafe file operations** - Data exfiltration and system compromise risk

### Immediate Actions Required:

1. **STOP** - Do not use in production with sensitive data
2. **IMPLEMENT** encrypted credential storage (Phase 1)
3. **ENABLE** host key verification (Phase 1)
4. **FIX** command injection vulnerabilities (Phase 1)
5. **ADD** comprehensive audit logging (Phase 2)

### Long-term Security Goals:

- Implement SSH key-only authentication
- Add multi-factor authentication
- Achieve SOC 2 Type II compliance
- Regular security audits and penetration testing
- Security training for all users

### Security Maturity Model:

Current State: **Level 1 (Ad Hoc)** - No formal security practices

Target State: **Level 5 (Optimizing)** - Continuous security improvement

---

## Appendix A: Security Testing Commands

```bash
# Test for command injection
python -c "from ssh_manager import SSHManager; s = SSHManager('localhost', 'test', 'test'); s._validate_path('/tmp; rm -rf /')"

# Test host key verification
python -c "from ssh_manager import SSHManager; s = SSHManager('unknown-host.com', 'test', 'test'); s.connect()"

# Test credential encryption
python -c "from config import ConfigManager; c = ConfigManager(); c.add_host('test', 'localhost', 'user', 'password123')"

# Security scan
pip install safety
safety check

# Dependency audit
pip install pip-audit
pip-audit
```

---

## Appendix B: Security Configuration Example

```yaml
# config/security.yaml
security:
  # Credential storage
  credentials:
    storage: keyring  # or 'vault', 'env'
    encryption: aes-256-gcm
    rotation_days: 90

  # SSH settings
  ssh:
    host_key_verification: strict  # 'strict', 'accept', 'disabled'
    known_hosts_file: ~/.ssh/known_hosts
    allowed_auth_methods: [publickey, password]
    max_auth_tries: 3

  # Command execution
  commands:
    allow_dangerous: false
    max_command_length: 10000
    timeout_seconds: 120
    require_approval_for:
      - rm
      - dd
      - mkfs
      - shutdown
      - reboot

  # File operations
  files:
    max_size_mb: 100
    allowed_types:
      - text/*
      - application/json
      - application/xml
    blocked_paths:
      - /etc/passwd
      - /etc/shadow
      - /root/.ssh

  # Rate limiting
  rate_limiting:
    max_requests_per_minute: 30
    max_file_transfers_per_hour: 10

  # Session management
  sessions:
    timeout_seconds: 300
    max_duration_seconds: 3600
    max_concurrent: 5

  # Audit logging
  audit:
    enabled: true
    log_file: /var/log/ssh-mcp/audit.log
    log_level: INFO
    retention_days: 90

  # Authorization
  authorization:
    enabled: true
    default_role: user
    roles:
      guest:
        permissions: [read]
      user:
        permissions: [read, execute, upload, download]
      admin:
        permissions: [read, write, execute, upload, download, delete, admin]
```

---

**Report Generated:** 2025-03-10
**Next Review:** 2025-04-10
**Report Version:** 1.0

---

*This security audit should be reviewed quarterly and after any significant changes to the codebase.*
