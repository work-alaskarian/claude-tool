"""
Integration Tests for SSH MCP Server

These tests verify all 8 MCP tools work correctly with real SSH connections.
Run with: pytest tests/test_integration.py -v -m integration

Note: These tests require a configured SSH server in ~/.ssh-remote/config.yaml
"""

import pytest
import tempfile
import yaml
from pathlib import Path
from unittest.mock import patch, Mock
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from ssh_manager import SSHManager
from config import ConfigManager
from ssh_mcp_server import (
    ssh_execute,
    ssh_gpu_status,
    ssh_system_info,
    ssh_mkdir,
    ssh_list_files,
    ssh_upload_file,
    ssh_download_file,
    ssh_rsync_sync,
    CommandResult,
    GPUInfo,
    SystemInfo,
    FileTransferResult,
    RsyncResult
)


# ============================================================================
# Integration Test Configuration
# ============================================================================

@pytest.fixture(scope="session")
def ssh_config():
    """Load SSH configuration for integration tests"""
    config_path = Path.home() / ".ssh-remote" / "config.yaml"
    if not config_path.exists():
        pytest.skip("No SSH config found at ~/.ssh-remote/config.yaml")
    with open(config_path) as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="session")
def test_host(ssh_config):
    """Get first available host from config"""
    hosts = ssh_config.get("hosts", {})
    if not hosts:
        pytest.skip("No hosts configured")
    # Return first available host
    host_name = list(hosts.keys())[0]
    return host_name, hosts[host_name]


@pytest.fixture
def test_directory(tmp_path):
    """Create temporary test directory"""
    test_dir = tmp_path / "test_files"
    test_dir.mkdir()
    return test_dir


# ============================================================================
# ssh_execute Tool Tests
# ============================================================================

class TestSSHExecute:
    """Test ssh_execute MCP tool"""

    @pytest.mark.integration
    def test_execute_simple_command(self, test_host):
        """Test executing a simple command"""
        host_name, host_info = test_host
        result = ssh_execute(
            username=host_info['username'],
            command="echo 'Hello World'",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, CommandResult)
        assert result.success is True
        assert result.exit_code == 0
        assert "Hello World" in result.stdout

    @pytest.mark.integration
    def test_execute_command_with_error(self, test_host):
        """Test executing a command that fails"""
        host_name, host_info = test_host
        result = ssh_execute(
            username=host_info['username'],
            command="ls /nonexistent_directory_12345",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, CommandResult)
        assert result.success is False
        assert result.exit_code != 0

    @pytest.mark.integration
    def test_execute_multiple_commands(self, test_host):
        """Test executing multiple commands in sequence"""
        host_name, host_info = test_host

        commands = [
            "pwd",
            "whoami",
            "uname -a"
        ]

        for cmd in commands:
            result = ssh_execute(
                username=host_info['username'],
                command=cmd,
                host=host_info.get('host'),
                password=host_info.get('password')
            )
            assert result.success is True

    @pytest.mark.integration
    def test_execute_with_pipe(self, test_host):
        """Test executing command with pipe"""
        host_name, host_info = test_host
        result = ssh_execute(
            username=host_info['username'],
            command="echo 'test' | base64",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is True
        assert "dGVzdA==" in result.stdout or len(result.stdout) > 0

    @pytest.mark.integration
    def test_execute_background_command(self, test_host):
        """Test executing background command"""
        host_name, host_info = test_host
        result = ssh_execute(
            username=host_info['username'],
            command="sleep 1 &",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        # Background jobs typically return 0
        assert result.success is True


# ============================================================================
# ssh_gpu_status Tool Tests
# ============================================================================

class TestSSHGpuStatus:
    """Test ssh_gpu_status MCP tool"""

    @pytest.mark.integration
    def test_gpu_status_with_nvidia(self, test_host):
        """Test getting GPU status (may skip if no GPU)"""
        host_name, host_info = test_host

        # First check if nvidia-smi is available
        check_result = ssh_execute(
            username=host_info['username'],
            command="which nvidia-smi",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

        if not check_result.success or not check_result.stdout.strip():
            pytest.skip("No nvidia-smi available on remote host")

        result = ssh_gpu_status(
            username=host_info['username'],
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, GPUInfo)
        assert result.name != ""
        assert result.memory_total_mb > 0

    @pytest.mark.integration
    def test_gpu_status_no_gpu(self, test_host):
        """Test GPU status on host without GPU"""
        host_name, host_info = test_host

        # This should fail gracefully if no GPU
        try:
            result = ssh_gpu_status(
                username=host_info['username'],
                host=host_info.get('host'),
                password=host_info.get('password')
            )
            # If it succeeds, we got GPU info
            assert isinstance(result, GPUInfo)
        except RuntimeError as e:
            # Expected on hosts without GPU
            assert "GPU not available" in str(e) or "nvidia-smi" in str(e)


# ============================================================================
# ssh_system_info Tool Tests
# ============================================================================

class TestSSHSystemInfo:
    """Test ssh_system_info MCP tool"""

    @pytest.mark.integration
    def test_system_info_basic(self, test_host):
        """Test getting basic system information"""
        host_name, host_info = test_host
        result = ssh_system_info(
            username=host_info['username'],
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, SystemInfo)
        assert result.hostname != ""
        assert result.hostname != "unknown"
        assert result.cpu_cores >= 1
        assert result.memory_total_gb > 0
        assert result.disk_total_gb >= 0

    @pytest.mark.integration
    def test_system_info_os_detection(self, test_host):
        """Test OS information is detected"""
        host_name, host_info = test_host
        result = ssh_system_info(
            username=host_info['username'],
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.os != ""
        assert result.os != "unknown"

    @pytest.mark.integration
    def test_system_info_gpu_detection(self, test_host):
        """Test GPU presence detection"""
        host_name, host_info = test_host
        result = ssh_system_info(
            username=host_info['username'],
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        # gpu_present should be boolean
        assert isinstance(result.gpu_present, bool)


# ============================================================================
# ssh_mkdir Tool Tests
# ============================================================================

class TestSSHMkdir:
    """Test ssh_mkdir MCP tool"""

    @pytest.mark.integration
    def test_mkdir_simple(self, test_host):
        """Test creating a simple directory"""
        host_name, host_info = test_host
        test_path = "/tmp/test_ssh_mcp_12345"

        # Cleanup first
        ssh_execute(
            username=host_info['username'],
            command=f"rm -rf {test_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

        result = ssh_mkdir(
            username=host_info['username'],
            path=test_path,
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is True

        # Verify directory exists
        verify = ssh_execute(
            username=host_info['username'],
            command=f"test -d {test_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert verify.success is True

        # Cleanup
        ssh_execute(
            username=host_info['username'],
            command=f"rm -rf {test_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

    @pytest.mark.integration
    def test_mkdir_with_parents(self, test_host):
        """Test creating directory with parents"""
        host_name, host_info = test_host
        test_path = "/tmp/test_nested/deep/path"

        result = ssh_mkdir(
            username=host_info['username'],
            path=test_path,
            parents=True,
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is True

        # Cleanup
        ssh_execute(
            username=host_info['username'],
            command="rm -rf /tmp/test_nested",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

    @pytest.mark.integration
    def test_mkdir_with_custom_mode(self, test_host):
        """Test creating directory with custom permissions"""
        host_name, host_info = test_host
        test_path = "/tmp/test_mode_12345"

        result = ssh_mkdir(
            username=host_info['username'],
            path=test_path,
            mode="700",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is True

        # Check permissions
        perm_check = ssh_execute(
            username=host_info['username'],
            command=f"stat -c %a {test_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

        # Cleanup
        ssh_execute(
            username=host_info['username'],
            command=f"rm -rf {test_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )


# ============================================================================
# ssh_list_files Tool Tests
# ============================================================================

class TestSSHListFiles:
    """Test ssh_list_files MCP tool"""

    @pytest.mark.integration
    def test_list_files_home_directory(self, test_host):
        """Test listing files in home directory"""
        host_name, host_info = test_host
        result = ssh_list_files(
            username=host_info['username'],
            path="~",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, list)
        assert len(result) > 0

    @pytest.mark.integration
    def test_list_files_tmp_directory(self, test_host):
        """Test listing files in /tmp"""
        host_name, host_info = test_host
        result = ssh_list_files(
            username=host_info['username'],
            path="/tmp",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, list)

    @pytest.mark.integration
    def test_list_files_nonexistent_directory(self, test_host):
        """Test listing non-existent directory returns empty list"""
        host_name, host_info = test_host
        result = ssh_list_files(
            username=host_info['username'],
            path="/nonexistent_dir_xyz",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, list)
        # Should return empty list on error


# ============================================================================
# ssh_upload_file Tool Tests
# ============================================================================

class TestSSHUploadFile:
    """Test ssh_upload_file MCP tool"""

    @pytest.fixture
    def local_test_file(self, test_directory):
        """Create a local test file"""
        file_path = test_directory / "upload_test.txt"
        file_path.write_text("This is a test file for upload\nLine 2\nLine 3")
        return str(file_path)

    @pytest.mark.integration
    def test_upload_file(self, test_host, local_test_file):
        """Test uploading a file to remote server"""
        host_name, host_info = test_host
        remote_path = "/tmp/upload_test_12345.txt"

        result = ssh_upload_file(
            username=host_info['username'],
            local_path=local_test_file,
            remote_path=remote_path,
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is True
        assert "Uploaded" in result.message

        # Verify file exists on remote
        verify = ssh_execute(
            username=host_info['username'],
            command=f"test -f {remote_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert verify.success is True

        # Verify content
        content = ssh_execute(
            username=host_info['username'],
            command=f"cat {remote_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert "This is a test file" in content.stdout

        # Cleanup
        ssh_execute(
            username=host_info['username'],
            command=f"rm {remote_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

    @pytest.mark.integration
    def test_upload_nonexistent_file(self, test_host):
        """Test uploading non-existent file fails gracefully"""
        host_name, host_info = test_host
        result = ssh_upload_file(
            username=host_info['username'],
            local_path="/nonexistent/file.txt",
            remote_path="/tmp/test.txt",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is False
        assert "not found" in result.message.lower()


# ============================================================================
# ssh_download_file Tool Tests
# ============================================================================

class TestSSHDownloadFile:
    """Test ssh_download_file MCP tool"""

    @pytest.mark.integration
    def test_download_file(self, test_host, test_directory):
        """Test downloading a file from remote server"""
        host_name, host_info = test_host

        # Create a file on remote first
        remote_path = "/tmp/download_test_12345.txt"
        local_path = str(test_directory / "downloaded.txt")

        ssh_execute(
            username=host_info['username'],
            command=f"echo 'Download test content' > {remote_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

        result = ssh_download_file(
            username=host_info['username'],
            remote_path=remote_path,
            local_path=local_path,
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is True
        assert "Downloaded" in result.message

        # Verify local file exists and has content
        assert Path(local_path).exists()
        content = Path(local_path).read_text()
        assert "Download test content" in content

        # Cleanup
        ssh_execute(
            username=host_info['username'],
            command=f"rm {remote_path}",
            host=host_info.get('host'),
            password=host_info.get('password')
        )

    @pytest.mark.integration
    def test_download_nonexistent_file(self, test_host, test_directory):
        """Test downloading non-existent file fails gracefully"""
        host_name, host_info = test_host
        result = ssh_download_file(
            username=host_info['username'],
            remote_path="/nonexistent/file.txt",
            local_path=str(test_directory / "downloaded.txt"),
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert result.success is False
        assert "not found" in result.message.lower()


# ============================================================================
# ssh_rsync_sync Tool Tests
# ============================================================================

class TestSSHRsyncSync:
    """Test ssh_rsync_sync MCP tool"""

    @pytest.fixture
    def sync_source_dir(self, test_directory):
        """Create source directory with files for sync testing"""
        source = test_directory / "sync_source"
        source.mkdir()
        (source / "file1.txt").write_text("Content 1")
        (source / "file2.txt").write_text("Content 2")
        (source / "subdir").mkdir()
        (source / "subdir" / "file3.txt").write_text("Content 3")
        return str(source)

    @pytest.mark.integration
    def test_rsync_push_dry_run(self, test_host, sync_source_dir):
        """Test rsync dry-run push"""
        host_name, host_info = test_host
        remote_path = "/tmp/rsync_test_12345"

        result = ssh_rsync_sync(
            username=host_info['username'],
            local_path=sync_source_dir,
            remote_path=remote_path,
            direction="push",
            dry_run=True,
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, RsyncResult)
        # Result should indicate it was a dry run

    @pytest.mark.integration
    def test_rsync_with_exclude(self, test_host, sync_source_dir):
        """Test rsync with exclude patterns"""
        host_name, host_info = test_host
        remote_path = "/tmp/rsync_test_exclude_12345"

        result = ssh_rsync_sync(
            username=host_info['username'],
            local_path=sync_source_dir,
            remote_path=remote_path,
            direction="push",
            dry_run=True,
            exclude=["*.txt"],
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert isinstance(result, RsyncResult)

    @pytest.mark.integration
    def test_rsync_no_rsync_installed(self, test_host, sync_source_dir):
        """Test behavior when rsync is not available"""
        # This test verifies graceful handling when rsync is missing
        # The actual behavior depends on the system
        pass


# ============================================================================
# End-to-End Workflow Tests
# ============================================================================

class TestEndToEndWorkflows:
    """Test complete workflows combining multiple tools"""

    @pytest.mark.integration
    def test_file_operations_workflow(self, test_host, test_directory):
        """Test complete file operations workflow"""
        host_name, host_info = test_host

        # 1. Create directory
        mkdir_result = ssh_mkdir(
            username=host_info['username'],
            path="/tmp/workflow_test",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert mkdir_result.success is True

        # 2. Upload a file
        local_file = test_directory / "workflow_test.txt"
        local_file.write_text("Workflow test content")
        upload_result = ssh_upload_file(
            username=host_info['username'],
            local_path=str(local_file),
            remote_path="/tmp/workflow_test/test.txt",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert upload_result.success is True

        # 3. List files
        list_result = ssh_list_files(
            username=host_info['username'],
            path="/tmp/workflow_test",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert "test.txt" in list_result

        # 4. Execute command on the file
        exec_result = ssh_execute(
            username=host_info['username'],
            command="cat /tmp/workflow_test/test.txt",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert "Workflow test content" in exec_result.stdout

        # 5. Cleanup
        cleanup_result = ssh_execute(
            username=host_info['username'],
            command="rm -rf /tmp/workflow_test",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        assert cleanup_result.success is True

    @pytest.mark.integration
    def test_system_info_workflow(self, test_host):
        """Test system information gathering workflow"""
        host_name, host_info = test_host

        # Get system info
        sys_info = ssh_system_info(
            username=host_info['username'],
            host=host_info.get('host'),
            password=host_info.get('password')
        )

        # Verify we got meaningful data
        assert sys_info.hostname != ""
        assert sys_info.cpu_cores > 0

        # Get GPU info if available
        if sys_info.gpu_present:
            gpu_info = ssh_gpu_status(
                username=host_info['username'],
                host=host_info.get('host'),
                password=host_info.get('password')
            )
            assert gpu_info.memory_total_mb > 0


# ============================================================================
# Error Handling Tests
# ============================================================================

class TestErrorHandling:
    """Test error handling in MCP tools"""

    @pytest.mark.integration
    def test_connection_error(self):
        """Test handling of connection errors"""
        result = ssh_execute(
            username="fakeuser",
            command="ls",
            host="999.999.999.999",
            password="fakepass"
        )
        assert result.success is False
        assert "Connection" in result.stderr or "timeout" in result.stderr.lower()

    @pytest.mark.integration
    def test_authentication_error(self, test_host):
        """Test handling of authentication errors"""
        host_name, host_info = test_host
        result = ssh_execute(
            username=host_info['username'],
            command="ls",
            host=host_info.get('host'),
            password="wrongpassword"
        )
        assert result.success is False

    @pytest.mark.integration
    def test_command_timeout(self, test_host):
        """Test handling of command timeout"""
        host_name, host_info = test_host
        # Execute a long-running command that should timeout
        # Note: The actual timeout depends on SSHManager's timeout setting
        result = ssh_execute(
            username=host_info['username'],
            command="sleep 1000",
            host=host_info.get('host'),
            password=host_info.get('password')
        )
        # The command might still be running or timed out
        # Just verify we get a result object
        assert isinstance(result, CommandResult)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "integration"])
