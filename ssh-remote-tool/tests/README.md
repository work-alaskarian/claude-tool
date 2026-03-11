# SSH MCP Server Tests

This directory contains the test suite for the SSH MCP Server project.

## Test Files

### MCP Server Tests
- `test_mcp_server.py` - Comprehensive MCP server tool tests
- `test_mcp_stdio.py` - STDIO transport tests
- `test_mcp_list_tools.py` - Tool listing verification

### File Transfer Tests
- `test_file_transfer.py` - Upload and download functionality tests

## Running Tests

```bash
# Run all tests
pytest

# Run specific test file
pytest test_mcp_server.py

# Run with verbose output
pytest -v

# Run with coverage
pytest --cov=../working
```

## Test Configuration

Tests require a configured SSH server in `~/.ssh-remote/config.yaml`. See `../docs/TEST_IN_NEW_SESSION.md` for setup instructions.

## Test Coverage

The test suite covers:
- Command execution (simple and complex)
- GPU status parsing and validation
- System information gathering
- Directory creation and file listing
- File upload and download operations
- Configuration management
- Connection reuse from saved config
