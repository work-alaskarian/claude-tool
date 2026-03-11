# SSH MCP Server - Automated Test Suite

## Overview

This test suite provides comprehensive automated testing for all 8 SSH MCP Server tools. It uses pytest framework and includes tests for normal operations, edge cases, error handling, and data integrity.

## Prerequisites

1. **SSH MCP Server** installed and configured
2. **Config file** at `~/.ssh-remote/config.yaml` with valid SSH credentials
3. **Remote server** accessible via SSH
4. **Python 3.8+** installed

## Installation

```bash
# Install dependencies
pip install -r requirements.txt

# Or install directly
pip install pytest pytest-asyncio pytest-cov pyyaml
```

## Configuration

Ensure your SSH configuration is set up at `~/.ssh-remote/config.yaml`:

```yaml
hosts:
  your-hostname:
    host: 192.168.1.100
    username: your-username
    password: your-password
    port: 22
```

Update the test fixtures in `test_ssh_mcp_tools.py` to use your credentials:

```python
@pytest.fixture
def ssh_execute():
    """Fixture for ssh_execute tool"""
    from mcp_ssh_remote import ssh_execute
    return ssh_execute
```

## Running Tests

### Run All Tests

```bash
pytest test_ssh_mcp_tools.py -v
```

### Run Specific Test Class

```bash
pytest test_ssh_mcp_tools.py::TestSSHExecute -v
```

### Run Specific Test

```bash
pytest test_ssh_mcp_tools.py::TestSSHExecute::test_simple_echo_command -v
```

### Run with Coverage Report

```bash
pytest test_ssh_mcp_tools.py --cov=. --cov-report=html
```

### Run with Detailed Output

```bash
pytest test_ssh_mcp_tools.py -v -s --tb=long
```

## Test Coverage

The test suite covers:

### 1. ssh_execute (7 tests)
- Simple command execution
- User identification (`whoami`)
- Working directory (`pwd`)
- Invalid command error handling
- Non-existent file error handling
- Directory listing

### 2. ssh_gpu_status (5 tests)
- GPU status retrieval
- GPU name format validation
- Memory values consistency
- Utilization range validation
- Temperature range validation

### 3. ssh_system_info (6 tests)
- System information retrieval
- Hostname format validation
- OS information format
- CPU cores validation
- Memory values validation
- Disk values consistency
- GPU detection

### 4. ssh_mkdir (3 tests)
- Single directory creation
- Nested directory creation with parents flag
- Directory permissions validation

### 5. ssh_list_files (4 tests)
- List /tmp directory
- List home directory
- List system directory (/etc)
- List empty directory

### 6. ssh_upload_file (2 tests)
- Upload text file
- Upload file permissions validation

### 7. ssh_download_file (2 tests)
- Download text file
- Round-trip file transfer (upload + download)

### 8. ssh_rsync_sync (2 tests)
- Push sync (skipped if rsync not available)
- Rsync not available error handling

### 9. Configuration (2 tests)
- Config file existence
- Config file valid YAML format

**Total Tests:** 35+

## Expected Results

### All Tests Passing

```
============================= test session starts ==============================
collected 35 items

test_ssh_mcp_tools.py::TestSSHExecute::test_simple_echo_command PASSED
test_ssh_mcp_tools.py::TestSSHExecute::test_whoami_command PASSED
test_ssh_mcp_tools.py::TestSSHExecute::test_pwd_command PASSED
...
test_ssh_mcp_tools.py::TestRsyncSync::test_push_sync SKIPPED (rsync not available)
============================== 34 passed, 1 skipped in 15.23s ==============================
```

### Known Limitations

1. **rsync tests** are skipped on Windows systems without rsync installed
2. **File paths** need to use appropriate format for your OS (Windows: `C:\path`, Unix: `/path`)
3. **Permissions tests** may vary based on remote system configuration

## Continuous Integration

### GitHub Actions Example

```yaml
name: MCP Tools Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: '3.10'
      - name: Install dependencies
        run: |
          pip install -r tests/requirements.txt
      - name: Run tests
        env:
          SSH_HOST: ${{ secrets.SSH_HOST }}
          SSH_USER: ${{ secrets.SSH_USER }}
          SSH_PASSWORD: ${{ secrets.SSH_PASSWORD }}
        run: |
          pytest tests/test_ssh_mcp_tools.py -v
```

## Troubleshooting

### Connection Failures

- Verify SSH credentials in config file
- Check network connectivity to remote host
- Ensure SSH service is running on remote host

### Import Errors

- Ensure MCP tools are properly installed
- Check Python path includes MCP tools directory
- Verify all dependencies are installed

### Test Failures

- Check remote server has necessary tools (nvidia-smi for GPU tests)
- Verify write permissions for upload/download tests
- Ensure sufficient disk space for file operations

## Adding New Tests

To add new tests:

1. Create a new test class or add to existing class
2. Use descriptive test names following `test_<feature>_<scenario>` pattern
3. Include setup/teardown methods for resource cleanup
4. Add assertions to verify expected behavior
5. Document any special requirements or limitations

Example:

```python
def test_my_new_feature(self, ssh_execute):
    """Test description"""
    result = ssh_execute(
        username=self.username,
        command="my_command"
    )
    assert result["success"] is True
    assert "expected_output" in result["stdout"]
```

## Test Reports

After running tests with coverage:

```bash
pytest test_ssh_mcp_tools.py --cov=. --cov-report=html
```

Open `htmlcov/index.html` in a browser to view detailed coverage report.

## Contributing

When adding new MCP tools:

1. Add corresponding test class to this suite
2. Include tests for:
   - Normal operation
   - Error handling
   - Edge cases
   - Data integrity
3. Update this README with new test descriptions
4. Ensure all tests pass before submitting

## License

This test suite is part of the SSH MCP Server project.

## Support

For issues or questions:
- Check the main project documentation
- Review test output for specific error messages
- Verify configuration and prerequisites
