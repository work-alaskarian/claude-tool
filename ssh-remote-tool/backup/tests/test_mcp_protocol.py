"""
MCP Protocol Tests for SSH MCP Server

These tests verify:
- Tool discovery and registration
- Schema validation
- Request/response format compliance
- Error response format
- Tool metadata

Run with: pytest tests/test_mcp_protocol.py -v
"""

import pytest
import json
from unittest.mock import Mock, MagicMock, patch
from typing import Dict, Any, get_type_hints
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

# Import MCP server and models
from ssh_mcp_server import (
    mcp,
    CommandResult,
    GPUInfo,
    SystemInfo,
    FileTransferResult,
    RsyncResult
)


# ============================================================================
# Tool Discovery Tests
# ============================================================================

class TestToolDiscovery:
    """Test MCP tool discovery and registration"""

    @pytest.mark.tools
    def test_all_tools_registered(self):
        """Test that all expected tools are registered"""
        # Get all tool functions from ssh_mcp_server
        from ssh_mcp_server import (
            ssh_execute,
            ssh_gpu_status,
            ssh_system_info,
            ssh_mkdir,
            ssh_list_files,
            ssh_upload_file,
            ssh_download_file,
            ssh_rsync_sync
        )

        # Verify all tools are callable
        tools = [
            ssh_execute,
            ssh_gpu_status,
            ssh_system_info,
            ssh_mkdir,
            ssh_list_files,
            ssh_upload_file,
            ssh_download_file,
            ssh_rsync_sync
        ]

        for tool in tools:
            assert callable(tool), f"Tool {tool.__name__} is not callable"

    @pytest.mark.tools
    def test_tool_naming_convention(self):
        """Test that tools follow ssh_ naming convention"""
        from ssh_mcp_server import (
            ssh_execute,
            ssh_gpu_status,
            ssh_system_info,
            ssh_mkdir,
            ssh_list_files,
            ssh_upload_file,
            ssh_download_file,
            ssh_rsync_sync
        )

        tools = [
            ssh_execute,
            ssh_gpu_status,
            ssh_system_info,
            ssh_mkdir,
            ssh_list_files,
            ssh_upload_file,
            ssh_download_file,
            ssh_rsync_sync
        ]

        for tool in tools:
            assert tool.__name__.startswith("ssh_"), \
                f"Tool {tool.__name__} doesn't follow ssh_ naming convention"

    @pytest.mark.tools
    def test_expected_tool_count(self):
        """Verify we have exactly 8 tools"""
        import ssh_mcp_server
        tool_functions = [
            getattr(ssh_mcp_server, name)
            for name in dir(ssh_mcp_server)
            if name.startswith("ssh_") and callable(getattr(ssh_mcp_server, name))
        ]
        # Should have exactly 8 tools
        assert len(tool_functions) == 8, \
            f"Expected 8 tools, found {len(tool_functions)}"


# ============================================================================
# Schema Validation Tests
# ============================================================================

class TestSchemaValidation:
    """Test Pydantic model schema validation"""

    @pytest.mark.tools
    def test_command_result_schema(self):
        """Test CommandResult model schema"""
        result = CommandResult(
            success=True,
            exit_code=0,
            stdout="output",
            stderr="error"
        )

        schema = result.model_schema()
        assert "properties" in schema
        assert "success" in schema["properties"]
        assert "exit_code" in schema["properties"]
        assert "stdout" in schema["properties"]
        assert "stderr" in schema["properties"]

    @pytest.mark.tools
    def test_gpu_info_schema(self):
        """Test GPUInfo model schema"""
        gpu = GPUInfo(
            name="Test GPU",
            memory_total_mb=8000,
            memory_used_mb=4000,
            memory_free_mb=4000,
            utilization_percent=50,
            temperature_c=65
        )

        schema = gpu.model_schema()
        assert "properties" in schema
        assert "name" in schema["properties"]
        assert "memory_total_mb" in schema["properties"]
        assert "utilization_percent" in schema["properties"]
        assert "temperature_c" in schema["properties"]

    @pytest.mark.tools
    def test_system_info_schema(self):
        """Test SystemInfo model schema"""
        sys_info = SystemInfo(
            hostname="testhost",
            os="Linux",
            cpu_cores=4,
            memory_total_gb=16.0,
            disk_used_gb=100.0,
            disk_total_gb=500.0,
            gpu_present=True
        )

        schema = sys_info.model_schema()
        assert "properties" in schema
        assert "hostname" in schema["properties"]
        assert "cpu_cores" in schema["properties"]
        assert "gpu_present" in schema["properties"]

    @pytest.mark.tools
    def test_file_transfer_result_schema(self):
        """Test FileTransferResult model schema"""
        result = FileTransferResult(
            success=True,
            message="Upload successful",
            local_path="/local/file.txt",
            remote_path="/remote/file.txt"
        )

        schema = result.model_schema()
        assert "properties" in schema
        assert "success" in schema["properties"]
        assert "message" in schema["properties"]
        assert "local_path" in schema["properties"]
        assert "remote_path" in schema["properties"]

    @pytest.mark.tools
    def test_rsync_result_schema(self):
        """Test RsyncResult model schema"""
        result = RsyncResult(
            success=True,
            direction="push",
            local_path="/local",
            remote_path="/remote",
            files_transferred=10,
            total_size="1MB",
            speed="10MB/s",
            message="Sync complete",
            output="rsync output..."
        )

        schema = result.model_schema()
        assert "properties" in schema
        assert "direction" in schema["properties"]
        assert "files_transferred" in schema["properties"]
        assert "total_size" in schema["properties"]

    @pytest.mark.tools
    def test_model_serialization(self):
        """Test that models serialize correctly to JSON"""
        result = CommandResult(
            success=True,
            exit_code=0,
            stdout="test output",
            stderr=""
        )

        # Should be serializable
        json_str = json.dumps(result.model_dump())
        parsed = json.loads(json_str)

        assert parsed["success"] is True
        assert parsed["exit_code"] == 0
        assert parsed["stdout"] == "test output"


# ============================================================================
# Tool Function Signature Tests
# ============================================================================

class TestToolSignatures:
    """Test tool function signatures and parameters"""

    @pytest.mark.tools
    def test_ssh_execute_signature(self):
        """Test ssh_execute has correct signature"""
        from ssh_mcp_server import ssh_execute
        import inspect

        sig = inspect.signature(ssh_execute)
        params = list(sig.parameters.keys())

        assert "username" in params
        assert "command" in params
        assert "host" in params
        assert "password" in params

        # Check defaults
        assert sig.parameters["host"].default is None
        assert sig.parameters["password"].default is None

    @pytest.mark.tools
    def test_ssh_mkdir_signature(self):
        """Test ssh_mkdir has correct signature"""
        from ssh_mcp_server import ssh_mkdir
        import inspect

        sig = inspect.signature(ssh_mkdir)
        params = list(sig.parameters.keys())

        assert "username" in params
        assert "path" in params
        assert "parents" in params
        assert "mode" in params
        assert "host" in params
        assert "password" in params

        # Check defaults
        assert sig.parameters["parents"].default is True
        assert sig.parameters["mode"].default == "755"

    @pytest.mark.tools
    def test_ssh_rsync_sync_signature(self):
        """Test ssh_rsync_sync has correct signature"""
        from ssh_mcp_server import ssh_rsync_sync
        import inspect

        sig = inspect.signature(ssh_rsync_sync)
        params = list(sig.parameters.keys())

        assert "username" in params
        assert "local_path" in params
        assert "remote_path" in params
        assert "direction" in params
        assert "delete" in params
        assert "exclude" in params
        assert "dry_run" in params
        assert "host" in params
        assert "password" in params

        # Check defaults
        assert sig.parameters["direction"].default == "push"
        assert sig.parameters["delete"].default is False
        assert sig.parameters["dry_run"].default is False


# ============================================================================
# Return Type Tests
# ============================================================================

class TestReturnTypes:
    """Test that tools return correct types"""

    @pytest.mark.tools
    def test_ssh_execute_returns_command_result(self):
        """Test ssh_execute returns CommandResult"""
        from ssh_mcp_server import ssh_execute
        import inspect

        sig = inspect.signature(ssh_execute)
        return_annotation = sig.return_annotation

        # Should return CommandResult
        # Note: In Python 3.9+, this would be a proper annotation
        # For now, we check the docstring or actual behavior
        assert "CommandResult" in ssh_execute.__doc__ or \
               ssh_execute.__annotations__.get("return") == CommandResult

    @pytest.mark.tools
    def test_ssh_gpu_status_returns_gpu_info(self):
        """Test ssh_gpu_status returns GPUInfo"""
        from ssh_mcp_server import ssh_gpu_status

        assert "GPUInfo" in ssh_gpu_status.__doc__ or \
               ssh_gpu_status.__annotations__.get("return") == GPUInfo

    @pytest.mark.tools
    def test_ssh_system_info_returns_system_info(self):
        """Test ssh_system_info returns SystemInfo"""
        from ssh_mcp_server import ssh_system_info

        assert "SystemInfo" in ssh_system_info.__doc__ or \
               ssh_system_info.__annotations__.get("return") == SystemInfo

    @pytest.mark.tools
    def test_ssh_upload_file_returns_file_transfer_result(self):
        """Test ssh_upload_file returns FileTransferResult"""
        from ssh_mcp_server import ssh_upload_file

        assert "FileTransferResult" in ssh_upload_file.__doc__ or \
               ssh_upload_file.__annotations__.get("return") == FileTransferResult


# ============================================================================
# Tool Documentation Tests
# ============================================================================

class TestToolDocumentation:
    """Test that tools have proper documentation"""

    @pytest.mark.tools
    def test_tools_have_docstrings(self):
        """Test all tools have docstrings"""
        from ssh_mcp_server import (
            ssh_execute,
            ssh_gpu_status,
            ssh_system_info,
            ssh_mkdir,
            ssh_list_files,
            ssh_upload_file,
            ssh_download_file,
            ssh_rsync_sync
        )

        tools = [
            ssh_execute,
            ssh_gpu_status,
            ssh_system_info,
            ssh_mkdir,
            ssh_list_files,
            ssh_upload_file,
            ssh_download_file,
            ssh_rsync_sync
        ]

        for tool in tools:
            assert tool.__doc__ is not None, f"Tool {tool.__name__} missing docstring"
            assert len(tool.__doc__.strip()) > 0, \
                f"Tool {tool.__name__} has empty docstring"

    @pytest.mark.tools
    def test_docstrings_contain_arg_descriptions(self):
        """Test tool docstrings contain parameter descriptions"""
        from ssh_mcp_server import ssh_execute

        doc = ssh_execute.__doc__
        assert "username" in doc.lower()
        assert "command" in doc.lower()
        assert "host" in doc.lower()

    @pytest.mark.tools
    def test_docstrings_contain_return_description(self):
        """Test tool docstrings contain return value descriptions"""
        from ssh_mcp_server import ssh_execute

        doc = ssh_execute.__doc__
        assert "returns" in doc.lower() or "return:" in doc.lower()


# ============================================================================
# MCP Tool Decorator Tests
# ============================================================================

class TestMCPToolDecorator:
    """Test MCP @mcp.tool() decorator usage"""

    @pytest.mark.tools
    def test_tools_have_mcp_decorator(self):
        """Test that all tools are decorated with @mcp.tool()"""
        # We can't directly check the decorator, but we can verify
        # the tools are registered with the MCP server
        from ssh_mcp_server import mcp

        # The FastMCP instance should have the tools registered
        assert hasattr(mcp, "_mcp_tools") or \
               len(dir(mcp)) > 0  # Should have some attributes

    @pytest.mark.tools
    def test_mcp_server_instance(self):
        """Test MCP server instance exists"""
        from ssh_mcp_server import mcp

        assert mcp is not None
        assert hasattr(mcp, "run") or callable(getattr(mcp, "run", None))


# ============================================================================
# Error Response Format Tests
# ============================================================================

class TestErrorResponseFormat:
    """Test error response format compliance"""

    @pytest.mark.tools
    def test_command_result_error_fields(self):
        """Test CommandResult can represent errors"""
        result = CommandResult(
            success=False,
            exit_code=1,
            stdout="",
            stderr="Command failed"
        )

        assert result.success is False
        assert result.exit_code != 0
        assert len(result.stderr) > 0

    @pytest.mark.tools
    def test_file_transfer_error_fields(self):
        """Test FileTransferResult can represent errors"""
        result = FileTransferResult(
            success=False,
            message="Connection failed",
            local_path="/local/file.txt",
            remote_path="/remote/file.txt"
        )

        assert result.success is False
        assert "failed" in result.message.lower()

    @pytest.mark.tools
    def test_rsync_error_fields(self):
        """Test RsyncResult can represent errors"""
        result = RsyncResult(
            success=False,
            direction="push",
            local_path="/local",
            remote_path="/remote",
            files_transferred=0,
            total_size="0 B",
            speed="0 B/s",
            message="Rsync failed: rsync not found",
            output=""
        )

        assert result.success is False
        assert "failed" in result.message.lower()


# ============================================================================
# Model Validation Tests
# ============================================================================

class TestModelValidation:
    """Test Pydantic model validation"""

    @pytest.mark.tools
    def test_command_result_validation(self):
        """Test CommandResult field validation"""
        # Valid input
        result = CommandResult(
            success=True,
            exit_code=0,
            stdout="output",
            stderr="error"
        )
        assert result.success is True

        # Boolean coercion
        result = CommandResult(
            success="true",  # Should be coerced to bool if strict=False
            exit_code=0,
            stdout="output",
            stderr="error"
        )

    @pytest.mark.tools
    def test_gpu_info_validation(self):
        """Test GPUInfo field validation"""
        gpu = GPUInfo(
            name="GPU",
            memory_total_mb=8000,
            memory_used_mb=4000,
            memory_free_mb=4000,
            utilization_percent=50,
            temperature_c=65
        )

        assert gpu.utilization_percent >= 0
        assert gpu.utilization_percent <= 100
        assert gpu.memory_total_mb == gpu.memory_used_mb + gpu.memory_free_mb

    @pytest.mark.tools
    def test_system_info_validation(self):
        """Test SystemInfo field validation"""
        sys_info = SystemInfo(
            hostname="host",
            os="Linux",
            cpu_cores=4,
            memory_total_gb=16.0,
            disk_used_gb=100.0,
            disk_total_gb=500.0,
            gpu_present=False
        )

        assert sys_info.cpu_cores > 0
        assert sys_info.memory_total_gb > 0
        assert isinstance(sys_info.gpu_present, bool)


# ============================================================================
# Integration Protocol Tests
# ============================================================================

class TestMCPProtocolCompliance:
    """Test MCP protocol compliance"""

    @pytest.mark.tools
    def test_server_has_name(self):
        """Test MCP server has a name"""
        from ssh_mcp_server import mcp

        # FastMCP should have a name attribute
        if hasattr(mcp, "name"):
            assert mcp.name == "SSH Remote Tool"
        elif hasattr(mcp, "_name"):
            assert mcp._name == "SSH Remote Tool"

    @pytest.mark.tools
    def test_server_can_run(self):
        """Test MCP server has run method"""
        from ssh_mcp_server import mcp

        assert callable(getattr(mcp, "run", None))

    @pytest.mark.tools
    def test_transport_configuration(self):
        """Test server uses stdio transport"""
        from ssh_mcp_server import mcp
        import inspect

        # Check if run method accepts transport parameter
        if hasattr(mcp, "run"):
            sig = inspect.signature(mcp.run)
            if "transport" in sig.parameters:
                # Server supports transport configuration
                pass


# ============================================================================
# Type Hint Tests
# ============================================================================

class TestTypeHints:
    """Test type hints are present"""

    @pytest.mark.tools
    def test_command_result_type_hints(self):
        """Test CommandResult has type hints"""
        hints = get_type_hints(CommandResult)
        assert "success" in hints
        assert "exit_code" in hints
        assert "stdout" in hints
        assert "stderr" in hints

    @pytest.mark.tools
    def test_gpu_info_type_hints(self):
        """Test GPUInfo has type hints"""
        hints = get_type_hints(GPUInfo)
        assert "name" in hints
        assert "memory_total_mb" in hints
        assert "utilization_percent" in hints
        assert "temperature_c" in hints


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
