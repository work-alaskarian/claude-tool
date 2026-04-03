"""
Unit Tests for SSH MCP Server

These tests cover individual components without requiring external SSH connections.
Run with: pytest tests/test_unit.py -v -m unit
"""

import pytest
from unittest.mock import Mock, MagicMock, patch, PropertyMock
from datetime import datetime, timedelta
import tempfile
from pathlib import Path

# Import modules to test
import sys
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import ConfigManager
from policy_layer import (
    SecurityPolicyManager,
    SecurityPolicy,
    RiskLevel,
    ApprovalStatus,
    PolicyCheckResult,
    SessionState
)
from session_manager import (
    SessionManager,
    SessionInfo,
    SessionBuffer,
    SessionState
)


# ============================================================================
# Config Manager Tests
# ============================================================================

class TestConfigManager:
    """Test configuration management functionality"""

    @pytest.fixture
    def temp_config_dir(self):
        """Create temporary directory for config files"""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def config_manager(self, temp_config_dir):
        """Create ConfigManager with temporary config"""
        config_path = temp_config_dir / "test_config.yaml"
        return ConfigManager(str(config_path))

    def test_init_creates_config_directory(self, temp_config_dir):
        """Test that ConfigManager creates config directory"""
        config_path = temp_config_dir / "subdir" / "config.yaml"
        manager = ConfigManager(str(config_path))
        assert Path(manager.config_dir).exists()

    def test_init_with_empty_config(self, config_manager):
        """Test initialization with no existing config file"""
        assert config_manager.config == {'hosts': {}}

    def test_add_host(self, config_manager):
        """Test adding a host configuration"""
        config_manager.add_host(
            name="testhost",
            host="192.168.1.1",
            username="testuser",
            password="testpass",
            port=2222
        )
        host = config_manager.get_host("testhost")
        assert host is not None
        assert host['host'] == "192.168.1.1"
        assert host['username'] == "testuser"
        assert host['password'] == "testpass"
        assert host['port'] == 2222

    def test_add_host_without_password(self, config_manager):
        """Test adding host without optional password"""
        config_manager.add_host(
            name="testhost",
            host="192.168.1.1",
            username="testuser"
        )
        host = config_manager.get_host("testhost")
        assert 'password' not in host

    def test_get_host_nonexistent(self, config_manager):
        """Test getting non-existent host returns None"""
        assert config_manager.get_host("nonexistent") is None

    def test_list_hosts(self, config_manager):
        """Test listing all configured hosts"""
        config_manager.add_host("host1", "192.168.1.1", "user1")
        config_manager.add_host("host2", "192.168.1.2", "user2")
        hosts = config_manager.list_hosts()
        assert len(hosts) == 2
        assert "host1" in hosts
        assert "host2" in hosts

    def test_remove_host(self, config_manager):
        """Test removing a host"""
        config_manager.add_host("testhost", "192.168.1.1", "user")
        assert config_manager.remove_host("testhost") is True
        assert config_manager.get_host("testhost") is None

    def test_remove_host_nonexistent(self, config_manager):
        """Test removing non-existent host returns False"""
        assert config_manager.remove_host("nonexistent") is False

    def test_add_script(self, config_manager):
        """Test adding a script"""
        commands = ["ls -la", "pwd", "whoami"]
        config_manager.add_script("test_script", commands)
        script = config_manager.get_script("test_script")
        assert script == commands

    def test_list_scripts(self, config_manager):
        """Test listing all scripts"""
        config_manager.add_script("script1", ["cmd1"])
        config_manager.add_script("script2", ["cmd2"])
        scripts = config_manager.list_scripts()
        assert len(scripts) == 2


# ============================================================================
# Policy Layer Tests
# ============================================================================

class TestSecurityPolicyManager:
    """Test security policy management"""

    @pytest.fixture
    def policy_manager(self):
        """Create a SecurityPolicyManager for testing"""
        return SecurityPolicyManager()

    @pytest.fixture
    def custom_policy(self):
        """Create custom policy for testing"""
        return SecurityPolicy(
            name="test-policy",
            description="Test policy",
            host_whitelist=[r"192\.168\..*"],
            command_blacklist=[r"dangerous"],
            command_restriction_level=2,
            require_approval_for=[r"\breboot\b"],
            max_execution_time=600,
            allow_file_operations=True,
            allow_system_commands=True
        )

    def test_init_default_policy(self, policy_manager):
        """Test default policy is loaded"""
        assert policy_manager.current_policy is not None
        assert policy_manager.current_policy.name == "default"
        assert len(policy_manager.current_policy.command_blacklist) > 0

    def test_assess_risk_safe_command(self, policy_manager):
        """Test risk assessment for safe commands"""
        risk = policy_manager.assess_risk("ls -la")
        assert risk == RiskLevel.SAFE

    def test_assess_risk_low_risk(self, policy_manager):
        """Test risk assessment for low-risk commands"""
        risk = policy_manager.assess_risk("cat file.txt")
        assert risk == RiskLevel.LOW

    def test_assess_risk_medium_risk(self, policy_manager):
        """Test risk assessment for medium-risk commands"""
        risk = policy_manager.assess_risk("curl https://example.com")
        assert risk == RiskLevel.MEDIUM

    def test_assess_risk_high_risk(self, policy_manager):
        """Test risk assessment for high-risk commands"""
        risk = policy_manager.assess_risk("sudo rm file.txt")
        assert risk == RiskLevel.HIGH

    def test_assess_risk_critical(self, policy_manager):
        """Test risk assessment for critical commands"""
        risk = policy_manager.assess_risk("rm -rf /")
        assert risk == RiskLevel.CRITICAL

    def test_check_host_allowed_empty_whitelist(self, policy_manager):
        """Test host check with empty whitelist allows all"""
        allowed, reason = policy_manager.check_host_allowed("anyhost.com")
        assert allowed is True
        assert reason is None

    def test_check_host_whitelist_match(self, policy_manager, custom_policy):
        """Test host whitelist pattern matching"""
        policy_manager.current_policy = custom_policy
        policy_manager._compile_patterns()
        allowed, reason = policy_manager.check_host_allowed("192.168.1.100")
        assert allowed is True

    def test_check_host_whitelist_no_match(self, policy_manager, custom_policy):
        """Test host whitelist rejection"""
        policy_manager.current_policy = custom_policy
        policy_manager._compile_patterns()
        allowed, reason = policy_manager.check_host_allowed("10.0.0.1")
        assert allowed is False
        assert "not in whitelist" in reason.lower()

    def test_check_command_allowed_safe(self, policy_manager):
        """Test that safe commands are allowed"""
        result = policy_manager.check_command_allowed("user", "host", "ls")
        assert result.allowed is True
        assert result.risk_level == RiskLevel.SAFE
        assert result.requires_approval is False

    def test_check_command_blocked_blacklist(self, policy_manager):
        """Test that blacklisted commands are blocked"""
        result = policy_manager.check_command_allowed("user", "host", "rm -rf /")
        assert result.allowed is False
        assert result.risk_level == RiskLevel.CRITICAL
        assert "dangerous pattern" in result.reason.lower()

    def test_check_command_requires_approval(self, policy_manager):
        """Test that certain commands require approval"""
        result = policy_manager.check_command_allowed("user", "host", "sudo reboot")
        assert result.allowed is False
        assert result.requires_approval is True

    def test_check_command_system_blocked(self, policy_manager):
        """Test that system commands are blocked when not allowed"""
        result = policy_manager.check_command_allowed("user", "host", "systemctl stop ssh")
        assert result.allowed is False
        assert "system commands are not allowed" in result.reason.lower()

    def test_request_approval(self, policy_manager):
        """Test creating approval request"""
        request = policy_manager.request_approval(
            user="testuser",
            host="testhost",
            command="sudo reboot",
            risk_level=RiskLevel.HIGH
        )
        assert request.request_id is not None
        assert request.user == "testuser"
        assert request.status == ApprovalStatus.PENDING
        assert request.request_id in policy_manager._pending_approvals

    def test_approve_command_grant(self, policy_manager):
        """Test granting approval"""
        request = policy_manager.request_approval("user", "host", "cmd", RiskLevel.HIGH)
        result = policy_manager.approve_command(
            request.request_id,
            "admin",
            approved=True,
            reason="Required for maintenance"
        )
        assert result is True
        assert policy_manager._pending_approvals[request.request_id].status == ApprovalStatus.APPROVED

    def test_approve_command_deny(self, policy_manager):
        """Test denying approval"""
        request = policy_manager.request_approval("user", "host", "cmd", RiskLevel.HIGH)
        result = policy_manager.approve_command(
            request.request_id,
            "admin",
            approved=False,
            reason="Too risky"
        )
        assert result is True
        assert request.request_id not in policy_manager._pending_approvals

    def test_approve_command_invalid_id(self, policy_manager):
        """Test approval with invalid request ID"""
        result = policy_manager.approve_command("invalid-id", "admin", approved=True)
        assert result is False

    def test_add_host_to_whitelist(self, policy_manager):
        """Test adding host pattern to whitelist"""
        result = policy_manager.add_host_to_whitelist(r"10\.0\.0\..*")
        assert result is True
        assert r"10\.0\.0\..*" in policy_manager.current_policy.host_whitelist

    def test_add_command_to_blacklist(self, policy_manager):
        """Test adding command pattern to blacklist"""
        pattern = r"\bmalicious\b"
        result = policy_manager.add_command_to_blacklist(pattern)
        assert result is True
        assert pattern in policy_manager.current_policy.command_blacklist

    def test_add_approval_required_pattern(self, policy_manager):
        """Test adding pattern requiring approval"""
        pattern = r"\bsensitive\b"
        result = policy_manager.add_command_to_approval_required(pattern)
        assert result is True
        assert pattern in policy_manager.current_policy.require_approval_for


# ============================================================================
# Session Manager Tests
# ============================================================================

class TestSessionBuffer:
    """Test session buffer functionality"""

    @pytest.fixture
    def buffer(self):
        """Create a SessionBuffer for testing"""
        return SessionBuffer(max_size=1024)

    def test_write_stdout(self, buffer):
        """Test writing to stdout buffer"""
        assert buffer.write_stdout(b"test output") is True
        assert buffer._stdout_size == 11

    def test_write_stdout_buffer_full(self, buffer):
        """Test that write fails when buffer is full"""
        buffer.max_size = 10
        assert buffer.write_stdout(b"x" * 11) is False
        assert buffer._stdout_size == 0

    def test_write_stderr(self, buffer):
        """Test writing to stderr buffer"""
        assert buffer.write_stderr(b"error output") is True
        assert buffer._stderr_size == 12

    def test_get_stdout(self, buffer):
        """Test getting and clearing stdout"""
        buffer.write_stdout(b"line1\n")
        buffer.write_stdout(b"line2\n")
        output = buffer.get_stdout()
        assert output == "line1\nline2\n"
        assert buffer._stdout_size == 0

    def test_get_stderr(self, buffer):
        """Test getting and clearing stderr"""
        buffer.write_stderr(b"error\n")
        error = buffer.get_stderr()
        assert error == "error\n"

    def test_get_stdout_raw_bytes(self, buffer):
        """Test getting stdout as raw bytes"""
        buffer.write_stdout(b"raw bytes")
        output = buffer.get_stdout(decode=False)
        assert output == b"raw bytes"


class TestSessionInfo:
    """Test SessionInfo dataclass"""

    def test_session_creation(self):
        """Test creating a session"""
        session = SessionInfo(
            session_id="test-123",
            host="192.168.1.1",
            username="testuser",
            port=22
        )
        assert session.session_id == "test-123"
        assert session.state == SessionState.CONNECTING
        assert session.is_active is True

    def test_is_active_property(self):
        """Test is_active property"""
        session = SessionInfo(
            session_id="test",
            host="host",
            username="user",
            port=22,
            state=SessionState.ACTIVE
        )
        assert session.is_active is True

        session.state = SessionState.CLOSED
        assert session.is_active is False

    def test_is_expired_property(self):
        """Test is_expired property"""
        session = SessionInfo(
            session_id="test",
            host="host",
            username="user",
            port=22,
            timeout_seconds=1
        )
        assert session.is_expired is False

        # Simulate timeout
        session.last_activity = datetime.now() - timedelta(seconds=2)
        assert session.is_expired is True

    def test_idle_time_property(self):
        """Test idle_time property"""
        session = SessionInfo(
            session_id="test",
            host="host",
            username="user",
            port=22
        )
        idle = session.idle_time
        assert idle >= 0
        assert idle < 2  # Should be very recent


class TestSessionManager:
    """Test session management functionality"""

    @pytest.fixture
    def session_manager(self):
        """Create SessionManager for testing"""
        return SessionManager(
            timeout_seconds=300,
            max_sessions=5,
            cleanup_interval=1
        )

    def test_init(self, session_manager):
        """Test SessionManager initialization"""
        assert session_manager.session_count == 0
        assert session_manager.is_running is False

    def test_start_stop(self, session_manager):
        """Test starting and stopping manager"""
        session_manager.start()
        assert session_manager.is_running is True

        session_manager.stop()
        # Give time for cleanup thread to finish
        import time
        time.sleep(0.1)

    def test_create_session(self, session_manager):
        """Test creating a session"""
        session = session_manager.create_session(
            host="192.168.1.1",
            username="testuser",
            port=22
        )
        assert session.session_id is not None
        assert session.host == "192.168.1.1"
        assert session.username == "testuser"
        assert session_manager.session_count == 1

    def test_create_session_with_metadata(self, session_manager):
        """Test creating session with metadata"""
        session = session_manager.create_session(
            host="host",
            username="user",
            metadata={"source": "test", "client_ip": "10.0.0.1"}
        )
        assert session.metadata["source"] == "test"
        assert session.metadata["client_ip"] == "10.0.0.1"

    def test_create_session_max_limit(self, session_manager):
        """Test session creation limit"""
        # Fill up to max
        for _ in range(5):
            session_manager.create_session("host", "user")

        # Should raise error
        with pytest.raises(RuntimeError, match="Maximum sessions"):
            session_manager.create_session("host", "user")

    def test_get_session(self, session_manager):
        """Test getting a session by ID"""
        created = session_manager.create_session("host", "user")
        retrieved = session_manager.get_session(created.session_id)
        assert retrieved is not None
        assert retrieved.session_id == created.session_id

    def test_get_session_nonexistent(self, session_manager):
        """Test getting non-existent session"""
        assert session_manager.get_session("fake-id") is None

    def test_update_activity(self, session_manager):
        """Test updating session activity"""
        session = session_manager.create_session("host", "user")
        old_activity = session.last_activity

        import time
        time.sleep(0.1)
        result = session_manager.update_activity(session.session_id)

        assert result is True
        assert session.last_activity > old_activity

    def test_update_activity_nonexistent(self, session_manager):
        """Test updating non-existent session"""
        result = session_manager.update_activity("fake-id")
        assert result is False

    def test_set_state(self, session_manager):
        """Test setting session state"""
        session = session_manager.create_session("host", "user")
        result = session_manager.set_state(
            session.session_id,
            SessionState.ACTIVE
        )
        assert result is True
        assert session.state == SessionState.ACTIVE

    def test_close_session(self, session_manager):
        """Test closing a session"""
        session = session_manager.create_session("host", "user")
        session_id = session.session_id

        result = session_manager.close_session(session_id)
        assert result is True
        assert session.state == SessionState.CLOSED
        assert session_manager.get_session(session_id) is None

    def test_close_session_nonexistent(self, session_manager):
        """Test closing non-existent session"""
        result = session_manager.close_session("fake-id")
        assert result is False

    def test_list_sessions(self, session_manager):
        """Test listing sessions"""
        session_manager.create_session("host1", "user1")
        session_manager.create_session("host2", "user2")

        sessions = session_manager.list_sessions()
        assert len(sessions) == 2

    def test_list_sessions_filtered_by_state(self, session_manager):
        """Test filtering sessions by state"""
        s1 = session_manager.create_session("host1", "user1")
        s2 = session_manager.create_session("host2", "user2")

        session_manager.set_state(s1.session_id, SessionState.ACTIVE)
        session_manager.set_state(s2.session_id, SessionState.IDLE)

        active_sessions = session_manager.list_sessions(state=SessionState.ACTIVE)
        assert len(active_sessions) == 1
        assert active_sessions[0].session_id == s1.session_id

    def test_list_sessions_filtered_by_host(self, session_manager):
        """Test filtering sessions by host"""
        s1 = session_manager.create_session("host1.com", "user")
        s2 = session_manager.create_session("host2.com", "user")

        host1_sessions = session_manager.list_sessions(host="host1.com")
        assert len(host1_sessions) == 1
        assert host1_sessions[0].session_id == s1.session_id

    def test_cleanup_expired_sessions(self, session_manager):
        """Test cleanup of expired sessions"""
        # Create session with short timeout
        session = session_manager.create_session(
            "host",
            "user",
            timeout_seconds=1
        )
        session_id = session.session_id

        # Expire the session
        session.last_activity = datetime.now() - timedelta(seconds=2)

        # Run cleanup
        count = session_manager.cleanup_expired_sessions()
        assert count == 1
        assert session_manager.get_session(session_id) is None

    def test_set_callbacks(self, session_manager):
        """Test setting lifecycle callbacks"""
        on_create = Mock()
        on_close = Mock()
        on_timeout = Mock()

        session_manager.set_callbacks(
            on_create=on_create,
            on_close=on_close,
            on_timeout=on_timeout
        )

        # Create session should trigger callback
        session = session_manager.create_session("host", "user")
        on_create.assert_called_once()

        # Close session should trigger callback
        session_manager.close_session(session.session_id)
        on_close.assert_called_once()


# ============================================================================
# Test Execution Marker
# ============================================================================

if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "unit"])
