"""
Core SSH MCP Server Components

This package contains the core infrastructure for the SSH MCP Server:
- Connection Pool: Reuses SSH connections for performance
- Credentials Manager: Secure encrypted credential storage
- Security Validator: Input validation and command sanitization
- Audit Logger: Tracks all operations for security auditing
- Session Manager: Handles interactive sessions
"""

from core.connection_pool import (
    SSHConnectionPool,
    PooledConnection,
    get_connection_pool,
    reset_connection_pool
)

from core.credentials_manager import (
    SecureCredentialsManager,
    SecureConfigManager  # Alias for backward compatibility
)

from core.security_validator import (
    InputValidator,
    CommandValidator,
    ValidationError,
    RiskLevel,
    validator,
    command_validator
)

from core.audit_logger import (
    AuditLogger,
    audit_logger
)

__all__ = [
    "SSHConnectionPool",
    "PooledConnection",
    "get_connection_pool",
    "reset_connection_pool",
    "SecureCredentialsManager",
    "SecureConfigManager",
    "InputValidator",
    "CommandValidator",
    "ValidationError",
    "RiskLevel",
    "validator",
    "command_validator",
    "AuditLogger",
    "audit_logger",
]
