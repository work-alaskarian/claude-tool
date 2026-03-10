# Changelog

All notable changes to SSH MCP Server will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- Initial MCP server implementation with 8 tools
- SSH manager core functionality
- Configuration management with YAML
- Multiple CLI interfaces (ssh_cli.py, ssh.py, shell.py, keep.py)
- File transfer capabilities (upload/download)
- Directory synchronization with rsync
- GPU monitoring via nvidia-smi
- System information gathering
- Pre-commit hooks configuration
- CI/CD pipeline with GitHub Actions
- Comprehensive documentation

### Changed
- Improved error handling across all SSH operations
- Enhanced Windows console compatibility

### Fixed
- Connection timeout handling
- Password authentication fallback

## [1.0.0] - 2026-03-10

### Added
- Initial release of SSH MCP Server
- MCP protocol support for Claude Desktop and Claude CLI
- Core SSH connection management with paramiko
- Host configuration storage and management
- Command execution on remote servers
- Interactive shell support
- Persistent connection with auto-reconnect
- Batch command execution
- Script file execution
- Remote directory creation
- File listing
- GPU status monitoring
- System information retrieval
- File upload/download capabilities
- Directory synchronization with rsync
- Multiple CLI interfaces for different workflows
- Comprehensive documentation and examples

[Unreleased]: https://github.com/yourusername/claude-tool/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/yourusername/claude-tool/releases/tag/v1.0.0
