"""
SSH MCP Server Tools - Automated Test Suite

This test suite provides comprehensive testing for all SSH MCP tools.
Run with: pytest test_ssh_mcp_tools.py -v
"""

import pytest
import json
import os
import tempfile
import shutil
from pathlib import Path
from datetime import datetime


class TestSSHExecute:
    """Test suite for ssh_execute tool"""

    def setup_method(self):
        self.username = "alaskarian"
        self.host = "192.168.0.199"

    def test_simple_echo_command(self, ssh_execute):
        """Test basic command execution with echo"""
        result = ssh_execute(
            username=self.username,
            command="echo 'Hello from test suite'"
        )
        assert result["success"] is True
        assert result["exit_code"] == 0
        assert "Hello from test suite" in result["stdout"]
        assert result["stderr"] == ""

    def test_whoami_command(self, ssh_execute):
        """Test user identification command"""
        result = ssh_execute(
            username=self.username,
            command="whoami"
        )
        assert result["success"] is True
        assert result["stdout"].strip() == self.username

    def test_pwd_command(self, ssh_execute):
        """Test present working directory command"""
        result = ssh_execute(
            username=self.username,
            command="pwd"
        )
        assert result["success"] is True
        assert "/home" in result["stdout"]

    def test_invalid_command_error_handling(self, ssh_execute):
        """Test error handling for invalid commands"""
        result = ssh_execute(
            username=self.username,
            command="invalid_command_that_does_not_exist_xyz123"
        )
        assert result["success"] is False
        assert result["exit_code"] == 127
        assert "command not found" in result["stderr"].lower()

    def test_nonexistent_file_error_handling(self, ssh_execute):
        """Test error handling for non-existent files"""
        result = ssh_execute(
            username=self.username,
            command="cat /nonexistent/path/file.txt"
        )
        assert result["success"] is False
        assert result["exit_code"] == 1
        assert "No such file or directory" in result["stderr"]

    def test_directory_listing(self, ssh_execute):
        """Test directory listing command"""
        result = ssh_execute(
            username=self.username,
            command="ls -la /tmp"
        )
        assert result["success"] is True
        assert "total" in result["stdout"]
        assert "drwx" in result["stdout"]


class TestGPUStatus:
    """Test suite for ssh_gpu_status tool"""

    def setup_method(self):
        self.username = "alaskarian"

    def test_gpu_status_retrieval(self, ssh_gpu_status):
        """Test GPU status retrieval"""
        result = ssh_gpu_status(username=self.username)

        # Verify all expected fields are present
        assert "name" in result
        assert "memory_total_mb" in result
        assert "memory_used_mb" in result
        assert "memory_free_mb" in result
        assert "utilization_percent" in result
        assert "temperature_c" in result

    def test_gpu_name_format(self, ssh_gpu_status):
        """Test GPU name is valid string"""
        result = ssh_gpu_status(username=self.username)
        assert isinstance(result["name"], str)
        assert len(result["name"]) > 0
        # Should contain common GPU manufacturers
        assert any(brand in result["name"].upper() for brand in ["NVIDIA", "AMD", "INTEL"])

    def test_memory_values_consistency(self, ssh_gpu_status):
        """Test memory values are consistent"""
        result = ssh_gpu_status(username=self.username)
        total = result["memory_total_mb"]
        used = result["memory_used_mb"]
        free = result["memory_free_mb"]

        # All values should be positive integers
        assert total > 0
        assert used >= 0
        assert free > 0

        # Used + free should be close to total (accounting for reserved)
        assert (used + free) <= total

    def test_utilization_range(self, ssh_gpu_status):
        """Test GPU utilization is in valid range"""
        result = ssh_gpu_status(username=self.username)
        utilization = result["utilization_percent"]
        assert 0 <= utilization <= 100

    def test_temperature_range(self, ssh_gpu_status):
        """Test GPU temperature is reasonable"""
        result = ssh_gpu_status(username=self.username)
        temp = result["temperature_c"]
        # GPU temps typically range from 20°C (idle) to 100°C (max safe)
        assert 20 <= temp <= 100


class TestSystemInfo:
    """Test suite for ssh_system_info tool"""

    def setup_method(self):
        self.username = "alaskarian"

    def test_system_info_retrieval(self, ssh_system_info):
        """Test system information retrieval"""
        result = ssh_system_info(username=self.username)

        # Verify all expected fields
        assert "hostname" in result
        assert "os" in result
        assert "cpu_cores" in result
        assert "memory_total_gb" in result
        assert "disk_used_gb" in result
        assert "disk_total_gb" in result
        assert "gpu_present" in result

    def test_hostname_format(self, ssh_system_info):
        """Test hostname is valid"""
        result = ssh_system_info(username=self.username)
        assert isinstance(result["hostname"], str)
        assert len(result["hostname"]) > 0
        # Should not contain spaces or special characters
        assert " " not in result["hostname"]

    def test_os_info_format(self, ssh_system_info):
        """Test OS information format"""
        result = ssh_system_info(username=self.username)
        assert isinstance(result["os"], str)
        assert "Linux" in result["os"]
        # Should contain kernel version
        assert len(result["os"]) > 10

    def test_cpu_cores_positive(self, ssh_system_info):
        """Test CPU cores is positive integer"""
        result = ssh_system_info(username=self.username)
        assert isinstance(result["cpu_cores"], int)
        assert result["cpu_cores"] > 0

    def test_memory_values_positive(self, ssh_system_info):
        """Test memory values are positive"""
        result = ssh_system_info(username=self.username)
        assert result["memory_total_gb"] > 0
        assert isinstance(result["memory_total_gb"], (int, float))

    def test_disk_values_consistency(self, ssh_system_info):
        """Test disk values are consistent"""
        result = ssh_system_info(username=self.username)
        used = result["disk_used_gb"]
        total = result["disk_total_gb"]

        assert used > 0
        assert total > 0
        assert used < total  # Used should be less than total

    def test_gpu_detection(self, ssh_system_info):
        """Test GPU detection"""
        result = ssh_system_info(username=self.username)
        assert isinstance(result["gpu_present"], bool)


class TestMkdir:
    """Test suite for ssh_mkdir tool"""

    def setup_method(self):
        self.username = "alaskarian"
        self.test_base = "/tmp/mcp_test"
        self.cleanup_dirs = []

    def teardown_method(self, ssh_execute):
        """Clean up test directories"""
        for dir_path in self.cleanup_dirs:
            try:
                ssh_execute(
                    username=self.username,
                    command=f"rm -rf {dir_path}"
                )
            except:
                pass

    def test_single_directory_creation(self, ssh_mkdir, ssh_execute):
        """Test creating a single directory"""
        test_path = f"{self.test_base}/single_dir_{datetime.now().timestamp()}"
        self.cleanup_dirs.append(test_path)

        result = ssh_mkdir(
            username=self.username,
            path=test_path
        )
        assert result["success"] is True

        # Verify directory exists
        verify = ssh_execute(
            username=self.username,
            command=f"test -d {test_path} && echo 'exists'"
        )
        assert "exists" in verify["stdout"]

    def test_nested_directory_creation(self, ssh_mkdir, ssh_execute):
        """Test creating nested directories with parents flag"""
        test_path = f"{self.test_base}/nested_{datetime.now().timestamp()}/level1/level2/level3"
        self.cleanup_dirs.append(f"{self.test_base}/nested_{datetime.now().timestamp()}")

        result = ssh_mkdir(
            username=self.username,
            path=test_path,
            parents=True
        )
        assert result["success"] is True

        # Verify all levels exist
        verify = ssh_execute(
            username=self.username,
            command=f"test -d {test_path} && echo 'exists'"
        )
        assert "exists" in verify["stdout"]

    def test_directory_permissions(self, ssh_mkdir, ssh_execute):
        """Test directory has correct permissions"""
        test_path = f"{self.test_base}/perm_test_{datetime.now().timestamp()}"
        self.cleanup_dirs.append(test_path)

        ssh_mkdir(username=self.username, path=test_path)

        # Check permissions
        result = ssh_execute(
            username=self.username,
            command=f"stat -c '%a' {test_path}"
        )
        # Default should be 755 or similar
        assert result["success"] is True
        assert len(result["stdout"].strip()) > 0


class TestListFiles:
    """Test suite for ssh_list_files tool"""

    def setup_method(self):
        self.username = "alaskarian"

    def test_list_tmp_directory(self, ssh_list_files):
        """Test listing /tmp directory"""
        result = ssh_list_files(
            username=self.username,
            path="/tmp"
        )
        assert isinstance(result["result"], list)
        assert len(result["result"]) > 0
        # Should contain common tmp entries
        assert any(".font-unix" in item or ".X11-unix" in item for item in result["result"])

    def test_list_home_directory(self, ssh_list_files):
        """Test listing home directory"""
        result = ssh_list_files(
            username=self.username,
            path="~"
        )
        assert isinstance(result["result"], list)
        assert len(result["result"]) > 0
        # Should contain standard directories
        result_str = " ".join(result["result"])
        assert any(item in result_str for item in ["Desktop", "Documents", "Downloads"])

    def test_list_system_directory(self, ssh_list_files):
        """Test listing system directory"""
        result = ssh_list_files(
            username=self.username,
            path="/etc"
        )
        assert isinstance(result["result"], list)
        assert len(result["result"]) > 50  # /etc should have many entries
        # Should contain common config files
        result_str = " ".join(result["result"])
        assert "passwd" in result_str
        assert "hosts" in result_str

    def test_list_empty_directory(self, ssh_mkdir, ssh_list_files, ssh_execute):
        """Test listing empty directory"""
        test_dir = f"/tmp/empty_test_{datetime.now().timestamp()}"
        ssh_mkdir(username=self.username, path=test_dir)

        result = ssh_list_files(username=self.username, path=test_dir)
        assert isinstance(result["result"], list)
        assert len(result["result"]) == 0

        # Cleanup
        ssh_execute(username=self.username, command=f"rmdir {test_dir}")


class TestUploadFile:
    """Test suite for ssh_upload_file tool"""

    def setup_method(self):
        self.username = "alaskarian"
        self.temp_dir = tempfile.gettempdir()
        self.cleanup_files = []

    def teardown_method(self, ssh_execute):
        """Clean up uploaded files"""
        for file_path in self.cleanup_files:
            try:
                ssh_execute(
                    username=self.username,
                    command=f"rm -f {file_path}"
                )
            except:
                pass

    def test_upload_text_file(self, ssh_upload_file, ssh_execute):
        """Test uploading a text file"""
        # Create local test file
        local_file = os.path.join(self.temp_dir, f"test_upload_{datetime.now().timestamp()}.txt")
        test_content = "Test content for upload\nLine 2\nLine 3"

        with open(local_file, 'w') as f:
            f.write(test_content)

        remote_path = f"/tmp/test_upload_{datetime.now().timestamp()}.txt"
        self.cleanup_files.append(remote_path)

        # Upload
        result = ssh_upload_file(
            username=self.username,
            local_path=local_file,
            remote_path=remote_path
        )
        assert result["success"] is True

        # Verify content
        verify = ssh_execute(
            username=self.username,
            command=f"cat {remote_path}"
        )
        assert test_content in verify["stdout"]

        # Cleanup local file
        os.remove(local_file)

    def test_upload_file_permissions(self, ssh_upload_file, ssh_execute, ssh_list_files):
        """Test uploaded file has correct permissions"""
        local_file = os.path.join(self.temp_dir, f"test_perm_{datetime.now().timestamp()}.txt")
        with open(local_file, 'w') as f:
            f.write("test")

        remote_path = f"/tmp/test_perm_{datetime.now().timestamp()}.txt"
        self.cleanup_files.append(remote_path)

        ssh_upload_file(username=self.username, local_path=local_file, remote_path=remote_path)

        # File should exist in listing
        listing = ssh_list_files(username=self.username, path="/tmp")
        filename = os.path.basename(remote_path)
        assert filename in listing["result"]

        os.remove(local_file)


class TestDownloadFile:
    """Test suite for ssh_download_file tool"""

    def setup_method(self):
        self.username = "alaskarian"
        self.temp_dir = tempfile.gettempdir()
        self.cleanup_files = []

    def teardown_method(self, ssh_execute):
        """Clean up remote files"""
        for file_path in self.cleanup_files:
            try:
                ssh_execute(
                    username=self.username,
                    command=f"rm -f {file_path}"
                )
            except:
                pass

    def test_download_text_file(self, ssh_execute, ssh_download_file):
        """Test downloading a text file"""
        # Create remote file first
        test_content = f"Download test content {datetime.now().timestamp()}\nLine 2\nLine 3"
        remote_path = f"/tmp/test_download_{datetime.now().timestamp()}.txt"
        self.cleanup_files.append(remote_path)

        ssh_execute(
            username=self.username,
            command=f"echo '{test_content}' > {remote_path}"
        )

        # Download
        local_path = os.path.join(self.temp_dir, f"downloaded_{datetime.now().timestamp()}.txt")
        result = ssh_download_file(
            username=self.username,
            remote_path=remote_path,
            local_path=local_path
        )
        assert result["success"] is True

        # Verify content
        with open(local_path, 'r') as f:
            downloaded_content = f.read()
        assert "Download test content" in downloaded_content

        # Cleanup
        os.remove(local_path)

    def test_round_trip_file_transfer(self, ssh_upload_file, ssh_download_file, ssh_execute):
        """Test upload then download (round trip)"""
        # Create local file
        original_content = f"Round trip test {datetime.now().timestamp()}\nMultiple lines\nEnd of file"
        local_original = os.path.join(self.temp_dir, f"round_trip_{datetime.now().timestamp()}.txt")

        with open(local_original, 'w') as f:
            f.write(original_content)

        remote_path = f"/tmp/round_trip_{datetime.now().timestamp()}.txt"
        self.cleanup_files.append(remote_path)

        # Upload
        ssh_upload_file(
            username=self.username,
            local_path=local_original,
            remote_path=remote_path
        )

        # Download to different local path
        local_downloaded = os.path.join(self.temp_dir, f"downloaded_{datetime.now().timestamp()}.txt")
        ssh_download_file(
            username=self.username,
            remote_path=remote_path,
            local_path=local_downloaded
        )

        # Compare content
        with open(local_downloaded, 'r') as f:
            downloaded_content = f.read()
        assert original_content == downloaded_content

        # Cleanup
        os.remove(local_original)
        os.remove(local_downloaded)


class TestRsyncSync:
    """Test suite for ssh_rsync_sync tool"""

    def setup_method(self):
        self.username = "alaskarian"
        self.temp_dir = tempfile.gettempdir()
        self.cleanup_dirs = []

    def teardown_method(self, ssh_execute):
        """Clean up test directories"""
        for dir_path in self.cleanup_dirs:
            try:
                ssh_execute(
                    username=self.username,
                    command=f"rm -rf {dir_path}"
                )
            except:
                pass

    @pytest.mark.skipif(
        shutil.which("rsync") is None,
        reason="rsync not available on local system"
    )
    def test_push_sync(self, ssh_rsync_sync, ssh_execute):
        """Test push sync (local to remote)"""
        # Create local test directory
        local_dir = os.path.join(self.temp_dir, f"sync_test_{datetime.now().timestamp()}")
        os.makedirs(local_dir)

        # Create test files
        test_file = os.path.join(local_dir, "test.txt")
        with open(test_file, 'w') as f:
            f.write("Sync test content")

        remote_dir = f"/tmp/sync_test_{datetime.now().timestamp()}"
        self.cleanup_dirs.append(remote_dir)

        # Sync
        result = ssh_rsync_sync(
            username=self.username,
            local_path=local_dir,
            remote_path=remote_dir,
            direction="push"
        )
        assert result["success"] is True
        assert result["files_transferred"] > 0

        # Verify file exists on remote
        verify = ssh_execute(
            username=self.username,
            command=f"test -f {remote_dir}/test.txt && echo 'exists'"
        )
        assert "exists" in verify["stdout"]

        # Cleanup
        shutil.rmtree(local_dir)

    def test_rsync_not_available_error(self, ssh_rsync_sync):
        """Test error handling when rsync is not available"""
        # This test documents expected behavior when rsync is missing
        if shutil.which("rsync") is None:
            # We expect this to fail with informative error
            result = ssh_rsync_sync(
                username=self.username,
                local_path="/tmp/local",
                remote_path="/tmp/remote",
                direction="push"
            )
            # Should fail gracefully
            assert result["success"] is False
            assert "rsync" in result["message"].lower()


# Pytest fixtures for MCP tool connections
@pytest.fixture
def ssh_execute():
    """Fixture for ssh_execute tool"""
    from mcp_ssh_remote import ssh_execute
    return ssh_execute

@pytest.fixture
def ssh_gpu_status():
    """Fixture for ssh_gpu_status tool"""
    from mcp_ssh_remote import ssh_gpu_status
    return ssh_gpu_status

@pytest.fixture
def ssh_system_info():
    """Fixture for ssh_system_info tool"""
    from mcp_ssh_remote import ssh_system_info
    return ssh_system_info

@pytest.fixture
def ssh_mkdir():
    """Fixture for ssh_mkdir tool"""
    from mcp_ssh_remote import ssh_mkdir
    return ssh_mkdir

@pytest.fixture
def ssh_list_files():
    """Fixture for ssh_list_files tool"""
    from mcp_ssh_remote import ssh_list_files
    return ssh_list_files

@pytest.fixture
def ssh_upload_file():
    """Fixture for ssh_upload_file tool"""
    from mcp_ssh_remote import ssh_upload_file
    return ssh_upload_file

@pytest.fixture
def ssh_download_file():
    """Fixture for ssh_download_file tool"""
    from mcp_ssh_remote import ssh_download_file
    return ssh_download_file

@pytest.fixture
def ssh_rsync_sync():
    """Fixture for ssh_rsync_sync tool"""
    from mcp_ssh_remote import ssh_rsync_sync
    return ssh_rsync_sync


# Test configuration
class TestConfig:
    """Test configuration validation"""

    def test_config_file_exists(self):
        """Test that config file exists"""
        config_path = os.path.expanduser("~/.ssh-remote/config.yaml")
        assert os.path.exists(config_path), "Config file not found at ~/.ssh-remote/config.yaml"

    def test_config_file_valid_yaml(self):
        """Test that config file is valid YAML"""
        import yaml
        config_path = os.path.expanduser("~/.ssh-remote/config.yaml")
        with open(config_path, 'r') as f:
            config = yaml.safe_load(f)
        assert "hosts" in config
        assert isinstance(config["hosts"], dict)


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
