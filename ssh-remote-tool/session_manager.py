#!/usr/bin/env python3
"""
Session Manager for SSH MCP Server
Manages active SSH terminal sessions with state tracking and cleanup
"""

import time
import uuid
import threading
import queue
from typing import Optional, Dict, Any, Callable, List
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum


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
        return self.state in (
            SessionState.CONNECTING,
            SessionState.ACTIVE,
            SessionState.IDLE
        )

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
        >>> manager.start()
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
    ) -> List[SessionInfo]:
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
