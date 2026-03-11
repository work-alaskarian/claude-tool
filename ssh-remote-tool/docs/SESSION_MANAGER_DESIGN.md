# Session Manager - Component Design Document

**Component:** Session Manager
**Author:** Architecture Researcher
**Date:** March 10, 2026
**Status:** Design Phase
**Priority:** CRITICAL (Phase 1)

---

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [Class Design](#class-design)
4. [Data Models](#data-models)
5. [API Specification](#api-specification)
6. [Implementation Details](#implementation-details)
7. [Error Handling](#error-handling)
8. [Testing Strategy](#testing-strategy)
9. [Code Structure](#code-structure)

---

## Overview

### Purpose

The Session Manager provides persistent SSH connections with stateful command execution, reducing connection overhead and enabling advanced workflows like:

- Connection pooling and reuse
- Working directory persistence
- Environment variable persistence
- Command history tracking
- Session timeout management

### Key Features

1. **Session Lifecycle Management**
   - Create sessions with unique IDs
   - Track session state and health
   - Automatic cleanup of expired sessions
   - Manual session termination

2. **State Persistence**
   - Working directory across commands
   - Environment variables
   - Command history
   - Exit codes

3. **Connection Pooling**
   - Reuse SSH connections
   - Multiple commands per connection
   - Configurable connection limits
   - Automatic reconnection

4. **Resource Management**
   - Configurable timeouts
   - Memory limits
   - Session quotas per user
   - Cleanup on disconnect

### Use Cases

```python
# Example 1: Multiple commands in same session
session_id = ssh_session_start("alaskarian", "192.168.0.199")
ssh_session_execute(session_id, "cd /var/www")
ssh_session_execute(session_id, "git pull")
ssh_session_execute(session_id, "systemctl restart nginx")
ssh_session_end(session_id)

# Example 2: Working directory persistence
session_id = ssh_session_start("alaskarian", "192.168.0.199", working_dir="/opt/app")
ssh_session_execute(session_id, "./run_tests.sh")  # Runs in /opt/app
ssh_session_execute(session_id, "cat test.log")     # Also in /opt/app

# Example 3: Environment persistence
session_id = ssh_session_start("alaskarian", "192.168.0.199",
                               env={"NODE_ENV": "production"})
ssh_session_execute(session_id, "npm start")  # Has NODE_ENV set
```

---

## Architecture

### Component Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    MCP Tool Layer                          │
│  ssh_session_start │ ssh_session_execute │ ssh_session_end │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   Session Manager                          │
│  (singleton)                                               │
├─────────────────────────────────────────────────────────────┤
│  create_session() │ get_session() │ execute() │ cleanup()  │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   Session Registry                         │
│  Dict[session_id, SSHSession]                              │
├─────────────────────────────────────────────────────────────┤
│  - Stores active sessions                                  │
│  - Tracks metadata (created, last_used, etc)              │
│  - Handles cleanup of expired sessions                     │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                   SSHSession Instances                     │
├─────────────────────────────────────────────────────────────┤
│  SSHManager (connection)                                   │
│  Session State (cwd, env, history)                         │
│  Metadata (created, last_used, timeout)                    │
└─────────────────────────────────────────────────────────────┘
```

### Session Lifecycle

```
┌───────────────┐
│    CREATED    │ ssh_session_start()
│               │ - Allocate session_id
│               │ - Establish SSH connection
│               │ - Initialize state
└───────┬───────┘
        │
        ▼
┌───────────────┐
│    ACTIVE     │ ssh_session_execute()
│               │ - Execute commands
│               │ - Update last_used timestamp
│               │ - Maintain state (cwd, env)
└───────┬───────┘
        │
        ├──────────────┐
        │              │
        ▼              ▼
┌───────────────┐ ┌───────────────┐
│    TIMEOUT    │ │    ENDED      │
│               │ │               │
│ - Auto-cleanup│ │ - Explicit    │
│ - After       │ │   termination │
│   timeout     │ │ - Cleanup     │
└───────────────┘ └───────────────┘
```

---

## Class Design

### SessionManager

```python
class SessionManager:
    """
    Manages SSH sessions with pooling, state tracking, and lifecycle management.

    This is a singleton class that maintains a registry of active SSH sessions,
    handles session creation, execution, and cleanup.

    Attributes:
        sessions: Dictionary mapping session_id to SSHSession instances
        config: SessionManagerConfig with timeouts and limits
        cleanup_task: Background task for cleaning up expired sessions
    """

    def __init__(self, config: SessionManagerConfig = None):
        """
        Initialize SessionManager.

        Args:
            config: Optional configuration. Uses defaults if not provided.
        """
        self.sessions: Dict[str, SSHSession] = {}
        self.config = config or SessionManagerConfig()
        self._lock = threading.RLock()
        self._start_cleanup_task()

    def create_session(
        self,
        username: str,
        host: str,
        password: str = None,
        port: int = 22,
        working_dir: str = None,
        env: Dict[str, str] = None,
        timeout: int = None,
        metadata: Dict[str, Any] = None
    ) -> SessionInfo:
        """
        Create a new SSH session.

        Args:
            username: SSH username
            host: Remote host address
            password: SSH password (optional, will load from config)
            port: SSH port (default: 22)
            working_dir: Initial working directory (default: home directory)
            env: Environment variables to set
            timeout: Session timeout in seconds (default: from config)
            metadata: Optional user-provided metadata

        Returns:
            SessionInfo with session_id and session details

        Raises:
            SessionCreationError: If session creation fails
            QuotaExceededError: If user exceeds session quota
        """

    def get_session(self, session_id: str) -> SSHSession:
        """
        Get an existing session by ID.

        Args:
            session_id: Session identifier

        Returns:
            SSHSession instance

        Raises:
            SessionNotFoundError: If session doesn't exist
            SessionExpiredError: If session has expired
        """

    def execute_in_session(
        self,
        session_id: str,
        command: str,
        timeout: int = None
    ) -> CommandResult:
        """
        Execute a command in the context of a session.

        The command will execute with the session's working directory
        and environment variables.

        Args:
            session_id: Session identifier
            command: Command to execute
            timeout: Command timeout in seconds

        Returns:
            CommandResult with exit code, stdout, stderr

        Raises:
            SessionNotFoundError: If session doesn't exist
            SessionExpiredError: If session has expired
            CommandExecutionError: If command fails
        """

    def list_sessions(
        self,
        username: str = None,
        host: str = None,
        active_only: bool = True
    ) -> List[SessionInfo]:
        """
        List sessions with optional filtering.

        Args:
            username: Filter by username (optional)
            host: Filter by host (optional)
            active_only: Only show non-expired sessions (default: True)

        Returns:
            List of SessionInfo objects
        """

    def end_session(self, session_id: str) -> bool:
        """
        Terminate a session and cleanup resources.

        Args:
            session_id: Session identifier

        Returns:
            True if session was terminated, False if not found

        Raises:
            SessionCleanupError: If cleanup fails
        """

    def cleanup_expired_sessions(self) -> int:
        """
        Remove all expired sessions from the registry.

        Returns:
            Number of sessions cleaned up
        """

    def get_session_stats(self) -> SessionStats:
        """
        Get statistics about current sessions.

        Returns:
            SessionStats with counts and metrics
        """
```

### SSHSession

```python
class SSHSession:
    """
    Represents a single SSH session with state tracking.

    Each session maintains its own SSH connection, working directory,
    environment variables, and command history.

    Attributes:
        session_id: Unique session identifier
        ssh_manager: SSHManager instance for connection
        state: SessionState with cwd, env, etc
        metadata: Session metadata (created, last_used, etc)
        config: Session configuration
    """

    def __init__(
        self,
        session_id: str,
        ssh_manager: SSHManager,
        config: SessionConfig
    ):
        """
        Initialize SSH session.

        Args:
            session_id: Unique session identifier
            ssh_manager: Connected SSHManager instance
            config: Session configuration
        """
        self.session_id = session_id
        self.ssh_manager = ssh_manager
        self.state = SessionState(
            working_dir=config.initial_working_dir,
            environment=config.initial_env or {}
        )
        self.metadata = SessionMetadata(
            created_at=datetime.now(timezone.utc),
            last_used=datetime.now(timezone.utc),
            username=config.username,
            host=config.host,
            timeout=config.timeout
        )
        self.config = config
        self.history = CommandHistory()

    def execute(self, command: str, timeout: int = None) -> CommandResult:
        """
        Execute command in session context.

        Command executes with session's working directory and environment.
        Updates last_used timestamp and records in history.

        Args:
            command: Command to execute
            timeout: Command timeout (overrides session default)

        Returns:
            CommandResult with exit code, stdout, stderr
        """
        # Update last_used
        self.metadata.last_used = datetime.now(timezone.utc)

        # Build command with context
        full_command = self._build_command(command)

        # Execute
        exit_code, stdout, stderr = self.ssh_manager.execute_command(
            full_command,
            timeout=timeout or self.config.command_timeout
        )

        # Record in history
        self.history.add_record(
            command=command,
            exit_code=exit_code,
            timestamp=self.metadata.last_used
        )

        # Update working directory if changed
        self._update_working_directory(command, stdout)

        return CommandResult(
            success=exit_code == 0,
            exit_code=exit_code,
            stdout=stdout,
            stderr=stderr
        )

    def is_expired(self) -> bool:
        """
        Check if session has expired based on timeout.

        Returns:
            True if session expired, False otherwise
        """
        if self.metadata.timeout == 0:  # 0 means no timeout
            return False

        elapsed = (datetime.now(timezone.utc) - self.metadata.last_used).total_seconds()
        return elapsed > self.metadata.timeout

    def cleanup(self):
        """
        Cleanup session resources.

        Closes SSH connection and clears state.
        """
        if self.ssh_manager:
            self.ssh_manager.close()
        self.state = None
        self.history.clear()

    def _build_command(self, command: str) -> str:
        """
        Build command with session context (cwd, env).

        Args:
            command: Original command

        Returns:
            Full command with cd and environment setup
        """
        parts = []

        # Add environment variables
        if self.state.environment:
            for key, value in self.state.environment.items():
                parts.append(f"export {key}='{value}'")

        # Add working directory
        if self.state.working_dir:
            parts.append(f"cd {self.state.working_dir}")

        # Add command
        parts.append(command)

        return " && ".join(parts)

    def _update_working_directory(self, command: str, stdout: str):
        """
        Update working directory if command changed it.

        Args:
            command: Command that was executed
            stdout: Command output
        """
        # Check for cd command
        if command.strip().startswith("cd "):
            parts = command.strip().split()
            if len(parts) >= 2:
                new_dir = parts[1]
                if new_dir != "~":
                    # Handle relative and absolute paths
                    if new_dir.startswith("/"):
                        self.state.working_dir = new_dir
                    elif self.state.working_dir:
                        self.state.working_dir = f"{self.state.working_dir}/{new_dir}"
                    else:
                        self.state.working_dir = new_dir

        # Alternatively, use pwd after each command
        exit_code, pwd_output, _ = self.ssh_manager.execute_command("pwd")
        if exit_code == 0:
            self.state.working_dir = pwd_output.strip()
```

### SessionState

```python
@dataclass
class SessionState:
    """
    Tracks the state of a session.

    Attributes:
        working_dir: Current working directory
        environment: Environment variables
        last_exit_code: Exit code of last command
    """
    working_dir: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    last_exit_code: int = 0
```

### SessionMetadata

```python
@dataclass
class SessionMetadata:
    """
    Metadata about a session.

    Attributes:
        session_id: Unique session identifier
        created_at: When session was created
        last_used: When session was last used
        username: SSH username
        host: Remote host
        timeout: Session timeout in seconds
    """
    session_id: str
    created_at: datetime
    last_used: datetime
    username: str
    host: str
    timeout: int
```

### CommandHistory

```python
class CommandHistory:
    """
    Tracks command history for a session.

    Attributes:
        records: List of command execution records
        max_size: Maximum number of records to keep
    """

    def __init__(self, max_size: int = 100):
        self.records: List[CommandRecord] = []
        self.max_size = max_size

    def add_record(self, command: str, exit_code: int, timestamp: datetime):
        """Add a command execution record."""
        record = CommandRecord(
            command=command,
            exit_code=exit_code,
            timestamp=timestamp
        )
        self.records.append(record)

        # Trim if needed
        if len(self.records) > self.max_size:
            self.records = self.records[-self.max_size:]

    def get_history(self, limit: int = None) -> List[CommandRecord]:
        """Get command history."""
        if limit:
            return self.records[-limit:]
        return self.records

    def clear(self):
        """Clear all history."""
        self.records.clear()

@dataclass
class CommandRecord:
    """Record of a command execution."""
    command: str
    exit_code: int
    timestamp: datetime
```

---

## Data Models

### SessionInfo

```python
from pydantic import BaseModel, Field
from typing import Dict, Any, Optional
from datetime import datetime

class SessionInfo(BaseModel):
    """Information about a session."""

    session_id: str = Field(description="Unique session identifier")
    username: str = Field(description="SSH username")
    host: str = Field(description="Remote host")
    port: int = Field(description="SSH port")
    state: str = Field(description="Session state (active, expired, ended)")
    working_dir: str = Field(description="Current working directory")
    created_at: datetime = Field(description="When session was created")
    last_used: datetime = Field(description="When session was last used")
    expires_at: Optional[datetime] = Field(description="When session expires", default=None)
    command_count: int = Field(description="Number of commands executed")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="User metadata")
```

### SessionConfig

```python
class SessionConfig(BaseModel):
    """Configuration for creating a session."""

    username: str = Field(description="SSH username")
    host: str = Field(description="Remote host")
    password: Optional[str] = Field(description="SSH password", default=None)
    port: int = Field(description="SSH port", default=22)
    initial_working_dir: Optional[str] = Field(description="Initial working directory", default=None)
    initial_env: Optional[Dict[str, str]] = Field(description="Initial environment variables", default=None)
    timeout: int = Field(description="Session timeout in seconds (0 for no timeout)", default=300)
    command_timeout: int = Field(description="Default command timeout in seconds", default=120)
```

### SessionManagerConfig

```python
class SessionManagerConfig(BaseModel):
    """Configuration for Session Manager."""

    default_session_timeout: int = Field(description="Default session timeout in seconds", default=300)
    default_command_timeout: int = Field(description="Default command timeout in seconds", default=120)
    max_sessions_per_user: int = Field(description="Maximum sessions per user", default=5)
    max_total_sessions: int = Field(description="Maximum total sessions", default=50)
    cleanup_interval: int = Field(description="Cleanup interval in seconds", default=60)
    command_history_size: int = Field(description="Commands to keep in history", default=100)
```

### SessionStats

```python
class SessionStats(BaseModel):
    """Statistics about sessions."""

    total_sessions: int = Field(description="Total sessions in registry")
    active_sessions: int = Field(description="Active (non-expired) sessions")
    expired_sessions: int = Field(description="Expired sessions not yet cleaned up")
    sessions_by_user: Dict[str, int] = Field(description="Session count per user", default_factory=dict)
    sessions_by_host: Dict[str, int] = Field(description="Session count per host", default_factory=dict)
    average_session_duration: float = Field(description="Average session duration in seconds", default=0.0)
    total_commands_executed: int = Field(description="Total commands across all sessions", default=0)
```

---

## API Specification

### MCP Tool: ssh_session_start

```python
@mcp.tool()
def ssh_session_start(
    username: str,
    host: str = None,
    password: str = None,
    port: int = 22,
    working_dir: str = None,
    env: Dict[str, str] = None,
    timeout: int = 300,
    metadata: Dict[str, Any] = None
) -> SessionInfo:
    """
    Start a new SSH session with persistent state.

    Creates a new SSH session that maintains working directory and
    environment variables across multiple command executions.

    Args:
        username: SSH username (must match saved config or provide host)
        host: Remote host IP or hostname (optional if username is saved)
        password: SSH password (optional if saved in config)
        port: SSH port (default: 22)
        working_dir: Initial working directory (default: home directory)
        env: Environment variables to set (e.g., {"NODE_ENV": "production"})
        timeout: Session timeout in seconds (default: 300, 0 for no timeout)
        metadata: Optional user-provided metadata for tracking

    Returns:
        SessionInfo with session_id and session details

    Example:
        >>> session = ssh_session_start("alaskarian", working_dir="/var/www")
        >>> print(session.session_id)
        'sess_abc123'
        >>> ssh_session_execute(session.session_id, "git pull")
    """
    session_manager = get_session_manager()
    return session_manager.create_session(
        username=username,
        host=host,
        password=password,
        port=port,
        working_dir=working_dir,
        env=env,
        timeout=timeout,
        metadata=metadata
    )
```

### MCP Tool: ssh_session_execute

```python
@mcp.tool()
def ssh_session_execute(
    session_id: str,
    command: str,
    timeout: int = None
) -> CommandResult:
    """
    Execute a command in an existing session.

    The command executes with the session's current working directory
    and environment variables. The session's last_used timestamp
    is updated, extending the session lifetime.

    Args:
        session_id: Session identifier from ssh_session_start
        command: Command to execute
        timeout: Command timeout in seconds (default: from session config)

    Returns:
        CommandResult with exit code, stdout, stderr

    Raises:
        SessionNotFoundError: If session doesn't exist
        SessionExpiredError: If session has expired

    Example:
        >>> session = ssh_session_start("alaskarian", working_dir="/var/www")
        >>> result = ssh_session_execute(session.session_id, "git status")
        >>> print(result.stdout)
    """
    session_manager = get_session_manager()
    return session_manager.execute_in_session(
        session_id=session_id,
        command=command,
        timeout=timeout
    )
```

### MCP Tool: ssh_session_list

```python
@mcp.tool()
def ssh_session_list(
    username: str = None,
    host: str = None,
    active_only: bool = True
) -> List[SessionInfo]:
    """
    List SSH sessions with optional filtering.

    Args:
        username: Filter by username (optional)
        host: Filter by host (optional)
        active_only: Only show non-expired sessions (default: True)

    Returns:
        List of SessionInfo objects

    Example:
        >>> sessions = ssh_session_list(username="alaskarian")
        >>> for s in sessions:
        ...     print(f"{s.session_id}: {s.host} ({s.working_dir})")
    """
    session_manager = get_session_manager()
    return session_manager.list_sessions(
        username=username,
        host=host,
        active_only=active_only
    )
```

### MCP Tool: ssh_session_end

```python
@mcp.tool()
def ssh_session_end(session_id: str) -> CommandResult:
    """
    Terminate an SSH session and cleanup resources.

    Args:
        session_id: Session identifier from ssh_session_start

    Returns:
        CommandResult indicating success or failure

    Example:
        >>> session = ssh_session_start("alaskarian")
        >>> ssh_session_end(session.session_id)
    """
    session_manager = get_session_manager()
    success = session_manager.end_session(session_id)

    return CommandResult(
        success=success,
        exit_code=0 if success else -1,
        stdout="Session terminated" if success else "",
        stderr="Session not found" if not success else ""
    )
```

---

## Implementation Details

### Session ID Generation

```python
import uuid
import time

def generate_session_id() -> str:
    """
    Generate a unique session ID.

    Format: sess_<timestamp>_<uuid>
    Example: sess_1678456789_abc123def456
    """
    timestamp = int(time.time())
    unique = uuid.uuid4().hex[:12]
    return f"sess_{timestamp}_{unique}"
```

### Cleanup Task

```python
import threading
import time

class SessionManager:
    def _start_cleanup_task(self):
        """Start background task for cleaning up expired sessions."""
        def cleanup_loop():
            while True:
                try:
                    time.sleep(self.config.cleanup_interval)
                    self.cleanup_expired_sessions()
                except Exception as e:
                    # Log error but continue running
                    print(f"Cleanup error: {e}", file=sys.stderr)

        thread = threading.Thread(target=cleanup_loop, daemon=True)
        thread.start()
        self._cleanup_thread = thread
```

### Connection Reuse

```python
class SSHSession:
    def __init__(self, session_id: str, ssh_manager: SSHManager, config: SessionConfig):
        self.session_id = session_id
        self.ssh_manager = ssh_manager  # Keep connection open
        # ... rest of initialization

    def cleanup(self):
        """Only close when explicitly ended or expired."""
        if self.ssh_manager:
            self.ssh_manager.close()
```

---

## Error Handling

### Custom Exceptions

```python
class SessionError(Exception):
    """Base exception for session errors."""
    pass

class SessionNotFoundError(SessionError):
    """Raised when session doesn't exist."""
    def __init__(self, session_id: str):
        self.session_id = session_id
        super().__init__(f"Session not found: {session_id}")

class SessionExpiredError(SessionError):
    """Raised when session has expired."""
    def __init__(self, session_id: str):
        self.session_id = session_id
        super().__init__(f"Session expired: {session_id}")

class SessionCreationError(SessionError):
    """Raised when session creation fails."""
    pass

class QuotaExceededError(SessionError):
    """Raised when user exceeds session quota."""
    def __init__(self, username: str, current: int, limit: int):
        self.username = username
        self.current = current
        self.limit = limit
        super().__init__(
            f"User {username} has {current} sessions, exceeding limit of {limit}"
        )
```

### Error Handling in Tools

```python
@mcp.tool()
def ssh_session_execute(session_id: str, command: str) -> CommandResult:
    try:
        session_manager = get_session_manager()
        return session_manager.execute_in_session(session_id, command)
    except SessionNotFoundError as e:
        return CommandResult(
            success=False,
            exit_code=-1,
            stdout="",
            stderr=str(e)
        )
    except SessionExpiredError as e:
        return CommandResult(
            success=False,
            exit_code=-2,
            stdout="",
            stderr=str(e)
        )
    except Exception as e:
        return CommandResult(
            success=False,
            exit_code=-99,
            stdout="",
            stderr=f"Unexpected error: {str(e)}"
        )
```

---

## Testing Strategy

### Unit Tests

```python
# tests/test_session_manager.py

import pytest
from datetime import datetime, timezone, timedelta

class TestSessionManager:
    def test_create_session(self):
        """Test session creation."""
        manager = SessionManager()
        session_info = manager.create_session(
            username="testuser",
            host="testhost",
            password="testpass"
        )

        assert session_info.session_id.startswith("sess_")
        assert session_info.username == "testuser"
        assert session_info.host == "testhost"
        assert session_info.state == "active"

    def test_get_session(self):
        """Test retrieving a session."""
        manager = SessionManager()
        created = manager.create_session("testuser", "testhost", "testpass")

        session = manager.get_session(created.session_id)
        assert session.session_id == created.session_id

    def test_execute_in_session(self):
        """Test command execution in session."""
        manager = SessionManager()
        session_info = manager.create_session("testuser", "testhost", "testpass")

        result = manager.execute_in_session(
            session_info.session_id,
            "echo 'hello'"
        )

        assert result.success
        assert "hello" in result.stdout

    def test_session_timeout(self):
        """Test session expiration."""
        manager = SessionManager(
            SessionManagerConfig(default_session_timeout=1)
        )
        session_info = manager.create_session("testuser", "testhost", "testpass")

        # Wait for expiration
        time.sleep(2)

        session = manager.get_session(session_info.session_id)
        assert session.is_expired()

    def test_cleanup_expired_sessions(self):
        """Test cleanup of expired sessions."""
        manager = SessionManager(
            SessionManagerConfig(default_session_timeout=1)
        )
        manager.create_session("testuser", "testhost", "testpass")

        assert len(manager.sessions) == 1

        time.sleep(2)
        count = manager.cleanup_expired_sessions()

        assert count == 1
        assert len(manager.sessions) == 0
```

### Integration Tests

```python
# tests/test_session_integration.py

class TestSessionIntegration:
    def test_workflow_session(self):
        """Test complete workflow with session."""
        # Start session
        session = ssh_session_start("alaskarian", working_dir="/tmp")

        # Execute multiple commands
        ssh_session_execute(session.session_id, "mkdir test_dir")
        ssh_session_execute(session.session_id, "cd test_dir")
        ssh_session_execute(session.session_id, "echo 'test' > file.txt")

        # Verify working directory persisted
        result = ssh_session_execute(session.session_id, "pwd")
        assert "test_dir" in result.stdout

        # End session
        ssh_session_end(session.session_id)
```

---

## Code Structure

### File Organization

```
ssh-remote-tool/
├── session_manager.py           # Main SessionManager class
├── models/
│   ├── session.py               # Session data models
│   └── command.py               # Command execution models
├── tools/
│   ├── session_tools.py         # MCP session tools
│   └── __init__.py
└── tests/
    ├── test_session_manager.py
    └── test_session_tools.py
```

### Module: session_manager.py

```python
"""
Session Manager for SSH MCP Server

Provides persistent SSH sessions with state tracking and connection pooling.
"""

from typing import Dict, List, Optional, Any
from datetime import datetime, timezone, timedelta
import threading
import time
import uuid

from ssh_manager import SSHManager
from models.session import (
    SessionInfo, SessionConfig, SessionManagerConfig,
    SessionState, SessionMetadata, SessionStats
)
from models.command import CommandResult, CommandRecord
from exceptions import SessionError, SessionNotFoundError

class SessionManager:
    """Manages SSH sessions with pooling and state tracking."""

    _instance = None
    _lock = threading.Lock()

    def __new__(cls, *args, **kwargs):
        """Singleton pattern."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
        return cls._instance

    # ... implementation from class design above

def get_session_manager() -> SessionManager:
    """Get the singleton SessionManager instance."""
    return SessionManager()
```

### Module: models/session.py

```python
"""
Session data models for SSH MCP Server.
"""

from pydantic import BaseModel, Field
from typing import Dict, Any, Optional, List
from datetime import datetime
from dataclasses import dataclass, field

class SessionInfo(BaseModel):
    """Information about a session."""
    # ... implementation from data models section

class SessionConfig(BaseModel):
    """Configuration for creating a session."""
    # ... implementation from data models section

class SessionManagerConfig(BaseModel):
    """Configuration for Session Manager."""
    # ... implementation from data models section

@dataclass
class SessionState:
    """State of a session."""
    working_dir: Optional[str] = None
    environment: Dict[str, str] = field(default_factory=dict)
    last_exit_code: int = 0
```

### Module: tools/session_tools.py

```python
"""
Session-related MCP tools for SSH MCP Server.
"""

from mcp.server import FastMCP
from typing import Dict, Any, List, Optional

from session_manager import get_session_manager
from models.session import SessionInfo, SessionConfig
from models.command import CommandResult
from exceptions import SessionError

mcp = FastMCP("SSH Session Tools")

@mcp.tool()
def ssh_session_start(
    username: str,
    host: str = None,
    password: str = None,
    port: int = 22,
    working_dir: str = None,
    env: Dict[str, str] = None,
    timeout: int = 300,
    metadata: Dict[str, Any] = None
) -> SessionInfo:
    """Start a new SSH session with persistent state."""
    # ... implementation from API specification section

@mcp.tool()
def ssh_session_execute(
    session_id: str,
    command: str,
    timeout: int = None
) -> CommandResult:
    """Execute a command in an existing session."""
    # ... implementation from API specification section

@mcp.tool()
def ssh_session_list(
    username: str = None,
    host: str = None,
    active_only: bool = True
) -> List[SessionInfo]:
    """List SSH sessions with optional filtering."""
    # ... implementation from API specification section

@mcp.tool()
def ssh_session_end(session_id: str) -> CommandResult:
    """Terminate an SSH session and cleanup resources."""
    # ... implementation from API specification section
```

---

## Usage Examples

### Example 1: Basic Session Workflow

```python
# Start a session
session = ssh_session_start(
    username="alaskarian",
    working_dir="/var/www/myapp"
)

# Execute multiple commands in same session
ssh_session_execute(session.session_id, "git pull")
ssh_session_execute(session.session_id, "npm install")
ssh_session_execute(session.session_id, "pm2 restart myapp")

# Clean up
ssh_session_end(session.session_id)
```

### Example 2: Environment Persistence

```python
# Start session with environment
session = ssh_session_start(
    username="alaskarian",
    env={
        "NODE_ENV": "production",
        "DATABASE_URL": "postgresql://..."
    }
)

# Commands have access to environment
result = ssh_session_execute(
    session.session_id,
    "echo $NODE_ENV"
)
# Output: "production"
```

### Example 3: Listing Sessions

```python
# List all sessions for a user
sessions = ssh_session_list(username="alaskarian")

for session in sessions:
    print(f"Session: {session.session_id}")
    print(f"  Host: {session.host}")
    print(f"  Working Dir: {session.working_dir}")
    print(f"  Commands: {session.command_count}")
    print(f"  Expires: {session.expires_at}")
```

---

## Summary

The Session Manager provides:

1. **Persistent Connections**: Reuse SSH connections across multiple commands
2. **State Tracking**: Maintain working directory and environment variables
3. **Lifecycle Management**: Create, use, and cleanup sessions
4. **Resource Control**: Quotas, timeouts, and automatic cleanup
5. **Command History**: Track command execution within sessions

**Implementation Priority:** Phase 1 (Weeks 1-3)
**Dependencies:** None (foundation component)
**Estimated Effort:** 40-60 hours

---

**Document Version:** 1.0
**Status:** Ready for Implementation Review
