#!/usr/bin/env python3
"""
Security and Policy Layer for SSH MCP Server
Provides access control, command filtering, and audit logging
"""

import re
import json
import uuid
from typing import Optional, Dict, List, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from enum import Enum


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


@dataclass
class PolicyCheckResult:
    """
    Result of policy check

    Attributes:
        allowed: Whether operation is allowed
        reason: Reason if not allowed
        risk_level: Assessed risk level
        requires_approval: Whether approval is required
        approval_request_id: Approval request ID if needed
    """
    allowed: bool
    reason: Optional[str]
    risk_level: RiskLevel
    requires_approval: bool = False
    approval_request_id: Optional[str] = None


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
    ) -> PolicyCheckResult:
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

        # Remove from pending if denied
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
                # Expand path
                log_path = Path(self._audit_log_path).expanduser()
                log_path.parent.mkdir(parents=True, exist_ok=True)

                with open(log_path, 'a') as f:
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
        log_path = Path(self._audit_log_path).expanduser()

        if not log_path.exists():
            return []

        try:
            with open(log_path, 'r') as f:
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

    def add_host_to_whitelist(self, pattern: str) -> bool:
        """
        Add a host pattern to the whitelist

        Args:
            pattern: Host pattern (supports regex)

        Returns:
            True if added successfully
        """
        if not self.current_policy:
            return False

        if pattern not in self.current_policy.host_whitelist:
            self.current_policy.host_whitelist.append(pattern)
        return True

    def add_command_to_blacklist(self, pattern: str) -> bool:
        """
        Add a command pattern to the blacklist

        Args:
            pattern: Command pattern (supports regex)

        Returns:
            True if added successfully
        """
        if not self.current_policy:
            return False

        if pattern not in self.current_policy.command_blacklist:
            self.current_policy.command_blacklist.append(pattern)
            self._compile_patterns()
        return True

    def add_command_to_approval_required(self, pattern: str) -> bool:
        """
        Add a command pattern that requires approval

        Args:
            pattern: Command pattern (supports regex)

        Returns:
            True if added successfully
        """
        if not self.current_policy:
            return False

        if pattern not in self.current_policy.require_approval_for:
            self.current_policy.require_approval_for.append(pattern)
            self._compile_patterns()
        return True
