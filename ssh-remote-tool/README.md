# SSH MCP Server

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](https://github.com/your-repo/ssh-remote-tool)
[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://www.python.org/downloads/)
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)

**Real-time SSH tools for Claude Desktop and Claude CLI**

The SSH MCP Server provides seamless SSH functionality to Claude through the Model Context Protocol (MCP), enabling remote command execution, file operations, and system monitoring directly from Claude's interface.

---

## Table of Contents

- [Features](#features)
- [Quick Start](#quick-start)
- [Documentation](#documentation)
- [MCP Tools](#mcp-tools)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [Contributing](#contributing)
- [License](#license)

---

## Features

- **Remote Command Execution** - Run commands on any SSH-accessible server
- **GPU Monitoring** - Query GPU status via nvidia-smi
- **System Information** - Retrieve system metrics (CPU, RAM, disk, hostname)
- **File Operations** - Upload, download, and manage remote files
- **Directory Synchronization** - Sync directories using rsync
- **Persistent Configuration** - Save connection credentials securely
- **Multiple Interfaces** - CLI tools, MCP server, and programmatic API
- **Cross-Platform** - Works on Windows, Linux, and macOS

---

## Quick Start

### Prerequisites

- Python 3.8 or higher
- pip (Python package manager)
- SSH access to a remote server

### Installation

```bash
# Navigate to project directory
cd ssh-remote-tool

# Install dependencies
pip install -r requirements.txt

# Configure your first SSH connection
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u username

# Test the connection
python ssh_cli.py exec -h 192.168.1.100 -u username "whoami"
```

### Using with Claude Desktop

```bash
# Configure Claude Desktop
python setup_claude.py

# Restart Claude Desktop
```

Now you can use SSH tools directly in Claude:

- "Execute 'ls -la' on myserver"
- "Check the GPU status on myserver"
- "Upload file.txt to /tmp/ on myserver"

---

## Documentation

Comprehensive documentation is available in the [docs/](docs/) directory:

| Document | Description |
|----------|-------------|
| **[docs/README.md](docs/README.md)** | Main documentation index |
| **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** | System architecture and design patterns |
| **[docs/SECURITY.md](docs/SECURITY.md)** | Security best practices and guidelines |
| **[docs/CONFIGURATION.md](docs/CONFIGURATION.md)** | Setup and configuration guide |
| **[docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md)** | Common issues and solutions |
| **[docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)** | Contributing guidelines |
| **[docs/MIGRATION.md](docs/MIGRATION.md)** | Version migration guide |
| **[docs/CHANGELOG.md](docs/CHANGELOG.md)** | Version history and changes |

## Project Structure

```
ssh-remote-tool/
├── docs/           # Documentation (architecture, security, guides)
├── working/        # Core implementation files
├── components/     # New components (session manager, policy layer)
├── tests/          # Test suite
├── archive/        # Archived files
├── config/         # Configuration modules
├── core/           # Core utilities
├── mcp_server/     # MCP server implementation
├── ssh/            # SSH-related modules
└── scripts/        # Utility scripts
```

---

## MCP Tools

The SSH MCP Server provides 8 tools to Claude:

### Command Execution

**`ssh_execute`**
Execute any command on remote server
```python
ssh_execute(username="user", command="ls -la", host="192.168.1.100")
```

### System Monitoring

**`ssh_gpu_status`**
Get GPU information via nvidia-smi
```python
ssh_gpu_status(username="user", host="192.168.1.100")
```

**`ssh_system_info`**
Get system metrics (hostname, CPU, RAM, disk)
```python
ssh_system_info(username="user", host="192.168.1.100")
```

### File Operations

**`ssh_mkdir`**
Create directories with parent support
```python
ssh_mkdir(username="user", path="/opt/myapp", parents=True)
```

**`ssh_list_files`**
List directory contents
```python
ssh_list_files(username="user", path="/tmp", host="192.168.1.100")
```

**`ssh_upload_file`**
Upload files via SFTP
```python
ssh_upload_file(username="user", local_path="/local/file.txt", remote_path="/remote/file.txt")
```

**`ssh_download_file`**
Download files via SFTP
```python
ssh_download_file(username="user", remote_path="/remote/file.txt", local_path="/local/file.txt")
```

**`ssh_rsync_sync`**
Sync directories using rsync
```python
ssh_rsync_sync(username="user", local_path="/local/project", remote_path="/remote/project", direction="push")
```

---

## Installation

### System Requirements

- **Python:** 3.8 or higher
- **Operating System:** Windows, Linux, macOS
- **Network:** SSH access to remote servers

### Dependencies

```bash
pip install -r requirements.txt
```

**Core dependencies:**
- `paramiko>=3.0.0` - SSH connectivity
- `click>=8.1.0` - CLI framework
- `rich>=13.0.0` - Terminal formatting
- `pyyaml>=6.0` - Configuration file parsing
- `mcp` - Model Context Protocol server framework
- `pydantic` - Data validation

### Claude Desktop Setup

**Windows:**
```bash
python setup_claude.py
```

This updates `%APPDATA%\Claude\claude_desktop_config.json` with the SSH MCP server configuration.

**Manual Configuration:**

Edit `%APPDATA%\Claude\claude_desktop_config.json` (Windows) or `~/Library/Application Support/Claude/claude_desktop_config.json` (macOS):

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python",
      "args": [
        "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool\\ssh_mcp_server.py"
      ]
    }
  }
}
```

### Verification

**Test MCP Server:**
```bash
python test_mcp_server.py
```

**List Available Tools:**
```bash
python test_mcp_list_tools.py
```

**Test File Transfer:**
```bash
python test_file_transfer.py
```

---

## Configuration

### Configuration File

**Location:** `~/.ssh-remote/config.yaml`

**Structure:**
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    password: mypassword  # Optional
    port: 22              # Optional, defaults to 22
  production:
    host: prod.example.com
    username: deploy
    port: 2222

scripts:
  deploy:
    - git pull origin main
    - npm install
    - npm run build
    - systemctl restart myapp
```

### Adding Hosts

**Using CLI:**
```bash
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u myuser
```

**Manually:**
Edit `~/.ssh-remote/config.yaml`

### Listing Hosts

```bash
python ssh_cli.py config list-hosts
```

### Removing Hosts

```bash
python ssh_cli.py config remove-host myserver
```

---

## Usage

### CLI Tools

**Full-featured CLI:**
```bash
python ssh_cli.py exec -h 192.168.1.100 -u myuser "whoami"
python ssh_cli.py shell -h 192.168.1.100 -u myuser
python ssh_cli.py mkdir -h 192.168.1.100 -u myuser /tmp/test
```

**Quick commands:**
```bash
python ssh.py myuser "ls -la"
```

**Interactive shell:**
```bash
python shell.py myuser
```

**Persistent connection:**
```bash
python keep.py myuser
```

### Claude Desktop

After configuration, use natural language:

- "Execute 'df -h' on myserver"
- "Get system info for myserver"
- "Create directory /tmp/test on myserver"
- "Upload file.txt to /tmp/ on myserver"
- "Download /var/log/app.log to my local machine"

### Claude CLI

The Claude CLI uses the same MCP server configuration. No additional setup required.

---

## Architecture

### System Diagram

```
Claude Desktop/CLI → MCP Server → SSH Manager → Remote Server
```

### Component Overview

1. **MCP Server Layer** (`ssh_mcp_server.py`)
   - Exposes SSH functionality as MCP tools
   - Handles incoming tool requests
   - Validates parameters and credentials

2. **SSH Engine** (`ssh_manager.py`)
   - Manages SSH connections using paramiko
   - Executes commands on remote servers
   - Handles file transfers (SFTP)

3. **Configuration Layer** (`config.py`)
   - Persistent storage of host credentials
   - YAML-based configuration management

For detailed architecture documentation, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

---

## Security

### Current Security Model

- **Credential Storage:** Plain text in `~/.ssh-remote/config.yaml`
- **Host Verification:** AutoAddPolicy (no verification)
- **Authentication:** Password-based

### Security Best Practices

1. **File Permissions:**
   ```bash
   chmod 600 ~/.ssh-remote/config.yaml
   chmod 700 ~/.ssh-remote/
   ```

2. **Don't commit to version control:**
   Add to `.gitignore`:
   ```
   .ssh-remote/
   ```

3. **Use environment variables for sensitive data**

4. **Verify host keys manually before first use**

For comprehensive security guidelines, see [docs/SECURITY.md](docs/SECURITY.md).

---

## Troubleshooting

### Common Issues

**Connection Timeout:**
```bash
# Check if host is reachable
ping 192.168.1.100

# Verify SSH port is open
telnet 192.168.1.100 22
```

**Authentication Failed:**
```bash
# Test manual SSH connection
ssh user@host

# Check if password authentication is enabled on server
sudo grep PasswordAuthentication /etc/ssh/sshd_config
```

**Tools Not Available in Claude:**
```bash
# Test MCP server
python test_mcp_stdio.py

# Restart Claude Desktop
```

For comprehensive troubleshooting, see [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

---

## Contributing

We welcome contributions! Please see [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) for guidelines.

### Development Setup

```bash
# Clone repository
git clone https://github.com/YOUR_USERNAME/ssh-remote-tool.git
cd ssh-remote-tool

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run tests
python test_mcp_server.py
```

### Adding New Tools

1. Define Pydantic model for output
2. Create tool function with `@mcp.tool()` decorator
3. Add tests in `test_mcp_server.py`
4. Update documentation

---

## Testing

### Test Suite

```bash
# Test all MCP tools
python test_mcp_server.py

# Test MCP server stdio
python test_mcp_stdio.py

# Test file transfer
python test_file_transfer.py

# List available tools
python test_mcp_list_tools.py
```

### Test Coverage

Aim for > 80% code coverage:
```bash
pip install pytest-cov
pytest --cov=ssh_mcp_server --cov-report=html
```

---

## Version History

See [docs/CHANGELOG.md](docs/CHANGELOG.md) for detailed version history.

### Current Version: 1.0.0 (2025-03-10)

- Initial stable release
- 8 MCP tools
- Complete documentation
- Comprehensive test suite

---

## Roadmap

### Version 2.0 (Planned: Q2 2025)

- SSH key authentication
- Encrypted credential storage
- Connection pooling
- Enhanced security features

### Version 3.0 (Planned: Q4 2025)

- Async/await support
- Multi-server batch operations
- Advanced file operations
- Tunneling and port forwarding

---

## License

MIT License - See LICENSE file for details

---

## Support

- **Documentation:** [docs/](docs/)
- **Issues:** [GitHub Issues](https://github.com/your-repo/ssh-remote-tool/issues)
- **Contributing:** [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md)

---

## Acknowledgments

- Built with [Paramiko](https://www.paramiko.org/) for SSH connectivity
- Uses [FastMCP](https://github.com/modelcontextprotocol/python-sdk) for MCP server implementation
- Integrates with [Claude](https://claude.ai) by Anthropic

---

**Current Version:** 1.0.0
**Status:** Production Ready
**Last Updated:** 2025-03-10
