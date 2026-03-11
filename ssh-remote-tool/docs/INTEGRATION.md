# SSH MCP Server - Integration Guide

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [Integration Options](#integration-options)
3. [Claude Desktop Integration](#claude-desktop-integration)
4. [Claude CLI Integration](#claude-cli-integration)
5. [Programmatic Integration](#programmatic-integration)
6. [Custom Tool Development](#custom-tool-development)
7. [Testing Integration](#testing-integration)
8. [Deployment](#deployment)

---

## Overview

The SSH MCP Server can be integrated in multiple ways:

1. **Claude Desktop** - Native desktop application integration
2. **Claude CLI** - Command-line interface integration
3. **Programmatic** - Direct Python API usage
4. **Custom Tools** - Extend with custom MCP tools

### Integration Comparison

| Integration Type | Use Case | Complexity | Maintenance |
|-----------------|----------|------------|-------------|
| **Claude Desktop** | GUI users, daily tasks | Low | Automatic |
| **Claude CLI** | Terminal users, scripts | Low | Automatic |
| **Programmatic** | Python applications | Medium | Manual |
| **Custom Tools** | Extended functionality | High | Manual |

---

## Integration Options

### Option 1: Claude Desktop (Recommended)

**Best for:** Interactive use, visual interface, non-technical users

**Pros:**
- Native GUI integration
- Automatic tool discovery
- Persistent connections
- User-friendly

**Cons:**
- Requires Claude Desktop
- Limited automation
- Desktop-only

**Setup:** See [Claude Desktop Integration](#claude-desktop-integration)

### Option 2: Claude CLI

**Best for:** Terminal users, automation, scripts

**Pros:**
- Command-line interface
- Scriptable
- Cross-platform
- Works with existing workflows

**Cons:**
- Requires CLI installation
- Text-only interface

**Setup:** See [Claude CLI Integration](#claude-cli-integration)

### Option 3: Programmatic

**Best for:** Python applications, custom integrations

**Pros:**
- Full control
- Custom workflows
- Embedded in applications

**Cons:**
- Requires Python knowledge
- Manual maintenance

**Setup:** See [Programmatic Integration](#programmatic-integration)

---

## Claude Desktop Integration

### Prerequisites

- Claude Desktop installed
- Python 3.8+ installed
- SSH access to remote servers

### Configuration

#### Windows

**Configuration file location:** `%APPDATA%\Claude\claude_desktop_config.json`

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python",
      "args": [
        "C:\\Users\\YourName\\Documents\\ssh-remote-tool\\ssh_mcp_server.py"
      ],
      "env": {
        "PYTHONPATH": "C:\\Users\\YourName\\Documents\\ssh-remote-tool"
      }
    }
  }
}
```

#### macOS

**Configuration file location:** `~/Library/Application Support/Claude/claude_desktop_config.json`

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python3",
      "args": [
        "/Users/YourName/ssh-remote-tool/ssh_mcp_server.py"
      ],
      "env": {
        "PYTHONPATH": "/Users/YourName/ssh-remote-tool"
      }
    }
  }
}
```

### Automated Setup

Use the provided setup script:

```bash
python setup_claude.py
```

This script:
1. Detects the correct configuration file location
2. Backs up existing configuration
3. Adds the SSH MCP server configuration
4. Validates the configuration

### Verification

1. **Restart Claude Desktop**

2. **Check for SSH tools:**
   - Open Claude Desktop
   - Start a new conversation
   - Type: "What tools do you have access to?"
   - SSH tools should be listed

3. **Test connection:**
   ```
   Can you execute 'whoami' on myserver?
   ```

### Usage Examples

**Execute commands:**
```
Run 'ls -la /tmp' on myserver
```

**Check GPU:**
```
What's the GPU status on my training server?
```

**File operations:**
```
Upload config.txt to /home/user/ on myserver
```

**System info:**
```
Get system information for production server
```

---

## Claude CLI Integration

### Prerequisites

- Claude CLI installed
- Python 3.8+ installed
- SSH access to remote servers

### Configuration

The Claude CLI uses the same configuration file as Claude Desktop. No additional configuration is required.

### Verification

```bash
# Test Claude CLI
claude

# In the conversation, test SSH tools:
# Can you execute 'whoami' on myserver?
```

### Usage Examples

```bash
# Start Claude CLI
claude

# Use SSH tools naturally:
> Execute 'df -h' on myserver
> Check GPU status on training server
> Download /var/log/app.log to my local machine
```

---

## Programmatic Integration

### Direct Python Import

Use the SSH manager directly in Python applications:

```python
from ssh_manager import SSHManager
from config import ConfigManager

# Load configuration
config = ConfigManager()
host_info = config.get_host('myserver')

# Create SSH connection
ssh = SSHManager(
    host=host_info['host'],
    username=host_info['username'],
    password=host_info['password'],
    port=host_info.get('port', 22)
)

# Connect
success, message = ssh.connect()
if not success:
    print(f"Connection failed: {message}")
    exit(1)

try:
    # Execute command
    exit_code, stdout, stderr = ssh.execute_command('whoami')
    print(f"Output: {stdout}")

    # Upload file
    success, message = ssh.upload_file('local.txt', '/remote/file.txt')
    print(f"Upload: {message}")

    # Download file
    success, message = ssh.download_file('/remote/file.txt', 'local.txt')
    print(f"Download: {message}")

finally:
    ssh.close()
```

### Context Manager Usage

Use context managers for automatic cleanup:

```python
from ssh_manager import SSHManager

with SSHManager('192.168.1.100', 'user', 'pass') as ssh:
    # Commands
    exit_code, stdout, stderr = ssh.execute_command('ls -la')
    print(stdout)

    # File operations
    ssh.upload_file('local.txt', '/remote/file.txt')
    ssh.download_file('/remote/file.txt', 'local.txt')

# Connection automatically closed
```

### Multiple Commands

Execute multiple commands efficiently:

```python
from ssh_manager import SSHManager

with SSHManager('192.168.1.100', 'user', 'pass') as ssh:
    commands = [
        'cd /var/www/myapp',
        'git pull origin main',
        'npm install',
        'npm run build',
        'systemctl restart myapp'
    ]

    results = ssh.execute_commands(commands, stop_on_error=True)

    for result in results:
        status = "[OK]" if result['success'] else "[FAIL]"
        print(f"{status} {result['command']}")
        if not result['success']:
            print(f"  Error: {result['stderr']}")
            break
```

### Error Handling

Implement proper error handling:

```python
from ssh_manager import SSHManager
import paramiko

try:
    with SSHManager('192.168.1.100', 'user', 'pass') as ssh:
        exit_code, stdout, stderr = ssh.execute_command('whoami')

        if exit_code == 0:
            print(f"Success: {stdout}")
        else:
            print(f"Error: {stderr}")

except paramiko.AuthenticationException:
    print("Authentication failed")
except paramiko.SSHException as e:
    print(f"SSH error: {e}")
except Exception as e:
    print(f"Unexpected error: {e}")
```

---

## Custom Tool Development

### Adding New MCP Tools

#### Step 1: Define Pydantic Model

```python
from pydantic import BaseModel, Field

class CustomResult(BaseModel):
    success: bool = Field(description="Whether the operation succeeded")
    data: str = Field(description="Operation result data")
    timestamp: str = Field(description="Operation timestamp")
```

#### Step 2: Implement Tool Function

```python
from mcp.server import FastMCP
from ssh_manager import SSHManager

mcp = FastMCP("SSH Remote Tool")

@mcp.tool()
def ssh_custom_tool(username: str, param: str,
                   host: str = None, password: str = None) -> CustomResult:
    """Custom tool description

    Args:
        username: SSH username
        param: Tool parameter
        host: Remote host (optional)
        password: SSH password (optional)

    Returns:
        CustomResult with operation results
    """
    ssh = get_ssh_connection(username, host, password)

    try:
        # Your custom logic here
        exit_code, stdout, stderr = ssh.execute_command(f"custom_command {param}")

        return CustomResult(
            success=exit_code == 0,
            data=stdout,
            timestamp=datetime.now().isoformat()
        )
    finally:
        ssh.close()
```

#### Step 3: Add Tests

```python
def test_ssh_custom_tool():
    """Test custom tool"""
    result = ssh_custom_tool(
        username='testuser',
        param='test',
        host='localhost'
    )

    assert result.success
    assert 'test' in result.data
```

#### Step 4: Update Documentation

Update `docs/API.md` with new tool documentation.

### Custom Tool Template

```python
from pydantic import BaseModel, Field
from mcp.server import FastMCP
from ssh_manager import SSHManager
from typing import Optional

# Define result model
class ToolResult(BaseModel):
    """Result of custom tool"""
    success: bool = Field(description="Success status")
    data: str = Field(description="Result data")
    error: str = Field(default="", description="Error message")

# Initialize MCP server
mcp = FastMCP("SSH Remote Tool")

# Define tool
@mcp.tool()
def ssh_custom_tool(
    username: str,
    parameter: str,
    optional_param: Optional[str] = None,
    host: str = None,
    password: str = None
) -> ToolResult:
    """Tool description for Claude

    Args:
        username: SSH username
        parameter: Required parameter
        optional_param: Optional parameter
        host: Remote host (optional)
        password: SSH password (optional)

    Returns:
        ToolResult with operation results
    """
    # Get SSH connection
    ssh = get_ssh_connection(username, host, password)

    try:
        # Check connection
        success, message = ssh.connect()
        if not success:
            return ToolResult(success=False, data="", error=message)

        # Execute custom logic
        command = f"custom_command {parameter}"
        if optional_param:
            command += f" {optional_param}"

        exit_code, stdout, stderr = ssh.execute_command(command)

        if exit_code == 0:
            return ToolResult(success=True, data=stdout)
        else:
            return ToolResult(success=False, data="", error=stderr)

    finally:
        ssh.close()
```

---

## Testing Integration

### Unit Testing

Test individual components:

```python
import unittest
from unittest.mock import Mock, patch
from ssh_manager import SSHManager

class TestSSHManager(unittest.TestCase):
    def setUp(self):
        self.ssh = SSHManager('localhost', 'user', 'pass')

    @patch('ssh_manager.paramiko.SSHClient')
    def test_connect_success(self, mock_client):
        # Test successful connection
        success, message = self.ssh.connect()
        self.assertTrue(success)

    @patch('ssh_manager.paramiko.SSHClient')
    def test_execute_command(self, mock_client):
        # Test command execution
        exit_code, stdout, stderr = self.ssh.execute_command('whoami')
        self.assertEqual(exit_code, 0)
```

### Integration Testing

Test with real SSH connections:

```python
import unittest
from ssh_manager import SSHManager

class TestSSHIntegration(unittest.TestCase):
    def setUp(self):
        self.ssh = SSHManager('localhost', 'user', 'pass')
        self.ssh.connect()

    def tearDown(self):
        self.ssh.close()

    def test_command_execution(self):
        exit_code, stdout, stderr = self.ssh.execute_command('whoami')
        self.assertEqual(exit_code, 0)
        self.assertTrue(len(stdout) > 0)

    def test_file_upload(self):
        success, message = self.ssh.upload_file('test.txt', '/tmp/test.txt')
        self.assertTrue(success)
```

### MCP Tool Testing

Test MCP tools directly:

```python
from ssh_mcp_server import ssh_execute

def test_ssh_execute():
    result = ssh_execute(
        username='testuser',
        command='whoami',
        host='localhost'
    )

    assert result.success
    assert result.exit_code == 0
    assert len(result.stdout) > 0
```

---

## Deployment

### Development Environment

```bash
# Clone repository
git clone https://github.com/your-repo/ssh-remote-tool.git
cd ssh-remote-tool

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure Claude Desktop
python setup_claude.py
```

### Production Environment

```bash
# Install system-wide
pip install -r requirements.txt

# Copy to production directory
sudo cp -r ssh-remote-tool /opt/ssh-remote-tool

# Set permissions
sudo chmod 600 /opt/ssh-remote-tool/config.yaml
sudo chmod 700 /opt/ssh-remote-tool/

# Update Claude Desktop config to use production path
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["python", "ssh_mcp_server.py"]
```

### Systemd Service

```ini
[Unit]
Description=SSH MCP Server
After=network.target

[Service]
Type=simple
User=ssh-mcp
WorkingDirectory=/opt/ssh-remote-tool
ExecStart=/usr/bin/python3 /opt/ssh-remote-tool/ssh_mcp_server.py
Restart=always

[Install]
WantedBy=multi-user.target
```

---

## Best Practices

### Security

1. **Use environment variables for sensitive data**
   ```python
   import os
   password = os.getenv('SSH_PASSWORD')
   ```

2. **Implement proper error handling**
   ```python
   try:
       result = ssh.execute_command(command)
   except paramiko.SSHException as e:
       logger.error(f"SSH error: {e}")
   ```

3. **Validate all inputs**
   ```python
   if not validate_path(path):
       raise ValueError("Invalid path")
   ```

### Performance

1. **Reuse connections when possible**
   ```python
   with SSHManager(...) as ssh:
       # Multiple operations
       ssh.execute_command(cmd1)
       ssh.execute_command(cmd2)
   ```

2. **Use async for long operations** (future feature)
   ```python
   # Planned for version 3.0
   result = await ssh_execute_async(username, command)
   ```

### Maintainability

1. **Follow PEP 8 style guidelines**
2. **Write comprehensive docstrings**
3. **Add tests for all features**
4. **Keep dependencies updated**

---

## Troubleshooting

### Common Issues

**Claude Desktop doesn't see tools:**
1. Check configuration file path
2. Restart Claude Desktop
3. Check MCP server logs
4. Verify Python installation

**Connection failures:**
1. Verify network connectivity
2. Check SSH service on remote server
3. Validate credentials
4. Check firewall rules

**File transfer errors:**
1. Check file permissions
2. Verify disk space
3. Validate paths
4. Check network stability

For more troubleshooting, see [docs/TROUBLESHOOTING.md](TROUBLESHOOTING.md).

---

## Additional Resources

### Documentation

- [README.md](README.md) - Main project documentation
- [docs/ARCHITECTURE.md](ARCHITECTURE.md) - System architecture
- [docs/API.md](API.md) - Complete API reference
- [docs/SECURITY.md](SECURITY.md) - Security guidelines
- [docs/CONFIGURATION.md](CONFIGURATION.md) - Configuration guide

### External Resources

- [Model Context Protocol](https://modelcontextprotocol.io)
- [Paramiko Documentation](https://www.paramiko.org/)
- [Claude Documentation](https://claude.ai/docs)

---

## Support

For integration issues:
1. Check documentation
2. Review example code
3. Search existing issues
4. Create new issue with details

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
