# SSH MCP Server

A powerful Python-based SSH management system with MCP (Model Context Protocol) server integration for Claude Desktop and Claude CLI.

## Overview

This project provides multiple interfaces for managing remote SSH connections:

- **MCP Server** - Provides SSH tools to Claude Desktop/Claude CLI
- **CLI Tools** - Multiple command-line interfaces for different SSH workflows
- **Core Library** - Reusable SSH connection and configuration management

## Features

- 🚀 **Interactive SSH Sessions** - Open full interactive shells on remote hosts
- 📦 **Batch Command Execution** - Run multiple commands in sequence
- 📁 **Remote File Operations** - Create directories, list files, upload/download files
- 💾 **Save Configurations** - Store host credentials for quick access
- 🔄 **File Synchronization** - Rsync-based directory synchronization
- 🎨 **Beautiful CLI** - Rich terminal output with colors and tables
- 📊 **GPU Monitoring** - Real-time GPU status via nvidia-smi
- 🖥️ **System Information** - Comprehensive system stats gathering

## Project Structure

```
claude-tool/
├── ssh-remote-tool/          # Main SSH tool
│   ├── ssh_manager.py        # Core SSH connection wrapper
│   ├── config.py             # Configuration management
│   ├── ssh_mcp_server.py     # MCP server implementation
│   ├── ssh_cli.py            # Full-featured CLI
│   ├── ssh.py                # Quick command interface
│   ├── shell.py              # Interactive shell
│   └── keep.py               # Persistent connection shell
└── testing-tool/             # Testing infrastructure
    └── testing_mcp_server.py
```

## Quick Start

### Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd claude-tool
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
cd ssh-remote-tool
pip install -r requirements.txt
```

### Basic Usage

#### Quick Command Execution
```bash
python ssh.py username "whoami"
```

#### Interactive Shell
```bash
python shell.py username
```

#### Full CLI
```bash
python ssh_cli.py exec -h 192.168.1.100 -u username "ls -la"
```

### MCP Server Setup

#### For Claude Desktop
```bash
python setup_claude.py
```

#### For Claude CLI
Add to your Claude config:
```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python",
      "args": ["path/to/ssh_mcp_server.py"]
    }
  }
}
```

## MCP Tools

The MCP server provides the following tools:

1. **ssh_execute** - Execute any command on remote server
2. **ssh_gpu_status** - Get GPU info via nvidia-smi
3. **ssh_system_info** - Get system info (hostname, CPU, RAM, disk)
4. **ssh_mkdir** - Create directories
5. **ssh_list_files** - List directory contents
6. **ssh_upload_file** - Upload file from local to remote
7. **ssh_download_file** - Download file from remote to local
8. **ssh_rsync_sync** - Sync directories using rsync

## Configuration

Host configurations are stored in `~/.ssh-remote/config.yaml`:

```yaml
hosts:
  myserver:
    host: 192.168.0.199
    username: user
    password: password  # Optional
    port: 22
```

## Development

### Running Tests
```bash
python test_mcp_server.py
```

### Code Formatting
```bash
black ssh-remote-tool/
```

### Linting
```bash
flake8 ssh-remote-tool/
```

### Type Checking
```bash
mypy ssh-remote-tool/
```

## Requirements

- Python 3.10 or higher
- paramiko>=3.0.0
- click>=8.1.0
- rich>=13.0.0
- pyyaml>=6.0
- mcp>=1.0.0
- pydantic>=2.0.0

## Security Considerations

⚠️ **Important**: Passwords are stored in plain text in `~/.ssh-remote/config.yaml`. This is a known security limitation. Future versions will support:
- SSH key authentication
- Encrypted configuration storage
- Integration with system keychains

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## Documentation

- [Quick Start Guide](ssh-remote-tool/QUICKSTART.md)
- [MCP Setup Instructions](ssh-remote-tool/MCP_SETUP.md)
- [How to Use Guide](ssh-remote-tool/HOWTOUSE.md)
- [Project Architecture](ssh-remote-tool/ARCHITECTURE_ANALYSIS.md)
- [Testing Documentation](ssh-remote-tool/TESTING_TOOL_DESIGN.md)

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For issues, questions, or contributions, please visit the [GitHub Issues](https://github.com/yourusername/claude-tool/issues) page.

## Acknowledgments

- Built with [Paramiko](https://www.paramiko.org/) for SSH functionality
- Uses [FastMCP](https://github.com/jlowin/fastmcp) for MCP server implementation
- CLI powered by [Click](https://click.palletsprojects.com/)
- Beautiful output with [Rich](https://rich.readthedocs.io/)
