"""
Pytest configuration and fixtures for SSH MCP Server testing

This module provides shared fixtures for testing SSH operations,
MCP tools, and policy enforcement.
"""

import pytest
from unittest.mock import Mock, MagicMock, patch
from pathlib import Path
import tempfile
import yaml

# Test fixtures


@pytest.fixture
def mock_ssh_client():
    """Mock SSH client for testing without real connections."""
    client = Mock()
    client.connect = Mock(return_value=True)
    client.execute_command = Mock(return_value=(0, "output", ""))
    client.close = Mock()
    return client


@pytest.fixture
def mock_ssh_client_with_error():
    """Mock SSH client that simulates errors."""
    client = Mock()
    client.connect = Mock(side_effect=Exception("Connection failed"))
    client.execute_command = Mock(return_value=(1, "", "error"))
    return client


@pytest.fixture
def test_host_config():
    """Sample host configuration for testing."""
    return {
        "dev-server": {
            "hostname": "10.0.0.10",
            "port": 22,
            "username": "testuser",
            "auth_type": "password",
            "password": "testpass",
            "allowed_tools": ["exec", "files", "transfer"],
            "tags": ["dev", "linux"],
            "description": "Test server"
        }
    }


@pytest.fixture
def test_policy_config():
    """Sample policy configuration for testing."""
    return {
        "commands": {
            "allow": ["ls", "pwd", "cat"],
            "review": ["rm", "mv"],
            "block": ["rm -rf /", "shutdown"]
        },
        "paths": {
            "blocked": ["/etc/shadow", "/root"],
            "restricted": ["/etc", "/usr"],
            "allowed": ["/tmp", "/home/$USER"]
        }
    }


@pytest.fixture
def temp_config_file(test_host_config):
    """Create a temporary config file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump({"hosts": test_host_config}, f)
        temp_path = f.name

    yield temp_path

    # Cleanup
    Path(temp_path).unlink(missing_ok=True)


@pytest.fixture
def temp_policy_file(test_policy_config):
    """Create a temporary policy file for testing."""
    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump({"policy": test_policy_config}, f)
        temp_path = f.name

    yield temp_path

    # Cleanup
    Path(temp_path).unlink(missing_ok=True)


@pytest.fixture
def temp_directory():
    """Create a temporary directory for file operations."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def sample_files(temp_directory):
    """Create sample files in temp directory for testing."""
    files = {}
    file_names = ["test1.txt", "test2.py", "test3.json"]

    for name in file_names:
        file_path = temp_directory / name
        file_path.write_text(f"Content of {name}")
        files[name] = file_path

    # Create subdirectory
    subdir = temp_directory / "subdir"
    subdir.mkdir()
    files["subdir"] = subdir

    return files


@pytest.fixture
def mock_mcp_server():
    """Mock MCP server for tool testing."""
    server = Mock()
    server.add_tool = Mock()

    # Mock tool decorator
    def tool_decorator(*args, **kwargs):
        def decorator(func):
            server.add_tool(func)
            return func
        return decorator

    server.tool = tool_decorator
    return server


@pytest.fixture
def mock_audit_logger():
    """Mock audit logger for testing."""
    logger = Mock()
    logger.log_action = Mock()
    logger.log_policy_violation = Mock()
    logger.log_file_operation = Mock()
    return logger


@pytest.fixture
def mock_policy_engine():
    """Mock policy engine for testing."""
    policy = Mock()
    policy.check_command = Mock(return_value=(True, "Allowed"))
    policy.check_path = Mock(return_value=(True, "Allowed"))
    policy.check_tool_access = Mock(return_value=(True, "Allowed"))
    return policy


@pytest.fixture
def mock_host_registry(test_host_config):
    """Mock host registry for testing."""
    registry = Mock()
    registry.get_host = Mock(side_effect=lambda host_id: test_host_config.get(host_id))
    registry.list_hosts = Mock(return_value=list(test_host_config.keys()))
    registry.host_exists = Mock(side_effect=lambda host_id: host_id in test_host_config)
    return registry


@pytest.fixture
def mock_session_manager():
    """Mock session manager for testing."""
    manager = Mock()
    manager.create_session = Mock(return_value="session-123")
    manager.get_session = Mock(return_value={"active": True})
    manager.close_session = Mock(return_value=True)
    return manager


# Parametrized test data


@pytest.fixture(params=["dev-server", "staging-server", "prod-server"])
def host_id(request):
    """Parametrized host ID for testing multiple hosts."""
    return request.param


@pytest.fixture(params=["ls", "pwd", "cat", "rm -rf /"])
def command(request):
    """Parametrized command for testing policy enforcement."""
    return request.param


# Integration test fixtures


@pytest.fixture(scope="session")
def real_ssh_config():
    """
    Real SSH configuration for integration tests.
    Skip these tests if config is not available.
    """
    config_path = Path.home() / ".ssh-remote" / "config.yaml"
    if not config_path.exists():
        pytest.skip("No SSH config found, skipping integration test")

    with open(config_path) as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="session")
def integration_test_host(real_ssh_config):
    """
    Get a test host from real SSH config.
    Skips test if no suitable host is found.
    """
    hosts = real_ssh_config.get("hosts", {})
    if not hosts:
        pytest.skip("No hosts found in SSH config")

    # Use first available host
    host_id = list(hosts.keys())[0]
    return host_id, hosts[host_id]


# Test helpers


@pytest.fixture
def command_result_factory():
    """Factory for creating command result objects."""
    def create(success=True, exit_code=0, stdout="", stderr="", timeout=False):
        return {
            "success": success,
            "exit_code": exit_code,
            "stdout": stdout,
            "stderr": stderr,
            "timeout": timeout
        }
    return create


@pytest.fixture
def file_info_factory():
    """Factory for creating file info objects."""
    def create(path, size=1024, modified="2026-03-10T10:00:00Z", is_dir=False):
        return {
            "path": path,
            "size": size,
            "modified": modified,
            "is_dir": is_dir
        }
    return create
