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

    _instance = None

    def __new__(cls, *args, **kwargs):
        """Singleton pattern to ensure single audit logger"""
        if cls._instance is None:
            cls._instance = super(AuditLogger, cls).__new__(cls)
        return cls._instance

    def __init__(self, log_file: str = None, console_output: bool = False):
        """
        Initialize audit logger

        Args:
            log_file: Path to log file (default: ~/.ssh-remote/audit.log)
            console_output: Whether to output to console
        """
        # Prevent re-initialization
        if hasattr(self, 'initialized'):
            return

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

        self.initialized = True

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
                          details: str, risk_level: str = 'medium'):
        """Log security-related events"""
        self._log_event('security', {
            'event_type': event_type,
            'username': username,
            'host': host,
            'details': details,
            'risk_level': risk_level
        })

    def log_validation_error(self, username: str, host: str,
                             field: str, value: str, reason: str):
        """Log input validation failures"""
        self._log_event('validation_error', {
            'username': username,
            'host': host,
            'field': field,
            'value': value[:100],  # Truncate long values
            'reason': reason
        })


# Global audit logger instance
audit_logger = AuditLogger()
