# SSH MCP Server - Component Design Document v2.0

**Version:** 2.0
**Last Updated:** 2025-03-10
**Status:** Design Complete
**Author:** Component Designer

---

## Executive Summary

This document provides comprehensive component design specifications for the SSH MCP Server project, addressing security vulnerabilities identified in the security audit and providing a scalable, maintainable architecture for future enhancements.

### Key Design Goals

1. **Security First**: Address all critical vulnerabilities (credential storage, host key verification, command injection)
2. **Modularity**: Clear separation of concerns with well-defined interfaces
3. **Extensibility**: Easy to add new tools and features
4. **Testability**: Components designed for unit and integration testing
5. **Performance**: Connection pooling, caching, async operations
6. **Compliance**: Audit logging, access control, policy enforcement

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Component Hierarchy](#component-hierarchy)
3. [Core Components](#core-components)
4. [Security Components](#security-components)
5. [MCP Server Components](#mcp-server-components)
6. [CLI Components](#cli-components)
7. [Utility Components](#utility-components)
8. [Data Flow](#data-flow)
9. [Interface Definitions](#interface-definitions)
10. [Implementation Priority](#implementation-priority)

---

## Architecture Overview

### Layered Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                        Presentation Layer                       │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  MCP Server     │  │  CLI Tools      │  │  Interactive    │ │
│  │  (FastMCP)      │  │  (Click)        │  │  Shell          │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                         Application Layer                       │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Tool Registry  │  │  Command        │  │  Session        │ │
│  │  & Dispatcher   │  │  Executor       │  │  Manager        │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                          Security Layer                         │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Policy         │  │  Authorization  │  │  Audit          │ │
│  │  Manager        │  │  Manager        │  │  Logger         │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
│  ┌─────────────────┐  ┌─────────────────┐                       │
│  │  Input          │  │  Rate           │                       │
│  │  Validator      │  │  Limiter        │                       │
│  └─────────────────┘  └─────────────────┘                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                           Core Layer                            │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Secure SSH     │  │  Connection     │  │  Credential     │ │
│  │  Manager        │  │  Pool           │  │  Manager        │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
```

---

## Component Hierarchy

### Package Structure

```
ssh-remote-tool/
├── core/                          # Core SSH functionality
│   ├── ssh_manager.py             # Base SSH manager
│   ├── secure_ssh_manager.py      # Security-enhanced SSH manager
│   ├── connection_pool.py         # Connection pooling
│   ├── credential_manager.py      # Encrypted credential storage
│   └── file_operations.py         # Secure file operations
│
├── security/                      # Security components
│   ├── policy_manager.py          # Security policy management ✅
│   ├── authorization.py           # RBAC and permissions
│   ├── input_validator.py         # Input validation
│   ├── command_validator.py       # Command risk assessment
│   ├── audit_logger.py            # Audit logging
│   └── rate_limiter.py            # Rate limiting
│
├── mcp_server/                    # MCP server implementation
│   ├── server.py                  # FastMCP server setup
│   ├── tools/                     # MCP tool implementations
│   │   ├── base.py                # Base tool class
│   │   ├── command_tools.py       # Command execution tools
│   │   ├── file_tools.py          # File operation tools
│   │   ├── system_tools.py        # System info tools
│   │   └── session_tools.py       # Session management tools
│   └── models/                    # Pydantic models
│       ├── command.py
│       ├── file.py
│       ├── system.py
│       └── session.py
│
├── session/                       # Session management ✅
│   ├── manager.py                 # Session lifecycle
│   ├── state.py                   # Session state tracking
│   └── buffer.py                  # I/O buffer management
│
├── config/                        # Configuration management
│   ├── manager.py                 # Configuration manager
│   ├── loader.py                  # Config loading
│   └── validator.py               # Config validation
│
└── utils/                         # Utility functions
    ├── logging.py                 # Logging setup
    ├── errors.py                  # Error definitions
    └── decorators.py              # Useful decorators
```

---

## Core Components


class SessionState(Enum):
    """Session lifecycle states"""
    CONNECTING = "connecting"
    ACTIVE = "active"
    IDLE = "idle"
    TIMEOUT_WARNING = "timeout_warning"
    CLOSING = "closing"
    CLOSED = "closed"
    ERROR = "error"


@dataclass
class SessionBuffer:
    """
    Buffer for stdin/stdout/stderr streams

    Attributes:
        max_size: Maximum buffer size in bytes (default: 1MB)
        encoding: Text encoding (default: UTF-8)
    """
    stdin: queue.Queue = field(default_factory=queue.Queue)
    stdout: list[bytes] = field(default_factory=list)
    stderr: list[bytes] = field(default_factory=list)
    max_size: int = 1024 * 1024  # 1MB
    encoding: str = 'utf-8'
    _stdout_size: int = 0
    _stderr_size: int = 0

    def write_stdout(self, data: bytes) -> bool:
        """
        Write to stdout buffer with size limit

        Args:
            data: Bytes to write

        Returns:
            True if written, False if buffer full
        """
        if self._stdout_size + len(data) > self.max_size:
            return False
        self.stdout.append(data)
        self._stdout_size += len(data)
        return True

    def write_stderr(self, data: bytes) -> bool:
        """
        Write to stderr buffer with size limit

        Args:
            data: Bytes to write

        Returns:
            True if written, False if buffer full
        """
        if self._stderr_size + len(data) > self.max_size:
            return False
        self.stderr.append(data)
        self._stderr_size += len(data)
        return True

    def get_stdout(self, decode: bool = True) -> str:
        """Get and clear stdout buffer"""
        data = b''.join(self.stdout)
        self.stdout.clear()
        self._stdout_size = 0
        return data.decode(self.encoding, errors='ignore') if decode else data

    def get_stderr(self, decode: bool = True) -> str:
        """Get and clear stderr buffer"""
        data = b''.join(self.stderr)
        self.stderr.clear()
        self._stderr_size = 0
        return data.decode(self.encoding, errors='ignore') if decode else data


@dataclass
class SessionInfo:
    """
    Session metadata and state information

    Attributes:
        session_id: Unique session identifier
        host: Remote host address
        username: SSH username
        port: SSH port
        state: Current session state
        created_at: Session creation timestamp
        last_activity: Last activity timestamp
        timeout_seconds: Session timeout in seconds
        buffer: Session I/O buffers
        metadata: Additional session metadata
    """
    session_id: str
    host: str
    username: str
    port: int
    state: SessionState = SessionState.CONNECTING
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    timeout_seconds: int = 300  # 5 minutes default
    buffer: SessionBuffer = field(default_factory=SessionBuffer)
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def is_active(self) -> bool:
        """Check if session is in active state"""
        return self.state in (SessionState.CONNECTING, SessionState.ACTIVE, SessionState.IDLE)

    @property
    def is_expired(self) -> bool:
        """Check if session has timed out"""
        idle_time = (datetime.now() - self.last_activity).total_seconds()
        return idle_time > self.timeout_seconds

    @property
    def idle_time(self) -> int:
        """Get idle time in seconds"""
        return int((datetime.now() - self.last_activity).total_seconds())


class SessionManager:
    """
    Manages SSH terminal sessions with lifecycle control

    This class provides:
    - Session creation and tracking
    - State management and transitions
    - Timeout handling and cleanup
    - Buffer management for I/O streams
    - Thread-safe operations

    Example:
        >>> manager = SessionManager(timeout_seconds=300)
        >>> session = manager.create_session("192.168.1.1", "user", 22)
        >>> manager.update_activity(session.session_id)
        >>> manager.cleanup_expired_sessions()
    """

    def __init__(
        self,
        timeout_seconds: int = 300,
        max_sessions: int = 10,
        cleanup_interval: int = 60,
        warning_threshold: float = 0.8
    ):
        """
        Initialize Session Manager

        Args:
            timeout_seconds: Default session timeout in seconds
            max_sessions: Maximum number of concurrent sessions
            cleanup_interval: Interval between cleanup runs in seconds
            warning_threshold: Fraction of timeout before warning (0.0-1.0)
        """
        self._sessions: Dict[str, SessionInfo] = {}
        self._timeout_seconds = timeout_seconds
        self._max_sessions = max_sessions
        self._cleanup_interval = cleanup_interval
        self._warning_threshold = warning_threshold
        self._lock = threading.RLock()
        self._cleanup_thread: Optional[threading.Thread] = None
        self._running = False

        # Callbacks for lifecycle events
        self._on_session_create: Optional[Callable[[SessionInfo], None]] = None
        self._on_session_close: Optional[Callable[[SessionInfo], None]] = None
        self._on_session_timeout: Optional[Callable[[SessionInfo], None]] = None

    def start(self):
        """Start the session manager and cleanup thread"""
        with self._lock:
            if self._running:
                return
            self._running = True
            self._cleanup_thread = threading.Thread(
                target=self._cleanup_loop,
                daemon=True,
                name="SessionCleanupThread"
            )
            self._cleanup_thread.start()

    def stop(self):
        """Stop the session manager and cleanup all sessions"""
        with self._lock:
            self._running = False
            # Close all sessions
            for session in list(self._sessions.values()):
                self.close_session(session.session_id)

    def create_session(
        self,
        host: str,
        username: str,
        port: int = 22,
        timeout_seconds: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> SessionInfo:
        """
        Create a new session

        Args:
            host: Remote host address
            username: SSH username
            port: SSH port
            timeout_seconds: Override default timeout
            metadata: Additional session metadata

        Returns:
            SessionInfo object for the new session

        Raises:
            RuntimeError: If max sessions limit reached
        """
        with self._lock:
            if len(self._sessions) >= self._max_sessions:
                # Try to cleanup expired sessions first
                self._cleanup_expired()
                if len(self._sessions) >= self._max_sessions:
                    raise RuntimeError(
                        f"Maximum sessions ({self._max_sessions}) reached"
                    )

            session_id = str(uuid.uuid4())
            session = SessionInfo(
                session_id=session_id,
                host=host,
                username=username,
                port=port,
                timeout_seconds=timeout_seconds or self._timeout_seconds,
                metadata=metadata or {}
            )

            self._sessions[session_id] = session

            # Trigger callback
            if self._on_session_create:
                try:
                    self._on_session_create(session)
                except Exception:
                    pass

            return session

    def get_session(self, session_id: str) -> Optional[SessionInfo]:
        """
        Get session by ID

        Args:
            session_id: Session identifier

        Returns:
            SessionInfo if found, None otherwise
        """
        with self._lock:
            return self._sessions.get(session_id)

    def update_activity(self, session_id: str) -> bool:
        """
        Update session activity timestamp

        Args:
            session_id: Session identifier

        Returns:
            True if updated, False if session not found
        """
        with self._lock:
            session = self._sessions.get(session_id)
            if session and session.is_active:
                session.last_activity = datetime.now()
                if session.state == SessionState.IDLE:
                    session.state = SessionState.ACTIVE
                return True
            return False

    def set_state(self, session_id: str, state: SessionState) -> bool:
        """
        Update session state

        Args:
            session_id: Session identifier
            state: New session state

        Returns:
            True if updated, False if session not found
        """
        with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.state = state
                session.last_activity = datetime.now()
                return True
            return False

    def close_session(self, session_id: str) -> bool:
        """
        Close and cleanup a session

        Args:
            session_id: Session identifier

        Returns:
            True if closed, False if session not found
        """
        with self._lock:
            session = self._sessions.pop(session_id, None)
            if session:
                session.state = SessionState.CLOSED

                # Trigger callback
                if self._on_session_close:
                    try:
                        self._on_session_close(session)
                    except Exception:
                        pass

                return True
            return False

    def list_sessions(
        self,
        state: Optional[SessionState] = None,
        host: Optional[str] = None
    ) -> list[SessionInfo]:
        """
        List sessions with optional filtering

        Args:
            state: Filter by state
            host: Filter by host

        Returns:
            List of matching sessions
        """
        with self._lock:
            sessions = list(self._sessions.values())

            if state:
                sessions = [s for s in sessions if s.state == state]
            if host:
                sessions = [s for s in sessions if s.host == host]

            return sessions

    def cleanup_expired_sessions(self) -> int:
        """
        Manually trigger cleanup of expired sessions

        Returns:
            Number of sessions cleaned up
        """
        with self._lock:
            return self._cleanup_expired()

    def _cleanup_expired(self) -> int:
        """Internal cleanup method (must be called with lock held)"""
        expired_count = 0
        now = datetime.now()

        for session_id, session in list(self._sessions.items()):
            if not session.is_active:
                # Already closed/closing, remove it
                del self._sessions[session_id]
                continue

            idle_time = (now - session.last_activity).total_seconds()

            # Check for timeout
            if idle_time > session.timeout_seconds:
                session.state = SessionState.CLOSED
                del self._sessions[session_id]
                expired_count += 1

                # Trigger callback
                if self._on_session_timeout:
                    try:
                        self._on_session_timeout(session)
                    except Exception:
                        pass

            # Check for warning threshold
            elif idle_time > session.timeout_seconds * self._warning_threshold:
                if session.state != SessionState.TIMEOUT_WARNING:
                    session.state = SessionState.TIMEOUT_WARNING
            elif session.state == SessionState.TIMEOUT_WARNING:
                session.state = SessionState.ACTIVE

            # Mark as idle if inactive for > 30 seconds
            elif idle_time > 30 and session.state == SessionState.ACTIVE:
                session.state = SessionState.IDLE

        return expired_count

    def _cleanup_loop(self):
        """Background cleanup loop"""
        while self._running:
            try:
                time.sleep(self._cleanup_interval)
                with self._lock:
                    self._cleanup_expired()
            except Exception:
                # Continue cleanup loop on errors
                pass

    def set_callbacks(
        self,
        on_create: Optional[Callable[[SessionInfo], None]] = None,
        on_close: Optional[Callable[[SessionInfo], None]] = None,
        on_timeout: Optional[Callable[[SessionInfo], None]] = None
    ):
        """
        Set lifecycle event callbacks

        Args:
            on_create: Called when session is created
            on_close: Called when session is closed
            on_timeout: Called when session times out
        """
        with self._lock:
            self._on_session_create = on_create
            self._on_session_close = on_close
            self._on_session_timeout = on_timeout

    @property
    def session_count(self) -> int:
        """Get current number of active sessions"""
        with self._lock:
            return len(self._sessions)

    @property
    def is_running(self) -> bool:
        """Check if manager is running"""
        return self._running
```

### Integration with SSHManager

```python
"""
Enhanced SSHManager with Session Manager integration
"""

class SSHManager:
    """Enhanced SSH Manager with session tracking"""

    def __init__(self, host: str, username: str, password: str, port: int = 22,
                 session_manager: Optional[SessionManager] = None):
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.client: Optional[paramiko.SSHClient] = None
        self.shell: Optional[paramiko.Channel] = None
        self.session_manager = session_manager
        self.session_info: Optional[SessionInfo] = None

    def connect(self, timeout: int = 30) -> Tuple[bool, str]:
        """Establish SSH connection with session tracking"""
        try:
            # Create session if manager available
            if self.session_manager:
                self.session_info = self.session_manager.create_session(
                    self.host, self.username, self.port
                )
                self.session_manager.set_state(
                    self.session_info.session_id,
                    SessionState.CONNECTING
                )

            self.client = paramiko.SSHClient()
            self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
            self.client.connect(
                hostname=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                timeout=timeout
            )

            # Update session state
            if self.session_manager and self.session_info:
                self.session_manager.set_state(
                    self.session_info.session_id,
                    SessionState.ACTIVE
                )

            return True, f"Connected to {self.host}"
        except Exception as e:
            if self.session_manager and self.session_info:
                self.session_manager.set_state(
                    self.session_info.session_id,
                    SessionState.ERROR
                )
            return False, str(e)

    def execute_command(self, command: str, timeout: int = 120) -> Tuple[int, str, str]:
        """Execute command with activity tracking"""
        if self.session_manager and self.session_info:
            self.session_manager.update_activity(self.session_info.session_id)

        # ... existing implementation ...

    def close(self):
        """Close connection and cleanup session"""
        if self.session_manager and self.session_info:
            self.session_manager.close_session(self.session_info.session_id)

        # ... existing cleanup code ...
```

---

## 2. Policy/Security Layer

### Purpose

The Policy Layer provides security controls for SSH operations, including host whitelisting, command filtering, approval workflows, and audit logging.

### Key Features

- **Host Whitelisting**: Control which hosts can be accessed
- **Command Filtering**: Block dangerous commands
- **Approval Workflow**: Require approval for sensitive operations
- **Audit Logging**: Track all operations for compliance
- **Role-Based Access**: Different permissions per user/role

### Class Specification

```python
"""
policy_layer.py

Security and Policy Layer for SSH MCP Server
Provides access control, command filtering, and audit logging
"""

import re
import json
import hashlib
from typing import Optional, Dict, List, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path


class RiskLevel(Enum):
    """Risk level for operations"""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(Enum):
    """Approval status for operations"""
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    CANCELLED = "cancelled"


@dataclass
class SecurityPolicy:
    """
    Security policy configuration

    Attributes:
        name: Policy name
        description: Policy description
        host_whitelist: Allowed host patterns
        command_blacklist: Blocked command patterns
        command_restriction_level: Strictness level (1-5)
        require_approval_for: Commands requiring approval
        max_execution_time: Maximum command execution time (seconds)
        allow_file_operations: Allow file upload/download
        allow_system_commands: Allow system-level commands
    """
    name: str
    description: str = ""
    host_whitelist: List[str] = field(default_factory=list)
    command_blacklist: List[str] = field(default_factory=list)
    command_restriction_level: int = 3  # 1-5 scale
    require_approval_for: List[str] = field(default_factory=list)
    max_execution_time: int = 300
    allow_file_operations: bool = True
    allow_system_commands: bool = False
    audit_log_path: Optional[str] = None


@dataclass
class AuditLogEntry:
    """
    Audit log entry for security events

    Attributes:
        timestamp: Event timestamp
        event_type: Type of event
        user: Username
        host: Target host
        command: Command executed
        risk_level: Risk level
        approval_status: Approval status if applicable
        result: Execution result
        metadata: Additional metadata
    """
    timestamp: datetime
    event_type: str
    user: str
    host: str
    command: str
    risk_level: RiskLevel
    approval_status: Optional[ApprovalStatus] = None
    result: str = ""
    exit_code: Optional[int] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization"""
        return {
            'timestamp': self.timestamp.isoformat(),
            'event_type': self.event_type,
            'user': self.user,
            'host': self.host,
            'command': self.command,
            'risk_level': self.risk_level.value,
            'approval_status': self.approval_status.value if self.approval_status else None,
            'result': self.result,
            'exit_code': self.exit_code,
            'metadata': self.metadata
        }


@dataclass
class ApprovalRequest:
    """
    Approval request for sensitive operations

    Attributes:
        request_id: Unique request identifier
        user: User requesting approval
        host: Target host
        command: Command requiring approval
        risk_level: Assessed risk level
        created_at: Request creation time
        expires_at: Request expiration time
        status: Current approval status
        approver: Username of approver
        reason: Reason for approval/denial
    """
    request_id: str
    user: str
    host: str
    command: str
    risk_level: RiskLevel
    created_at: datetime
    expires_at: datetime
    status: ApprovalStatus = ApprovalStatus.PENDING
    approver: Optional[str] = None
    reason: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class SecurityPolicyManager:
    """
    Manages security policies and access control

    This class provides:
    - Host whitelisting/blacklisting
    - Command filtering and risk assessment
    - Approval workflow management
    - Comprehensive audit logging
    - Policy enforcement

    Example:
        >>> manager = SecurityPolicyManager()
        >>> manager.load_policy("default")
        >>> check = manager.check_command_allowed("user", "host", "rm -rf /")
        >>> if not check.allowed:
        ...     print(f"Blocked: {check.reason}")
    """

    # Default dangerous command patterns
    DEFAULT_DANGEROUS_PATTERNS = [
        r'\brm\s+-rf?\s+[\/\*]',  # rm -rf / or rm -rf *
        r'\bdd\s+if=[/dev].*of=[/dev]',  # dd to device
        r'\bmkfs\.',  # Format filesystem
        r'\bchmod\s+000\s+',  # Remove all permissions
        r'\bchown\s+-R\s+.*\s+\/',  # Recursive chown on root
        r':\(\)\{\s*:\|:&\s*\}\;:',  # Fork bomb
        r'\bsudo\s+(rm|dd|mkfs|chmod|chown)',  # Dangerous sudo commands
        r'\b>\s*\/dev\/[a-z]+\b',  # Direct write to device
        r'\bcurl\s+.*\|\s*bash',  # Pipe from curl to bash
        r'\bwget\s+.*\|\s*sh',  # Pipe from wget to sh
    ]

    def __init__(
        self,
        policy_path: Optional[str] = None,
        audit_log_path: Optional[str] = None,
        approval_timeout: int = 300
    ):
        """
        Initialize Security Policy Manager

        Args:
            policy_path: Path to policy configuration file
            audit_log_path: Path to audit log file
            approval_timeout: Default approval request timeout in seconds
        """
        self.policy_path = policy_path
        self.current_policy: Optional[SecurityPolicy] = None
        self._audit_log_path = audit_log_path
        self._approval_timeout = approval_timeout
        self._pending_approvals: Dict[str, ApprovalRequest] = {}

        # Compile regex patterns for performance
        self._blacklist_patterns: List[re.Pattern] = []
        self._approval_patterns: List[re.Pattern] = []

        # Load default policy
        self._load_default_policy()

    def _load_default_policy(self):
        """Load default security policy"""
        self.current_policy = SecurityPolicy(
            name="default",
            description="Default security policy",
            host_whitelist=[],  # Empty means allow all
            command_blacklist=self.DEFAULT_DANGEROUS_PATTERNS.copy(),
            command_restriction_level=3,
            require_approval_for=[
                r'\bsudo\b',
                r'\bsu\b',
                r'\breboot\b',
                r'\bshutdown\b',
                r'\bsystemctl\s+(stop|restart|disable)',
            ],
            max_execution_time=300,
            allow_file_operations=True,
            allow_system_commands=False
        )
        self._compile_patterns()

    def _compile_patterns(self):
        """Compile regex patterns from current policy"""
        if not self.current_policy:
            return

        self._blacklist_patterns = [
            re.compile(pattern)
            for pattern in self.current_policy.command_blacklist
        ]

        self._approval_patterns = [
            re.compile(pattern)
            for pattern in self.current_policy.require_approval_for
        ]

    def load_policy(self, policy_name: str) -> bool:
        """
        Load a named policy from file

        Args:
            policy_name: Name of policy to load

        Returns:
            True if loaded successfully
        """
        if not self.policy_path:
            return False

        policy_file = Path(self.policy_path) / f"{policy_name}.yaml"
        if not policy_file.exists():
            return False

        # Implementation would load YAML policy file
        # For now, return False
        return False

    def check_host_allowed(self, host: str) -> tuple[bool, Optional[str]]:
        """
        Check if host is in whitelist

        Args:
            host: Host address to check

        Returns:
            Tuple of (allowed, reason)
        """
        if not self.current_policy:
            return True, None

        # Empty whitelist means allow all
        if not self.current_policy.host_whitelist:
            return True, None

        # Check if host matches any whitelist pattern
        for pattern in self.current_policy.host_whitelist:
            if re.match(pattern, host):
                return True, None

        return False, f"Host '{host}' not in whitelist"

    def assess_risk(self, command: str) -> RiskLevel:
        """
        Assess risk level of a command

        Args:
            command: Command to assess

        Returns:
            RiskLevel enum value
        """
        command_lower = command.lower()

        # Check against blacklist patterns
        for pattern in self._blacklist_patterns:
            if pattern.search(command):
                return RiskLevel.CRITICAL

        # Check for sudo/su
        if re.search(r'\bsudo|\bsu\b', command_lower):
            return RiskLevel.HIGH

        # Check for system modification
        if re.search(r'\b(rm|chmod|chown|mv|cp)\s+', command_lower):
            return RiskLevel.MEDIUM

        # Check for network operations
        if re.search(r'\b(curl|wget|nc|netcat)\b', command_lower):
            return RiskLevel.MEDIUM

        # Check for file operations
        if re.search(r'\b(cat|less|tail|head|grep)\b', command_lower):
            return RiskLevel.LOW

        # Default to safe
        return RiskLevel.SAFE

    def check_command_allowed(
        self,
        user: str,
        host: str,
        command: str
    ) -> 'PolicyCheckResult':
        """
        Check if command is allowed by policy

        Args:
            user: Username executing command
            host: Target host
            command: Command to check

        Returns:
            PolicyCheckResult with decision
        """
        # Check host whitelist
        host_allowed, host_reason = self.check_host_allowed(host)
        if not host_allowed:
            return PolicyCheckResult(
                allowed=False,
                reason=host_reason,
                risk_level=RiskLevel.HIGH,
                requires_approval=False
            )

        # Assess risk
        risk = self.assess_risk(command)

        # Check blacklist
        for pattern in self._blacklist_patterns:
            if pattern.search(command):
                self._log_audit_entry(
                    user=user,
                    host=host,
                    command=command,
                    risk_level=risk,
                    event_type="command_blocked",
                    result=f"Matched blacklist pattern: {pattern.pattern}"
                )
                return PolicyCheckResult(
                    allowed=False,
                    reason=f"Command matches dangerous pattern: {pattern.pattern}",
                    risk_level=risk,
                    requires_approval=False
                )

        # Check if approval required
        for pattern in self._approval_patterns:
            if pattern.search(command):
                return PolicyCheckResult(
                    allowed=False,
                    reason="Command requires approval",
                    risk_level=risk,
                    requires_approval=True
                )

        # Check system commands
        if not self.current_policy.allow_system_commands:
            if re.search(r'\b(systemctl|service|init)\b', command.lower()):
                return PolicyCheckResult(
                    allowed=False,
                    reason="System commands are not allowed",
                    risk_level=risk,
                    requires_approval=False
                )

        return PolicyCheckResult(
            allowed=True,
            reason=None,
            risk_level=risk,
            requires_approval=False
        )

    def request_approval(
        self,
        user: str,
        host: str,
        command: str,
        risk_level: RiskLevel,
        metadata: Optional[Dict[str, Any]] = None
    ) -> ApprovalRequest:
        """
        Create approval request for command

        Args:
            user: User requesting approval
            host: Target host
            command: Command to approve
            risk_level: Assessed risk level
            metadata: Additional metadata

        Returns:
            ApprovalRequest object
        """
        import uuid

        request = ApprovalRequest(
            request_id=str(uuid.uuid4()),
            user=user,
            host=host,
            command=command,
            risk_level=risk_level,
            created_at=datetime.now(),
            expires_at=datetime.now() +
                     timedelta(seconds=self._approval_timeout),
            metadata=metadata or {}
        )

        self._pending_approvals[request.request_id] = request

        self._log_audit_entry(
            user=user,
            host=host,
            command=command,
            risk_level=risk_level,
            event_type="approval_requested",
            result=f"Approval request {request.request_id} created"
        )

        return request

    def approve_command(
        self,
        request_id: str,
        approver: str,
        approved: bool,
        reason: Optional[str] = None
    ) -> bool:
        """
        Process approval decision

        Args:
            request_id: Approval request ID
            approver: Username of approver
            approved: Whether to approve
            reason: Reason for decision

        Returns:
            True if request was found and processed
        """
        request = self._pending_approvals.get(request_id)
        if not request:
            return False

        request.approver = approver
        request.status = ApprovalStatus.APPROVED if approved else ApprovalStatus.DENIED
        request.reason = reason

        self._log_audit_entry(
            user=request.user,
            host=request.host,
            command=request.command,
            risk_level=request.risk_level,
            event_type="approval_" + ("granted" if approved else "denied"),
            result=reason or f"Approved by {approver}" if approved else f"Denied by {approver}"
        )

        # Remove from pending
        if not approved:
            del self._pending_approvals[request_id]

        return True

    def _log_audit_entry(
        self,
        user: str,
        host: str,
        command: str,
        risk_level: RiskLevel,
        event_type: str,
        result: str,
        exit_code: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """Log entry to audit log"""
        entry = AuditLogEntry(
            timestamp=datetime.now(),
            event_type=event_type,
            user=user,
            host=host,
            command=command,
            risk_level=risk_level,
            result=result,
            exit_code=exit_code,
            metadata=metadata or {}
        )

        # Write to file if configured
        if self._audit_log_path:
            try:
                log_file = Path(self._audit_log_path)
                log_file.parent.mkdir(parents=True, exist_ok=True)

                with open(log_file, 'a') as f:
                    f.write(json.dumps(entry.to_dict()) + '\n')
            except Exception:
                pass  # Silently fail on logging errors

    def get_audit_logs(
        self,
        user: Optional[str] = None,
        host: Optional[str] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 100
    ) -> List[AuditLogEntry]:
        """
        Retrieve audit logs with filtering

        Args:
            user: Filter by user
            host: Filter by host
            start_time: Filter by start time
            end_time: Filter by end time
            limit: Maximum number of entries to return

        Returns:
            List of audit log entries
        """
        if not self._audit_log_path:
            return []

        entries = []
        log_file = Path(self._audit_log_path)

        if not log_file.exists():
            return []

        try:
            with open(log_file, 'r') as f:
                for line in f:
                    try:
                        data = json.loads(line.strip())
                        entry = AuditLogEntry(
                            timestamp=datetime.fromisoformat(data['timestamp']),
                            event_type=data['event_type'],
                            user=data['user'],
                            host=data['host'],
                            command=data['command'],
                            risk_level=RiskLevel(data['risk_level']),
                            approval_status=ApprovalStatus(data['approval_status'])
                                          if data.get('approval_status') else None,
                            result=data.get('result', ''),
                            exit_code=data.get('exit_code'),
                            metadata=data.get('metadata', {})
                        )

                        # Apply filters
                        if user and entry.user != user:
                            continue
                        if host and entry.host != host:
                            continue
                        if start_time and entry.timestamp < start_time:
                            continue
                        if end_time and entry.timestamp > end_time:
                            continue

                        entries.append(entry)

                        if len(entries) >= limit:
                            break

                    except (json.JSONDecodeError, KeyError, ValueError):
                        continue

        except Exception:
            pass

        return entries


@dataclass
class PolicyCheckResult:
    """
    Result of policy check

    Attributes:
        allowed: Whether operation is allowed
        reason: Reason if not allowed
        risk_level: Assessed risk level
        requires_approval: Whether approval is required
    """
    allowed: bool
    reason: Optional[str]
    risk_level: RiskLevel
    requires_approval: bool = False
```

### Integration with MCP Server

```python
"""
Integration example with ssh_mcp_server.py
"""

# Initialize policy manager
policy_manager = SecurityPolicyManager(
    audit_log_path="~/.ssh-remote/audit.log"
)

@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None,
                password: str = None) -> CommandResult:
    """Execute a command on remote SSH server"""

    # Get connection info
    ssh = get_ssh_connection(username, host, password)

    # Policy check
    policy_check = policy_manager.check_command_allowed(
        user=username,
        host=ssh.host,
        command=command
    )

    if not policy_check.allowed:
        if policy_check.requires_approval:
            # Create approval request
            request = policy_manager.request_approval(
                user=username,
                host=ssh.host,
                command=command,
                risk_level=policy_check.risk_level
            )
            return CommandResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Approval required. Request ID: {request.request_id}"
            )
        else:
            # Blocked by policy
            return CommandResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Command blocked by policy: {policy_check.reason}"
            )

    try:
        success, message = ssh.connect()
        if not success:
            return CommandResult(
                success=False,
                exit_code=-1,
                stdout="",
                stderr=f"Connection failed: {message}"
            )

        exit_code, stdout, stderr = ssh.execute_command(command)

        # Log to audit
        policy_manager._log_audit_entry(
            user=username,
            host=ssh.host,
            command=command,
            risk_level=policy_check.risk_level,
            event_type="command_executed",
            result=f"Exit code: {exit_code}",
            exit_code=exit_code
        )

        return CommandResult(
            success=exit_code == 0,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr
        )
    finally:
        ssh.close()
```

---

## 3. Interactive Shell Support

### Purpose

Interactive Shell Support provides true terminal emulation with PTY allocation, proper stdin/stdout/stderr handling, and terminal size management for interactive SSH sessions.

### Key Features

- **PTY Allocation**: Pseudo-terminal for proper terminal emulation
- **Stream Handling**: Proper stdin/stdout/stderr streaming
- **Terminal Size Management**: Dynamic terminal resizing
- **UTF-8 Support**: Proper encoding handling
- **Signal Handling**: SIGINT, SIGTERM, etc.

### Class Specification

```python
"""
interactive_shell.py

Interactive Shell Support for SSH MCP Server
Provides PTY allocation and streaming I/O for interactive sessions
"""

import asyncio
import enum
import struct
import fcntl
import termios
import signal
import select
from typing import Optional, Callable, Tuple, Dict, Any
from dataclasses import dataclass
import threading


class TerminalSize(enum.Enum):
    """Standard terminal sizes"""
    DEFAULT = (80, 24)
    LARGE = (132, 43)
    WIDE = (200, 50)
    TALL = (80, 50)


@dataclass
class TerminalConfig:
    """
    Terminal configuration

    Attributes:
        rows: Number of rows
        cols: Number of columns
        encoding: Character encoding
        echo: Enable local echo
        newline_mode: Newline handling mode
    """
    rows: int = 24
    cols: int = 80
    encoding: str = 'utf-8'
    echo: bool = True
    newline_mode: str = 'lf'  # 'lf' or 'crlf'


class PTYAllocator:
    """
    Pseudo-terminal allocator for interactive sessions

    This class manages PTY allocation and configuration for proper
    terminal emulation in SSH sessions.

    Example:
        >>> allocator = PTYAllocator()
        >>> pty_master, pty_slave = allocator.allocate()
        >>> allocator.set_terminal_size(pty_master, 80, 24)
    """

    @staticmethod
    def allocate() -> Tuple[int, int]:
        """
        Allocate a new pseudo-terminal pair

        Returns:
            Tuple of (master_fd, slave_fd)

        Raises:
            OSError: If PTY allocation fails
        """
        try:
            # Try openpty first (Unix-like systems)
            import pty
            master_fd, slave_fd = pty.fork()
            return master_fd, slave_fd
        except (ImportError, AttributeError):
            # Fallback for systems without pty module
            raise OSError("PTY allocation not supported on this platform")

    @staticmethod
    def set_terminal_size(fd: int, rows: int, cols: int) -> bool:
        """
        Set terminal window size

        Args:
            fd: File descriptor
            rows: Number of rows
            cols: Number of columns

        Returns:
            True if successful
        """
        try:
            # Use TIOCSWINSZ ioctl to set terminal size
            import fcntl
            import termios

            # Pack rows and cols into struct
            winsize = struct.pack("HHHH", rows, cols, 0, 0)

            # Call ioctl
            fcntl.ioctl(fd, termios.TIOCSWINSZ, winsize)
            return True
        except (ImportError, OSError):
            return False

    @staticmethod
    def get_terminal_size(fd: int) -> Tuple[int, int]:
        """
        Get terminal window size

        Args:
            fd: File descriptor

        Returns:
            Tuple of (rows, cols)
        """
        try:
            import fcntl
            import termios

            # Call TIOCGWINSZ ioctl
            winsize = fcntl.ioctl(fd, termios.TIOCGWINSZ, b'\x00' * 8)

            # Unpack struct
            rows, cols, _, _ = struct.unpack("HHHH", winsize)
            return rows, cols
        except (ImportError, OSError):
            return 24, 80  # Default size


class InteractiveShell:
    """
    Interactive SSH shell with PTY support

    This class provides:
    - True terminal emulation with PTY
    - Proper I/O streaming
    - Terminal size management
    - Signal handling
    - Encoding management

    Example:
        >>> shell = InteractiveShell(ssh_client)
        >>> shell.start()
        >>> shell.write("ls -la\n")
        >>> output = shell.read()
        >>> shell.close()
    """

    def __init__(
        self,
        ssh_client,
        config: Optional[TerminalConfig] = None,
        on_output: Optional[Callable[[str], None]] = None,
        on_error: Optional[Callable[[str], None]] = None
    ):
        """
        Initialize interactive shell

        Args:
            ssh_client: Paramiko SSHClient instance
            config: Terminal configuration
            on_output: Callback for stdout output
            on_error: Callback for stderr output
        """
        self.ssh_client = ssh_client
        self.config = config or TerminalConfig()
        self.on_output = on_output
        self.on_error = on_error

        self.channel: Optional[paramiko.Channel] = None
        self._running = False
        self._read_thread: Optional[threading.Thread] = None
        self._output_buffer: list[str] = []
        self._error_buffer: list[str] = []

    def start(self, term: str = 'xterm-256color') -> bool:
        """
        Start interactive shell session

        Args:
            term: Terminal type to emulate

        Returns:
            True if started successfully
        """
        try:
            # Invoke shell with PTY
            self.channel = self.ssh_client.invoke_shell()

            # Set terminal size
            self.resize(self.config.rows, self.config.cols)

            # Set terminal type
            self.channel.send(f"export TERM={term}\n")

            self._running = True

            # Start read thread
            self._read_thread = threading.Thread(
                target=self._read_loop,
                daemon=True,
                name="ShellReadThread"
            )
            self._read_thread.start()

            return True
        except Exception as e:
            return False

    def resize(self, rows: int, cols: int) -> bool:
        """
        Resize terminal window

        Args:
            rows: Number of rows
            cols: Number of columns

        Returns:
            True if resized successfully
        """
        if not self.channel:
            return False

        try:
            self.channel.resize_pty(width=cols, height=rows)
            self.config.rows = rows
            self.config.cols = cols
            return True
        except Exception:
            return False

    def write(self, data: str) -> int:
        """
        Write data to shell stdin

        Args:
            data: String to write

        Returns:
            Number of bytes written
        """
        if not self.channel or not self._running:
            return 0

        try:
            encoded = data.encode(self.config.encoding)
            self.channel.send(encoded)
            return len(encoded)
        except Exception:
            return 0

    def read(self, timeout: float = 0.1) -> str:
        """
        Read pending output from buffer

        Args:
            timeout: Read timeout in seconds

        Returns:
            Output string
        """
        output = ''.join(self._output_buffer)
        self._output_buffer.clear()
        return output

    def read_error(self) -> str:
        """
        Read pending error output from buffer

        Returns:
            Error output string
        """
        output = ''.join(self._error_buffer)
        self._error_buffer.clear()
        return output

    def send_signal(self, sig: int) -> bool:
        """
        Send signal to remote process

        Args:
            sig: Signal number (e.g., signal.SIGINT)

        Returns:
            True if sent successfully
        """
        if not self.channel or not self._running:
            return False

        try:
            # Convert signal to character
            if sig == signal.SIGINT:
                self.channel.send(b'\x03')  # Ctrl+C
            elif sig == signal.SIGEOF:
                self.channel.send(b'\x04')  # Ctrl+D
            elif sig == signal.SIGQUIT:
                self.channel.send(b'\x1c')  # Ctrl+\
            elif sig == signal.SIGTSTP:
                self.channel.send(b'\x1a')  # Ctrl+Z
            else:
                return False

            return True
        except Exception:
            return False

    def close(self):
        """Close shell session"""
        self._running = False

        if self._read_thread:
            self._read_thread.join(timeout=1.0)

        if self.channel:
            self.channel.close()
            self.channel = None

    def _read_loop(self):
        """Background thread to read output"""
        while self._running and self.channel:
            try:
                # Check if data is available
                if self.channel.recv_ready():
                    data = self.channel.recv(4096)
                    if data:
                        output = data.decode(self.config.encoding, errors='ignore')
                        self._output_buffer.append(output)

                        if self.on_output:
                            self.on_output(output)

                # Check for stderr
                if self.channel.recv_stderr_ready():
                    data = self.channel.recv_stderr(4096)
                    if data:
                        error = data.decode(self.config.encoding, errors='ignore')
                        self._error_buffer.append(error)

                        if self.on_error:
                            self.on_error(error)

                # Small sleep to prevent busy waiting
                import time
                time.sleep(0.01)

            except Exception:
                break

    @property
    def is_active(self) -> bool:
        """Check if shell is active"""
        return self._running and self.channel is not None


class StreamProcessor:
    """
    Process stdin/stdout/stderr streams for interactive sessions

    This class handles:
    - Stream multiplexing
    - Encoding/decoding
    - Buffer management
    - Flow control
    """

    def __init__(self, encoding: str = 'utf-8', buffer_size: int = 65536):
        """
        Initialize stream processor

        Args:
            encoding: Character encoding
            buffer_size: Buffer size in bytes
        """
        self.encoding = encoding
        self.buffer_size = buffer_size
        self._stdin_buffer = bytearray()
        self._stdout_buffer = bytearray()
        self._stderr_buffer = bytearray()

    def write_stdin(self, data: str) -> int:
        """Write to stdin buffer"""
        encoded = data.encode(self.encoding)
        self._stdin_buffer.extend(encoded)
        return len(encoded)

    def read_stdin(self, size: Optional[int] = None) -> bytes:
        """Read from stdin buffer"""
        if size is None:
            data = bytes(self._stdin_buffer)
            self._stdin_buffer.clear()
            return data
        else:
            data = bytes(self._stdin_buffer[:size])
            del self._stdin_buffer[:size]
            return data

    def write_stdout(self, data: bytes) -> int:
        """Write to stdout buffer"""
        self._stdout_buffer.extend(data)
        return len(data)

    def read_stdout(self, decode: bool = True) -> str:
        """Read and decode stdout buffer"""
        data = bytes(self._stdout_buffer)
        self._stdout_buffer.clear()
        return data.decode(self.encoding, errors='ignore') if decode else data

    def write_stderr(self, data: bytes) -> int:
        """Write to stderr buffer"""
        self._stderr_buffer.extend(data)
        return len(data)

    def read_stderr(self, decode: bool = True) -> str:
        """Read and decode stderr buffer"""
        data = bytes(self._stderr_buffer)
        self._stderr_buffer.clear()
        return data.decode(self.encoding, errors='ignore') if decode else data

    def has_stdout_data(self) -> bool:
        """Check if stdout has data"""
        return len(self._stdout_buffer) > 0

    def has_stderr_data(self) -> bool:
        """Check if stderr has data"""
        return len(self._stderr_buffer) > 0

    def clear(self):
        """Clear all buffers"""
        self._stdin_buffer.clear()
        self._stdout_buffer.clear()
        self._stderr_buffer.clear()
```

---

## 4. Integration Architecture

### Component Interaction Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         MCP Server Layer                            │
│                      (ssh_mcp_server.py)                            │
├─────────────────────────────────────────────────────────────────────┤
│  @mcp.tool() Decorators │ FastMCP Framework │ Pydantic Models       │
│  - ssh_execute           │ - stdio transport │ - CommandResult       │
│  - ssh_shell             │ - Tool registration│ - ShellResult        │
│  - ssh_interactive       │ - Error handling  │ - SessionInfo         │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Security Policy Layer                          │
│                      (policy_layer.py)                              │
├─────────────────────────────────────────────────────────────────────┤
│  SecurityPolicyManager │ Risk Assessment │ Approval Workflow        │
│  - check_host_allowed   │ - assess_risk() │ - request_approval()    │
│  - check_command()      │ - blacklist     │ - approve_command()     │
│  - audit_logging        │ - whitelist     │ - get_audit_logs()      │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Session Manager Layer                          │
│                      (session_manager.py)                           │
├─────────────────────────────────────────────────────────────────────┤
│  SessionManager         │ Session Tracking │ State Management       │
│  - create_session()      │ - session_id    │ - SessionState         │
│  - update_activity()     │ - timeout       │ - SessionBuffer        │
│  - cleanup_expired()     │ - callbacks     │ - lifecycle events     │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                   Interactive Shell Layer                          │
│                   (interactive_shell.py)                            │
├─────────────────────────────────────────────────────────────────────┤
│  InteractiveShell       │ PTY Allocator   │ Stream Processor        │
│  - start()               │ - allocate()    │ - stdin/stdout/stderr   │
│  - write()               │ - resize()      │ - encoding handling     │
│  - read()                │ - terminal size │ - flow control          │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      SSH Manager Layer                              │
│                      (ssh_manager.py)                               │
├─────────────────────────────────────────────────────────────────────┤
│  SSHManager             │ Paramiko Wrapper │ Connection Pool        │
│  - connect()             │ - exec_command()│ - context manager      │
│  - execute_command()     │ - file transfer │ - error handling       │
│  - get_shell()           │ - sftp/scp      │ - timeout management   │
└─────────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Configuration Layer                            │
│                      (config.py)                                    │
├─────────────────────────────────────────────────────────────────────┤
│  ConfigManager          │ YAML Storage    │ Policy Storage          │
│  - add_host()            │ - load/save()   │ - credentials mgmt      │
│  - get_host()            │ - validation    │ - policy definitions    │
│  - list_hosts()          │ - auto-create   │ - audit log config      │
└─────────────────────────────────────────────────────────────────────┘
```

### Data Flow Example

```python
# User command execution flow

1. MCP Tool receives request
   └─> ssh_execute(username="user", command="ls -la")

2. Policy Layer validates
   └─> policy_manager.check_command_allowed()
       ├─> Check host whitelist
       ├─> Assess command risk
       ├─> Check blacklist patterns
       └─> Return: PolicyCheckResult(allowed=True)

3. Session Manager tracks
   └─> session_manager.create_session()
       ├─> Generate session_id
       ├─> Initialize SessionBuffer
       └─> Return: SessionInfo(session_id="abc123")

4. SSH Manager connects
   └─> ssh_manager.connect()
       ├─> Establish SSH connection
       ├─> Update session state
       └─> Return: (True, "Connected")

5. Command executed
   └─> ssh_manager.execute_command("ls -la")
       ├─> Update session activity
       ├─> Execute command via Paramiko
       └─> Return: (0, "file1.txt\nfile2.txt", "")

6. Policy Layer logs
   └─> policy_manager._log_audit_entry()
       ├─> Create AuditLogEntry
       └─> Write to audit log

7. Session Manager updates
   └─> session_manager.update_activity()
       └─> Update last_activity timestamp

8. Result returned
   └─> CommandResult(
           success=True,
           exit_code=0,
           stdout="file1.txt\nfile2.txt",
           stderr=""
       )
```

---

## 5. Data Models

### Pydantic Models for MCP Integration

```python
"""
Enhanced data models for SSH MCP Server
"""

from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class SessionState(str, Enum):
    """Session states for Pydantic model"""
    CONNECTING = "connecting"
    ACTIVE = "active"
    IDLE = "idle"
    TIMEOUT_WARNING = "timeout_warning"
    CLOSING = "closing"
    CLOSED = "closed"
    ERROR = "error"


class RiskLevel(str, Enum):
    """Risk levels for security assessment"""
    SAFE = "safe"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ApprovalStatus(str, Enum):
    """Approval status for operations"""
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    CANCELLED = "cancelled"


class SessionResult(BaseModel):
    """Result of session creation"""
    success: bool = Field(description="Whether session was created")
    session_id: str = Field(description="Unique session identifier")
    state: SessionState = Field(description="Current session state")
    created_at: datetime = Field(description="Session creation timestamp")
    timeout_seconds: int = Field(description="Session timeout in seconds")
    message: str = Field(description="Additional information")


class ShellResult(BaseModel):
    """Result of shell operation"""
    success: bool = Field(description="Whether operation succeeded")
    session_id: str = Field(description="Session identifier")
    output: str = Field(description="Command output")
    error: str = Field(description="Error output if any")
    exit_code: Optional[int] = Field(description="Process exit code")
    has_more_data: bool = Field(description="Whether more data is available")


class PolicyCheckResultModel(BaseModel):
    """Result of policy check"""
    allowed: bool = Field(description="Whether operation is allowed")
    reason: Optional[str] = Field(description="Reason if not allowed")
    risk_level: RiskLevel = Field(description="Assessed risk level")
    requires_approval: bool = Field(description="Whether approval is required")
    approval_request_id: Optional[str] = Field(
        description="Approval request ID if needed"
    )


class AuditLogEntryModel(BaseModel):
    """Audit log entry"""
    timestamp: datetime = Field(description="Event timestamp")
    event_type: str = Field(description="Type of event")
    user: str = Field(description="Username")
    host: str = Field(description="Target host")
    command: str = Field(description="Command executed")
    risk_level: RiskLevel = Field(description="Risk level")
    approval_status: Optional[ApprovalStatus] = Field(
        description="Approval status if applicable"
    )
    result: str = Field(description="Operation result")
    exit_code: Optional[int] = Field(description="Exit code")
    metadata: Dict[str, Any] = Field(default_factory=dict,
                                     description="Additional metadata")


class ApprovalRequestModel(BaseModel):
    """Approval request for sensitive operations"""
    request_id: str = Field(description="Unique request identifier")
    user: str = Field(description="User requesting approval")
    host: str = Field(description="Target host")
    command: str = Field(description="Command requiring approval")
    risk_level: RiskLevel = Field(description="Assessed risk level")
    created_at: datetime = Field(description="Request creation time")
    expires_at: datetime = Field(description="Request expiration time")
    status: ApprovalStatus = Field(description="Current approval status")
    approver: Optional[str] = Field(description="Username of approver")
    reason: Optional[str] = Field(description="Reason for decision")


class TerminalSize(BaseModel):
    """Terminal dimensions"""
    rows: int = Field(description="Number of rows", ge=1, le=200)
    cols: int = Field(description="Number of columns", ge=1, le=500)


class InteractiveShellResult(BaseModel):
    """Result of interactive shell operation"""
    success: bool = Field(description="Whether operation succeeded")
    session_id: str = Field(description="Session identifier")
    output: str = Field(description="Shell output")
    error: str = Field(description="Error output")
    terminal_size: TerminalSize = Field(description="Current terminal size")
    is_active: bool = Field(description="Whether shell is still active")
```

---

## Implementation Roadmap

### Phase 1: Session Manager (Priority: High)
- [ ] Implement SessionManager class
- [ ] Add session lifecycle management
- [ ] Implement timeout handling
- [ ] Create session cleanup thread
- [ ] Add unit tests
- [ ] Integration with SSHManager

### Phase 2: Security Policy Layer (Priority: High)
- [ ] Implement SecurityPolicyManager
- [ ] Add command filtering
- [ ] Implement risk assessment
- [ ] Add audit logging
- [ ] Create approval workflow
- [ ] Add policy tests

### Phase 3: Interactive Shell (Priority: Medium)
- [ ] Implement PTY allocator
- [ ] Create InteractiveShell class
- [ ] Add stream processor
- [ ] Implement terminal resizing
- [ ] Add signal handling
- [ ] Create shell tests

### Phase 4: Integration (Priority: High)
- [ ] Update MCP server with new components
- [ ] Add new MCP tools
- [ ] Update documentation
- [ ] Add integration tests
- [ ] Performance testing

---

## Security Considerations

1. **Credential Storage**: Passwords stored in plain text in config.yaml - should use encrypted storage
2. **Audit Logging**: Ensure audit logs are append-only and tamper-evident
3. **Session Isolation**: Ensure sessions are properly isolated per user/host
4. **Resource Limits**: Implement limits on sessions, buffer sizes, and execution times
5. **Input Validation**: Validate all user inputs to prevent injection attacks

---

## Performance Considerations

1. **Session Cleanup**: Background thread for cleanup to prevent blocking
2. **Buffer Management**: Size limits to prevent memory exhaustion
3. **Connection Pooling**: Reuse connections when possible
4. **Async Operations**: Consider async for better concurrency
5. **Caching**: Cache policy checks and host validations

---

## Testing Strategy

1. **Unit Tests**: Test each component in isolation
2. **Integration Tests**: Test component interactions
3. **Security Tests**: Test policy enforcement and audit logging
4. **Performance Tests**: Test under load
5. **End-to-End Tests**: Test complete workflows

---

## Conclusion

This design provides a comprehensive architecture for the missing components in the SSH MCP Server. The components are designed to be modular, testable, and integrate seamlessly with the existing codebase.

Next steps should focus on implementing the Session Manager and Security Policy Layer first, as they provide the most value for security and reliability.
