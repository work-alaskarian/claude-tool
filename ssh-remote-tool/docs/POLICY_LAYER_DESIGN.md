# Policy/Security Layer - Component Design Document

**Component:** Policy/Security Layer
**Author:** Architecture Researcher
**Date:** March 10, 2026
**Status:** Design Phase
**Priority:** CRITICAL (Phase 2)

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Class Design](#class-design)
4. [Data Models](#data-models)
5. [Policy Specification](#policy-specification)
6. [Implementation Details](#implementation-details)
7. [Error Handling](#error-handling)
8. [Testing Strategy](#testing-strategy)
9. [Code Structure](#code-structure)

---

## Overview

### Purpose

The Policy/Security Layer provides comprehensive security validation and enforcement for all SSH MCP operations. It acts as a gateway between tool invocations and actual execution, ensuring:

- Commands are validated against security policies
- Dangerous operations are blocked or require explicit approval
- Host access is controlled via whitelist/blacklist
- User permissions are enforced
- Resource quotas are maintained
- All operations are logged for audit

### Key Features

1. **Command Validation**
   - Dangerous command detection and blocking
   - Command pattern matching (allow/deny lists)
   - Shell injection prevention
   - Path traversal protection

2. **Host Access Control**
   - Whitelist mode (only allowed hosts)
   - Blacklist mode (block specific hosts)
   - IP range validation
   - DNS verification

3. **User Permissions**
   - Role-based access control
   - Per-user operation permissions
   - Per-host permissions
   - Temporary elevation workflows

4. **Resource Management**
   - Session quotas per user
   - Command execution quotas
   - Rate limiting
   - Timeout enforcement

5. **Audit Logging**
   - All operations logged
   - Security events tracked
   - Failed attempts recorded
   - Compliance reporting

### Security Principles

1. **Defense in Depth**: Multiple validation layers
2. **Principle of Least Privilege**: Minimum necessary access
3. **Fail Securely**: Default deny, not allow
4. **Audit Everything**: Complete traceability
5. **Zero Trust**: Validate every request

---

## Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    MCP Tool Layer                          │
│  ssh_execute │ ssh_session_execute │ ssh_file_write        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   Policy Layer                             │
│  (Singleton)                                              │
├─────────────────────────────────────────────────────────────┤
│  validate_command() │ validate_host() │ validate_user()    │
│  check_quotas()     │ enforce_policy() │ log_operation()   │
└──────────────────────────┬──────────────────────────────────┘
                           │
           ┌───────────────┼───────────────┐
           ▼               ▼               ▼
┌─────────────────┐ ┌─────────────┐ ┌─────────────┐
│ Policy Config   │ │ Audit Logger│ │ Permission  │
│                 │ │             │ │ Store       │
│ - Rules         │ │ - Log files │ │ - User roles│
│ - Lists         │ │ - Events    │ │ - Host ACLs │
│ - Quotas        │ │ - Alerts    │ │             │
└─────────────────┘ └─────────────┘ └─────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              SSH Manager / Session Manager                 │
└─────────────────────────────────────────────────────────────┘
```

### Validation Flow

```
┌─────────────┐
│  REQUEST    │ User initiates operation
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ VALIDATE    │ - Check host whitelist
│ HOST        │ - Check host blacklist
│             │ - Verify host format
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ VALIDATE    │ - Check user exists
│ USER        │ - Check user enabled
│             │ - Load user permissions
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ VALIDATE    │ - Check operation permission
│ PERMISSION  │ - Check host permission
│             │ - Check resource access
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ VALIDATE    │ - Check dangerous commands
│ COMMAND     │ - Check command patterns
│             │ - Sanitize input
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ CHECK       │ - Check session quotas
│ QUOTAS      │ - Check command quotas
│             │ - Check rate limits
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ ENFORCE     │ - Apply command filters
│ POLICY      │ - Add safety wrappers
│             │ - Set timeouts
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ EXECUTE     │ - Log operation start
│ OPERATION   │ - Execute with monitoring
└──────┬──────┘
       │
       ▼
┌─────────────┐
│ LOG RESULT  │ - Log operation result
│             │ - Update quotas
│             │ - Check for security events
└─────────────┘
```

---

## Class Design

### PolicyLayer

```python
class PolicyLayer:
    """
    Security and operation policy enforcement layer.

    This class provides comprehensive validation and enforcement of security
    policies for all SSH MCP operations. It acts as a singleton gateway
    between tool invocations and actual execution.

    Attributes:
        config: PolicyConfig with all security rules
        audit_logger: AuditLogger for logging operations
        permission_store: PermissionStore for user permissions
        quota_manager: QuotaManager for resource tracking
    """

    def __init__(self, config_path: str = None):
        """
        Initialize Policy Layer.

        Args:
            config_path: Path to policy configuration file.
                        If None, uses default config path.
        """
        self.config = self._load_config(config_path)
        self.audit_logger = AuditLogger(self.config.audit_config)
        self.permission_store = PermissionStore(self.config.permission_config)
        self.quota_manager = QuotaManager(self.config.quota_config)
        self.dangerous_commands = DangerousCommandDetector(self.config.dangerous_commands)

    def validate_operation(
        self,
        operation: str,
        user: str,
        host: str,
        params: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate an operation against all security policies.

        This is the main entry point for policy validation. It checks
        host access, user permissions, command safety, and quotas.

        Args:
            operation: Operation name (e.g., "ssh_execute")
            user: Username performing operation
            host: Target host
            params: Operation parameters

        Returns:
            ValidationResult with allowed status and reason
        """
        # Log attempt
        self.audit_logger.log_attempt(operation, user, host, params)

        # Validate host
        host_result = self.validate_host(user, host)
        if not host_result.allowed:
            return host_result

        # Validate user
        user_result = self.validate_user(user)
        if not user_result.allowed:
            return user_result

        # Validate permissions
        perm_result = self.validate_permission(operation, user, host, params)
        if not perm_result.allowed:
            return perm_result

        # Validate command (if applicable)
        if operation in ["ssh_execute", "ssh_session_execute"]:
            command = params.get("command", "")
            cmd_result = self.validate_command(command, user, host)
            if not cmd_result.allowed:
                return cmd_result

        # Check quotas
        quota_result = self.check_quotas(operation, user, host)
        if not quota_result.allowed:
            return quota_result

        return ValidationResult(allowed=True)

    def validate_host(self, user: str, host: str) -> ValidationResult:
        """
        Validate host access for user.

        Checks whitelist/blacklist based on configured mode.

        Args:
            user: Username
            host: Target host

        Returns:
            ValidationResult
        """
        # Check host format
        if not self._is_valid_host_format(host):
            return ValidationResult(
                allowed=False,
                reason=f"Invalid host format: {host}",
                error_code="INVALID_HOST_FORMAT"
            )

        # Whitelist mode
        if self.config.host_access_mode == "whitelist":
            if host not in self.config.allowed_hosts:
                # Check if user has exception
                user_exceptions = self.config.host_exceptions.get(user, [])
                if host not in user_exceptions:
                    return ValidationResult(
                        allowed=False,
                        reason=f"Host not in whitelist: {host}",
                        error_code="HOST_NOT_WHITELISTED"
                    )

        # Blacklist mode
        if self.config.host_access_mode == "blacklist":
            if host in self.config.blocked_hosts:
                return ValidationResult(
                    allowed=False,
                    reason=f"Host is blacklisted: {host}",
                    error_code="HOST_BLACKLISTED"
                )

        return ValidationResult(allowed=True)

    def validate_user(self, user: str) -> ValidationResult:
        """
        Validate user status and permissions.

        Args:
            user: Username

        Returns:
            ValidationResult
        """
        # Check if user exists
        if not self.permission_store.user_exists(user):
            return ValidationResult(
                allowed=False,
                reason=f"User not found: {user}",
                error_code="USER_NOT_FOUND"
            )

        # Check if user is enabled
        if not self.permission_store.is_user_enabled(user):
            return ValidationResult(
                allowed=False,
                reason=f"User is disabled: {user}",
                error_code="USER_DISABLED"
            )

        return ValidationResult(allowed=True)

    def validate_permission(
        self,
        operation: str,
        user: str,
        host: str,
        params: Dict[str, Any]
    ) -> ValidationResult:
        """
        Validate user has permission for operation.

        Args:
            operation: Operation name
            user: Username
            host: Target host
            params: Operation parameters

        Returns:
            ValidationResult
        """
        # Get user permissions
        permissions = self.permission_store.get_user_permissions(user)

        # Check operation permission
        if operation not in permissions.allowed_operations:
            # Check for wildcard
            if "*" not in permissions.allowed_operations:
                return ValidationResult(
                    allowed=False,
                    reason=f"Operation not allowed: {operation}",
                    error_code="OPERATION_NOT_ALLOWED"
                )

        # Check host permission
        if host not in permissions.allowed_hosts:
            if "*" not in permissions.allowed_hosts:
                return ValidationResult(
                    allowed=False,
                    reason=f"Host not allowed for user: {host}",
                    error_code="HOST_NOT_ALLOWED"
                )

        # Check resource-specific permissions
        if operation.startswith("ssh_file"):
            path = params.get("path", params.get("remote_path", ""))
            if not self._validate_path_access(user, path, permissions):
                return ValidationResult(
                    allowed=False,
                    reason=f"Path access denied: {path}",
                    error_code="PATH_ACCESS_DENIED"
                )

        return ValidationResult(allowed=True)

    def validate_command(
        self,
        command: str,
        user: str,
        host: str
    ) -> ValidationResult:
        """
        Validate command for safety.

        Checks for dangerous commands, injection attempts, and policy violations.

        Args:
            command: Command to validate
            user: Username
            host: Target host

        Returns:
            ValidationResult with modified command if needed
        """
        # Check for dangerous commands
        dangerous = self.dangerous_commands.check(command)
        if dangerous.is_dangerous:
            # Check if user has override permission
            if not self.permission_store.can_override_dangerous(user):
                return ValidationResult(
                    allowed=False,
                    reason=f"Dangerous command blocked: {command}",
                    error_code="DANGEROUS_COMMAND",
                    details=dangerous.reason
                )

        # Check for command patterns
        pattern_result = self._check_command_patterns(command, user)
        if not pattern_result.allowed:
            return pattern_result

        # Check for injection attempts
        if self._has_injection_attempt(command):
            return ValidationResult(
                allowed=False,
                reason=f"Potential injection attempt detected",
                error_code="INJECTION_ATTEMPT"
            )

        # Sanitize command
        sanitized = self._sanitize_command(command)

        return ValidationResult(
            allowed=True,
            modified_command=sanitized
        )

    def check_quotas(
        self,
        operation: str,
        user: str,
        host: str
    ) -> ValidationResult:
        """
        Check if operation would exceed quotas.

        Args:
            operation: Operation name
            user: Username
            host: Target host

        Returns:
            ValidationResult
        """
        # Check session quota
        if operation in ["ssh_session_start"]:
            session_count = self.quota_manager.get_session_count(user)
            session_limit = self.quota_manager.get_session_limit(user)
            if session_count >= session_limit:
                return ValidationResult(
                    allowed=False,
                    reason=f"Session quota exceeded: {session_count}/{session_limit}",
                    error_code="QUOTA_EXCEEDED"
                )

        # Check command quota
        if operation in ["ssh_execute", "ssh_session_execute"]:
            command_count = self.quota_manager.get_command_count(user, window=3600)
            command_limit = self.quota_manager.get_command_limit(user, window=3600)
            if command_count >= command_limit:
                return ValidationResult(
                    allowed=False,
                    reason=f"Command quota exceeded: {command_count}/{command_limit}",
                    error_code="QUOTA_EXCEEDED"
                )

        # Check rate limit
        if not self.quota_manager.check_rate_limit(user, operation):
            return ValidationResult(
                allowed=False,
                reason="Rate limit exceeded",
                error_code="RATE_LIMIT_EXCEEDED"
            )

        return ValidationResult(allowed=True)

    def log_operation(
        self,
        operation: str,
        user: str,
        host: str,
        params: Dict[str, Any],
        result: Any,
        duration: float
    ):
        """
        Log operation for audit.

        Args:
            operation: Operation name
            user: Username
            host: Target host
            params: Operation parameters
            result: Operation result
            duration: Duration in seconds
        """
        self.audit_logger.log_operation(
            operation=operation,
            user=user,
            host=host,
            params=params,
            result=result,
            duration=duration
        )

        # Update quotas
        self.quota_manager.record_operation(operation, user)

    def enforce_policy(
        self,
        command: str,
        user: str,
        host: str
    ) -> str:
        """
        Enforce policy on command before execution.

        May add safety wrappers, set limits, or modify command.

        Args:
            command: Original command
            user: Username
            host: Target host

        Returns:
            Modified command with policy enforcement
        """
        # Add timeout wrapper
        timeout = self._get_command_timeout(user, command)
        if timeout:
            command = f"timeout {timeout}s {command}"

        # Add resource limits
        limits = self._get_resource_limits(user, host)
        if limits:
            limit_str = " ".join([f"{k}={v}" for k, v in limits.items()])
            command = f"ulimit {limit_str} && {command}"

        # Add safety wrappers for dangerous operations
        if self.dangerous_commands.check(command).is_dangerous:
            command = self._add_safety_wrapper(command)

        return command

    def _is_valid_host_format(self, host: str) -> bool:
        """Check if host format is valid."""
        import re
        # IP address or hostname
        ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        hostname_pattern = r'^[a-zA-Z0-9][a-zA-Z0-9\-\.]*[a-zA-Z0-9]$'
        return bool(re.match(ip_pattern, host) or re.match(hostname_pattern, host))

    def _has_injection_attempt(self, command: str) -> bool:
        """Check for command injection attempts."""
        dangerous_patterns = [
            r';\s*rm\s',
            r'\|\s*rm\s',
            r'`.*`',
            r'\$\(.*\)',
            r'&&.*rm',
            r'\|\|.*rm',
        ]
        import re
        for pattern in dangerous_patterns:
            if re.search(pattern, command):
                return True
        return False

    def _sanitize_command(self, command: str) -> str:
        """Sanitize command by removing or escaping dangerous characters."""
        # Remove extra spaces
        command = " ".join(command.split())
        # Escape special characters (basic implementation)
        return command

    def _add_safety_wrapper(self, command: str) -> str:
        """Add safety wrapper for dangerous commands."""
        # Ask for confirmation (in interactive mode)
        # Or add --preserve-root flag for rm
        if "rm -rf" in command and "--preserve-root" not in command:
            command = command.replace("rm -rf", "rm -rf --preserve-root")
        return command

    def _get_command_timeout(self, user: str, command: str) -> int:
        """Get timeout for command based on user and command type."""
        return self.config.timeouts.get("default", 120)

    def _get_resource_limits(self, user: str, host: str) -> Dict[str, int]:
        """Get resource limits for user on host."""
        return self.config.resource_limits.get(user, {})

    def _check_command_patterns(self, command: str, user: str) -> ValidationResult:
        """Check command against allow/deny patterns."""
        # Check deny patterns first
        for pattern in self.config.deny_patterns:
            if pattern.search(command):
                return ValidationResult(
                    allowed=False,
                    reason=f"Command matches deny pattern",
                    error_code="PATTERN_DENIED"
                )

        # If allow patterns exist, command must match one
        if self.config.allow_patterns:
            matched = False
            for pattern in self.config.allow_patterns:
                if pattern.search(command):
                    matched = True
                    break

            if not matched:
                return ValidationResult(
                    allowed=False,
                    reason=f"Command doesn't match any allow pattern",
                    error_code="PATTERN_NOT_ALLOWED"
                )

        return ValidationResult(allowed=True)

    def _validate_path_access(
        self,
        user: str,
        path: str,
        permissions: UserPermissions
    ) -> bool:
        """Validate user has access to path."""
        # Check against allowed paths
        for allowed_path in permissions.allowed_paths:
            if path.startswith(allowed_path):
                return True

        # Check against denied paths
        for denied_path in permissions.denied_paths:
            if path.startswith(denied_path):
                return False

        # Default: allow if no specific restrictions
        return True

    def _load_config(self, config_path: str = None) -> PolicyConfig:
        """Load policy configuration from file."""
        if config_path is None:
            config_path = os.path.join(
                Path.home(),
                '.ssh-remote',
                'policy.yaml'
            )

        if os.path.exists(config_path):
            return PolicyConfig.load(config_path)
        else:
            # Return default config
            return PolicyConfig.default()
```

### DangerousCommandDetector

```python
class DangerousCommandDetector:
    """
    Detects potentially dangerous commands.

    Analyzes commands for patterns that could cause damage,
    data loss, or security issues.
    """

    DANGEROUS_PATTERNS = {
        "rm_rf_root": {
            "pattern": r"rm\s+-rf\s+/",
            "severity": "critical",
            "reason": "Attempting to delete root directory"
        },
        "rm_rf_var": {
            "pattern": r"rm\s+-rf\s+/var",
            "severity": "critical",
            "reason": "Attempting to delete system directory"
        },
        "rm_rf_etc": {
            "pattern": r"rm\s+-rf\s+/etc",
            "severity": "critical",
            "reason": "Attempting to delete configuration directory"
        },
        "dd_zero": {
            "pattern": r"dd\s+if=/dev/zero",
            "severity": "critical",
            "reason": "Attempting to overwrite disk with zeros"
        },
        "mkfs": {
            "pattern": r"mkfs",
            "severity": "critical",
            "reason": "Attempting to format filesystem"
        },
        "fork_bomb": {
            "pattern": r":\(\)\s*{\s*:\s*\|\s*:\s*&\s*}\s*;",
            "severity": "critical",
            "reason": "Fork bomb detected"
        },
        "chmod_777_root": {
            "pattern": r"chmod\s+777\s+/",
            "severity": "high",
            "reason": "Attempting to make world-writable root"
        },
        "iptables_flush": {
            "pattern": r"iptables\s+-F",
            "severity": "high",
            "reason": "Attempting to flush firewall rules"
        },
        "userdel": {
            "pattern": r"userdel\s+-r",
            "severity": "high",
            "reason": "Attempting to delete user with home directory"
        },
    }

    def __init__(self, custom_patterns: Dict[str, Dict] = None):
        """
        Initialize detector with optional custom patterns.

        Args:
            custom_patterns: Additional dangerous patterns to check
        """
        self.patterns = {**self.DANGEROUS_PATTERNS}
        if custom_patterns:
            self.patterns.update(custom_patterns)

    def check(self, command: str) -> DangerousCommandResult:
        """
        Check if command is dangerous.

        Args:
            command: Command to check

        Returns:
            DangerousCommandResult with findings
        """
        import re

        for name, info in self.patterns.items():
            if re.search(info["pattern"], command):
                return DangerousCommandResult(
                    is_dangerous=True,
                    severity=info["severity"],
                    reason=info["reason"],
                    pattern_name=name
                )

        return DangerousCommandResult(is_dangerous=False)

    def add_pattern(
        self,
        name: str,
        pattern: str,
        severity: str,
        reason: str
    ):
        """Add custom dangerous pattern."""
        self.patterns[name] = {
            "pattern": pattern,
            "severity": severity,
            "reason": reason
        }
```

### QuotaManager

```python
class QuotaManager:
    """
    Manages resource quotas for users and operations.

    Tracks and enforces:
    - Session quotas
    - Command quotas
    - Rate limits
    - Resource usage
    """

    def __init__(self, config: QuotaConfig):
        """
        Initialize quota manager.

        Args:
            config: Quota configuration
        """
        self.config = config
        self.usage: Dict[str, QuotaUsage] = {}
        self._lock = threading.Lock()

    def get_session_count(self, user: str) -> int:
        """Get current session count for user."""
        # Implementation tracks active sessions
        return len([s for s in self.usage.get(user, []).sessions if s.active])

    def get_session_limit(self, user: str) -> int:
        """Get session limit for user."""
        user_config = self.config.user_quotas.get(user)
        if user_config:
            return user_config.max_sessions
        return self.config.default_max_sessions

    def get_command_count(self, user: str, window: int = 3600) -> int:
        """Get command count in time window."""
        cutoff = time.time() - window
        user_usage = self.usage.get(user, QuotaUsage(user))
        return len([c for c in user_usage.commands if c.timestamp > cutoff])

    def get_command_limit(self, user: str, window: int = 3600) -> int:
        """Get command limit in time window."""
        user_config = self.config.user_quotas.get(user)
        if user_config:
            return user_config.max_commands_per_hour
        return self.config.default_max_commands_per_hour

    def check_rate_limit(self, user: str, operation: str) -> bool:
        """Check if user has exceeded rate limit."""
        user_usage = self.usage.get(user, QuotaUsage(user))
        now = time.time()

        # Get rate limit config
        rate_limit = self._get_rate_limit(user, operation)

        # Count operations in window
        cutoff = now - rate_limit.window
        recent_ops = [
            op for op in user_usage.operations
            if op.operation == operation and op.timestamp > cutoff
        ]

        return len(recent_ops) < rate_limit.max_count

    def record_operation(self, operation: str, user: str):
        """Record operation for quota tracking."""
        with self._lock:
            if user not in self.usage:
                self.usage[user] = QuotaUsage(user)

            self.usage[user].operations.append(
                OperationRecord(
                    operation=operation,
                    timestamp=time.time()
                )
            )

    def _get_rate_limit(self, user: str, operation: str) -> RateLimit:
        """Get rate limit for user and operation."""
        user_config = self.config.user_quotas.get(user)
        if user_config and operation in user_config.rate_limits:
            return user_config.rate_limits[operation]
        return self.config.default_rate_limits.get(
            operation,
            RateLimit(max_count=100, window=60)  # Default: 100 per minute
        )
```

---

## Data Models

### PolicyConfig

```python
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Pattern
from datetime import datetime
import re

class PolicyConfig(BaseModel):
    """Complete policy configuration."""

    # Host access control
    host_access_mode: str = Field(
        description="Access mode: 'whitelist' or 'blacklist'",
        default="whitelist"
    )
    allowed_hosts: List[str] = Field(
        description="List of allowed hosts (whitelist mode)",
        default_factory=list
    )
    blocked_hosts: List[str] = Field(
        description="List of blocked hosts (blacklist mode)",
        default_factory=list
    )
    host_exceptions: Dict[str, List[str]] = Field(
        description="User-specific host exceptions",
        default_factory=dict
    )

    # Command patterns
    allow_patterns: List[str] = Field(
        description="Regex patterns for allowed commands",
        default_factory=list
    )
    deny_patterns: List[str] = Field(
        description="Regex patterns for denied commands",
        default_factory=[
            r"rm\s+-rf\s+/",
            r"dd\s+if=/dev/zero",
            r":\(\)\s*{\s*:\s*\|\s*:\s*&\s*}\s*;",
        ]
    )

    # Dangerous commands
    dangerous_commands: Dict[str, Dict] = Field(
        description="Custom dangerous command patterns",
        default_factory=dict
    )

    # Timeouts
    timeouts: Dict[str, int] = Field(
        description="Operation timeouts in seconds",
        default_factory=lambda: {
            "default": 120,
            "file_transfer": 300,
            "rsync": 600,
        }
    )

    # Resource limits
    resource_limits: Dict[str, Dict[str, int]] = Field(
        description="Resource limits per user",
        default_factory=dict
    )

    # Quotas
    quota_config: QuotaConfig = Field(default_factory=QuotaConfig)

    # Permissions
    permission_config: PermissionConfig = Field(default_factory=PermissionConfig)

    # Audit logging
    audit_config: AuditConfig = Field(default_factory=AuditConfig)

    @classmethod
    def default(cls) -> 'PolicyConfig':
        """Create default policy configuration."""
        return cls()

    def load(cls, path: str) -> 'PolicyConfig':
        """Load configuration from YAML file."""
        import yaml
        with open(path) as f:
            data = yaml.safe_load(f)
        return cls(**data)

    def save(self, path: str):
        """Save configuration to YAML file."""
        import yaml
        with open(path, 'w') as f:
            yaml.dump(self.dict(), f)
```

### ValidationResult

```python
class ValidationResult(BaseModel):
    """Result of policy validation."""

    allowed: bool = Field(description="Whether operation is allowed")
    reason: str = Field(description="Reason for denial", default="")
    error_code: str = Field(description="Error code for denial", default="")
    modified_command: Optional[str] = Field(
        description="Modified/sanitized command",
        default=None
    )
    details: Dict[str, Any] = Field(
        description="Additional details",
        default_factory=dict
    )
```

### DangerousCommandResult

```python
class DangerousCommandResult(BaseModel):
    """Result of dangerous command check."""

    is_dangerous: bool = Field(description="Whether command is dangerous")
    severity: str = Field(
        description="Severity level: critical, high, medium, low",
        default="low"
    )
    reason: str = Field(description="Reason for danger", default="")
    pattern_name: str = Field(description="Name of matched pattern", default="")
```

### UserPermissions

```python
class UserPermissions(BaseModel):
    """Permissions for a user."""

    username: str = Field(description="Username")
    enabled: bool = Field(description="Whether user is enabled", default=True)
    role: str = Field(description="User role", default="user")
    allowed_operations: List[str] = Field(
        description="Operations user can perform",
        default_factory=lambda: ["ssh_execute", "ssh_session_start"]
    )
    allowed_hosts: List[str] = Field(
        description="Hosts user can access",
        default_factory=lambda: ["*"]
    )
    allowed_paths: List[str] = Field(
        description="Paths user can access",
        default_factory=lambda: ["~", "/tmp"]
    )
    denied_paths: List[str] = Field(
        description="Paths user cannot access",
        default_factory=lambda: ["/etc", "/root", "/var/log"]
    )
    can_override_dangerous: bool = Field(
        description="Can execute dangerous commands",
        default=False
    )
```

### QuotaConfig

```python
class QuotaConfig(BaseModel):
    """Quota configuration."""

    default_max_sessions: int = Field(description="Default max sessions per user", default=5)
    default_max_commands_per_hour: int = Field(
        description="Default max commands per hour",
        default=100
    )
    default_rate_limits: Dict[str, 'RateLimit'] = Field(
        description="Default rate limits",
        default_factory=lambda: {
            "ssh_execute": RateLimit(max_count=100, window=60),
            "ssh_file_write": RateLimit(max_count=50, window=60),
        }
    )
    user_quotas: Dict[str, 'UserQuota'] = Field(
        description="User-specific quotas",
        default_factory=dict
    )

class RateLimit(BaseModel):
    """Rate limit configuration."""

    max_count: int = Field(description="Max operations in window")
    window: int = Field(description="Time window in seconds")

class UserQuota(BaseModel):
    """User-specific quota."""

    username: str = Field(description="Username")
    max_sessions: int = Field(description="Max sessions", default=5)
    max_commands_per_hour: int = Field(description="Max commands per hour", default=100)
    rate_limits: Dict[str, RateLimit] = Field(
        description="Per-operation rate limits",
        default_factory=dict
    )
```

### QuotaUsage

```python
@dataclass
class QuotaUsage:
    """Tracks quota usage for a user."""

    username: str
    sessions: List[SessionRecord] = field(default_factory=list)
    commands: List[CommandRecord] = field(default_factory=list)
    operations: List[OperationRecord] = field(default_factory=list)

@dataclass
class SessionRecord:
    """Record of a session."""

    session_id: str
    created_at: float
    active: bool = True

@dataclass
class OperationRecord:
    """Record of an operation."""

    operation: str
    timestamp: float
```

---

## Policy Specification

### Default Policy Configuration

```yaml
# policy.yaml - Default security policy

# Host access control
host_access_mode: whitelist  # or 'blacklist'
allowed_hosts:
  - "192.168.0.199"
  - "192.168.1.*"
  - "*.example.com"
blocked_hosts: []
host_exceptions:
  admin:
    - "*"

# Command patterns
allow_patterns: []  # Empty means all non-denied commands allowed
deny_patterns:
  - "rm -rf /"
  - "dd if=/dev/zero"
  - "mkfs.*"
  - ":\\(\\).*\\|.*&"
  - "chmod 777 /"

# Dangerous commands (custom)
dangerous_commands:
  delete_database:
    pattern: "rm .*/database/.*"
    severity: "high"
    reason: "Attempting to delete database files"

# Timeouts (seconds)
timeouts:
  default: 120
  file_transfer: 300
  rsync: 600
  dangerous_command: 30

# Resource limits
resource_limits:
  default:
    max_memory: "1G"
    max_cpu_time: 300
  admin: {}

# Quotas
quotas:
  default_max_sessions: 5
  default_max_commands_per_hour: 100
  default_rate_limits:
    ssh_execute:
      max_count: 100
      window: 60  # 100 commands per minute
    ssh_file_write:
      max_count: 50
      window: 60
  user_quotas:
    admin:
      max_sessions: 20
      max_commands_per_hour: 1000
      rate_limits: {}

# Permissions
permissions:
  users:
    admin:
      enabled: true
      role: admin
      allowed_operations: ["*"]
      allowed_hosts: ["*"]
      allowed_paths: ["*"]
      denied_paths: []
      can_override_dangerous: true

    alaskarian:
      enabled: true
      role: user
      allowed_operations:
        - ssh_execute
        - ssh_session_start
        - ssh_file_read
        - ssh_file_write
        - ssh_file_list
      allowed_hosts:
        - "192.168.0.*"
      allowed_paths:
        - "~"
        - "/tmp"
        - "/var/www"
      denied_paths:
        - "/etc"
        - "/root"
      can_override_dangerous: false

# Audit logging
audit:
  log_level: INFO
  log_format: json
  log_operations: true
  log_security_events: true
  log_errors: true
  log_params: true
  log_results: false  # Don't log sensitive data
  retention_days: 90
  max_size_mb: 100
  backup_count: 10
  log_path: "~/.ssh-remote/audit.log"
```

---

## Implementation Details

### Integration with MCP Tools

```python
from policy_layer import get_policy_layer
from exceptions import PolicyViolationError

@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None, password: str = None):
    """Execute command with policy enforcement."""
    policy = get_policy_layer()

    # Validate operation
    result = policy.validate_operation(
        operation="ssh_execute",
        user=username,
        host=host,
        params={"command": command}
    )

    if not result.allowed:
        # Log denied attempt
        policy.audit_logger.log_security_event(
            event_type="operation_denied",
            severity="warning",
            details={
                "operation": "ssh_execute",
                "user": username,
                "host": host,
                "reason": result.reason
            }
        )

        return CommandResult(
            success=False,
            exit_code=-1,
            stdout="",
            stderr=f"Operation denied: {result.reason}"
        )

    # Enforce policy on command
    safe_command = policy.enforce_policy(command, username, host)

    # Execute with timing
    start_time = time.time()
    try:
        ssh = get_ssh_connection(username, host, password)
        exit_code, stdout, stderr = ssh.execute_command(safe_command)
        duration = time.time() - start_time

        result = CommandResult(
            success=exit_code == 0,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr
        )
    finally:
        ssh.close()

    # Log operation
    policy.log_operation(
        operation="ssh_execute",
        user=username,
        host=host,
        params={"command": command},
        result=result.dict(),
        duration=duration
    )

    return result
```

---

## Error Handling

### Custom Exceptions

```python
class PolicyError(Exception):
    """Base exception for policy errors."""
    pass

class PolicyViolationError(PolicyError):
    """Raised when operation violates policy."""
    def __init__(self, reason: str, error_code: str = ""):
        self.reason = reason
        self.error_code = error_code
        super().__init__(f"Policy violation: {reason}")

class QuotaExceededError(PolicyError):
    """Raised when quota is exceeded."""
    def __init__(self, quota_type: str, current: int, limit: int):
        self.quota_type = quota_type
        self.current = current
        self.limit = limit
        super().__init__(
            f"Quota exceeded: {quota_type} ({current}/{limit})"
        )

class RateLimitExceededError(PolicyError):
    """Raised when rate limit is exceeded."""
    pass

class HostAccessDeniedError(PolicyError):
    """Raised when host access is denied."""
    def __init__(self, host: str, reason: str = ""):
        self.host = host
        self.reason = reason
        super().__init__(f"Host access denied: {host} - {reason}")
```

---

## Testing Strategy

### Unit Tests

```python
# tests/test_policy_layer.py

class TestPolicyLayer:
    def test_validate_host_whitelist(self):
        """Test host validation in whitelist mode."""
        policy = PolicyLayer(config_path="test_config_whitelist.yaml")

        # Allowed host
        result = policy.validate_host("user1", "192.168.0.199")
        assert result.allowed

        # Blocked host
        result = policy.validate_host("user1", "10.0.0.1")
        assert not result.allowed
        assert result.error_code == "HOST_NOT_WHITELISTED"

    def test_validate_host_blacklist(self):
        """Test host validation in blacklist mode."""
        policy = PolicyLayer(config_path="test_config_blacklist.yaml")

        # Normal host
        result = policy.validate_host("user1", "192.168.0.199")
        assert result.allowed

        # Blacklisted host
        result = policy.validate_host("user1", "evil.com")
        assert not result.allowed
        assert result.error_code == "HOST_BLACKLISTED"

    def test_validate_dangerous_command(self):
        """Test dangerous command detection."""
        policy = PolicyLayer()

        # Dangerous command
        result = policy.validate_command("rm -rf /", "user1", "host1")
        assert not result.allowed
        assert result.error_code == "DANGEROUS_COMMAND"

        # Safe command
        result = policy.validate_command("ls -la", "user1", "host1")
        assert result.allowed

    def test_quota_enforcement(self):
        """Test quota enforcement."""
        policy = PolicyLayer(config_path="test_config_quotas.yaml")

        # User with low quota
        result = policy.check_quotas("ssh_session_start", "user1", "host1")
        # Assuming user1 has reached session limit
        assert not result.allowed
        assert result.error_code == "QUOTA_EXCEEDED"
```

### Integration Tests

```python
# tests/test_policy_integration.py

class TestPolicyIntegration:
    def test_end_to_end_validation(self):
        """Test complete validation flow."""
        policy = PolicyLayer()

        # Valid operation
        result = policy.validate_operation(
            operation="ssh_execute",
            user="alaskarian",
            host="192.168.0.199",
            params={"command": "ls -la"}
        )
        assert result.allowed

        # Invalid operation
        result = policy.validate_operation(
            operation="ssh_execute",
            user="alaskarian",
            host="evil.com",
            params={"command": "rm -rf /"}
        )
        assert not result.allowed
```

---

## Code Structure

```
ssh-remote-tool/
├── policy_layer.py              # Main PolicyLayer class
├── dangerous_commands.py        # DangerousCommandDetector
├── quota_manager.py             # QuotaManager
├── models/
│   ├── policy.py                # Policy data models
│   └── quota.py                 # Quota data models
├── permissions/
│   ├── store.py                 # PermissionStore
│   └── default.yaml             # Default permissions
├── audit/
│   ├── logger.py                # AuditLogger (see separate design)
│   └── default.yaml             # Default audit config
└── tests/
    ├── test_policy_layer.py
    ├── test_dangerous_commands.py
    └── test_quota_manager.py
```

---

## Summary

The Policy/Security Layer provides:

1. **Command Validation**: Dangerous command detection and blocking
2. **Host Access Control**: Whitelist/blacklist enforcement
3. **User Permissions**: Role-based access control
4. **Resource Quotas**: Session and command limits
5. **Audit Logging**: Complete operation traceability
6. **Policy Enforcement**: Safety wrappers and limits

**Implementation Priority:** Phase 2 (Weeks 4-5)
**Dependencies:** Session Manager (for session quotas)
**Estimated Effort:** 50-70 hours

---

**Document Version:** 1.0
**Status:** Ready for Implementation Review
