# SSH MCP Server - Contributing Guidelines

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [Getting Started](#getting-started)
3. [Development Workflow](#development-workflow)
4. [Code Style](#code-style)
5. [Testing Guidelines](#testing-guidelines)
6. [Documentation Standards](#documentation-standards)
7. [Pull Request Process](#pull-request-process)
8. [Adding New Features](#adding-new-features)
9. [Bug Reporting](#bug-reporting)

---

## Overview

Thank you for your interest in contributing to the SSH MCP Server! This document provides guidelines and instructions for contributing to the project.

### Contribution Areas

We welcome contributions in:

1. **Bug Fixes** - Fix reported issues
2. **New Features** - Add functionality
3. **Documentation** - Improve guides and docs
4. **Tests** - Add test coverage
5. **Performance** - Optimize existing code
6. **Security** - Improve security practices

### Code of Conduct

- Be respectful and constructive
- Follow existing code style
- Write tests for new features
- Document your changes
- Be patient with reviews

---

## Getting Started

### Prerequisites

- Python 3.8 or higher
- Git
- Access to an SSH server (for testing)
- Familiarity with SSH and Python

### Setup Development Environment

1. **Fork and clone:**
   ```bash
   git clone https://github.com/YOUR_USERNAME/ssh-remote-tool.git
   cd ssh-remote-tool
   ```

2. **Create virtual environment:**
   ```bash
   python -m venv venv

   # Activate on Linux/Mac
   source venv/bin/activate

   # Activate on Windows
   venv\Scripts\activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   pip install -r requirements-dev.txt  # If available
   ```

4. **Install development tools:**
   ```bash
   pip install black pytest mypy pylint
   ```

5. **Verify setup:**
   ```bash
   python test_mcp_stdio.py
   python test_mcp_list_tools.py
   ```

### Project Structure

```
ssh-remote-tool/
├── ssh_mcp_server.py      # MCP server implementation
├── ssh_manager.py         # SSH connection management
├── config.py              # Configuration management
├── ssh_cli.py             # Full-featured CLI
├── ssh.py                 # Quick command interface
├── shell.py               # Interactive shell
├── keep.py                # Persistent connection
├── session.py             # Tmux-based sessions
├── requirements.txt       # Python dependencies
├── test_*.py              # Test files
├── setup_claude.py        # Claude Desktop setup
├── docs/                  # Documentation
│   ├── README.md
│   ├── ARCHITECTURE.md
│   ├── CONFIGURATION.md
│   ├── SECURITY.md
│   ├── TROUBLESHOOTING.md
│   ├── MIGRATION.md
│   └── CONTRIBUTING.md    # This file
└── README.md              # Project README
```

---

## Development Workflow

### 1. Create Branch

```bash
# Update main branch
git checkout main
git pull origin main

# Create feature branch
git checkout -b feature/your-feature-name

# Or for bug fixes
git checkout -b fix/bug-description
```

### 2. Make Changes

- Write code following style guidelines
- Add tests for new functionality
- Update documentation
- Commit frequently with clear messages

### 3. Test Changes

```bash
# Run all tests
python test_mcp_server.py
python test_mcp_stdio.py
python test_file_transfer.py

# Run specific test
python -m pytest test_specific.py -v
```

### 4. Commit Changes

```bash
# Stage changes
git add .

# Commit with clear message
git commit -m "Add: New feature for XYZ"

# Use conventional commits
# Types: Add, Fix, Update, Refactor, Docs, Test, Chore
```

### 5. Push and Create PR

```bash
# Push to your fork
git push origin feature/your-feature-name

# Create pull request on GitHub
```

---

## Code Style

### Python Style Guidelines

Follow **PEP 8** with these specific guidelines:

#### Formatting

1. **Indentation:** 4 spaces (no tabs)
2. **Line length:** Maximum 100 characters
3. **Imports:** At top of file, grouped by type
   ```python
   # Standard library
   import os
   import sys

   # Third-party
   import paramiko
   from pydantic import BaseModel

   # Local
   from ssh_manager import SSHManager
   ```

#### Naming Conventions

```python
# Classes: PascalCase
class SSHManager:
    pass

# Functions and variables: snake_case
def execute_command():
    pass

# Constants: UPPER_SNAKE_CASE
MAX_TIMEOUT = 30

# Private methods: _leading_underscore
def _internal_method(self):
    pass
```

#### Type Hints

**Required for all function parameters and returns:**

```python
from typing import Tuple, List, Optional

def execute_command(self, command: str) -> Tuple[int, str, str]:
    """Execute a command on the remote server.

    Args:
        command: The command to execute

    Returns:
        Tuple of (exit_code, stdout, stderr)
    """
    pass
```

#### Docstrings

**Google-style docstrings:**

```python
def upload_file(self, local_path: str, remote_path: str) -> Tuple[bool, str]:
    """Upload a file to the remote server via SFTP.

    This method transfers a file from the local machine to the remote
    server using SFTP protocol. The remote directory must exist and
    be writable.

    Args:
        local_path: Absolute path to the local file
        remote_path: Path on the remote server (can be relative or absolute)

    Returns:
        Tuple of (success: bool, message: str)

    Raises:
        FileNotFoundError: If local file doesn't exist
        PermissionError: If remote directory is not writable

    Example:
        >>> success, msg = ssh.upload_file('/local/file.txt', '/remote/file.txt')
        >>> if success:
        ...     print("File uploaded successfully")
    """
    pass
```

### Code Formatting Tools

#### Black

```bash
# Install Black
pip install black

# Format code
black ssh_mcp_server.py ssh_manager.py config.py

# Format all Python files
black .
```

#### isort

```bash
# Install isort
pip install isort

# Sort imports
isort ssh_mcp_server.py ssh_manager.py config.py

# Sort all imports
isort .
```

#### mypy

```bash
# Install mypy
pip install mypy

# Type check
mypy ssh_mcp_server.py ssh_manager.py config.py
```

### Code Quality Standards

1. **Functions should be < 50 lines**
   - Break large functions into smaller ones
   - Use helper functions for complex logic

2. **Classes should have single responsibility**
   - One class per file (when possible)
   - Clear separation of concerns

3. **Avoid global variables**
   - Use constants instead
   - Pass parameters explicitly

4. **Error handling**
   - Always handle expected exceptions
   - Provide meaningful error messages
   - Log errors appropriately

5. **Resource management**
   - Use context managers (`with` statements)
   - Always close connections
   - Clean up resources

---

## Testing Guidelines

### Test Coverage

**Aim for > 80% code coverage:**

```bash
# Generate coverage report
pip install pytest-cov
pytest --cov=ssh_mcp_server --cov-report=html
```

### Test Types

#### Unit Tests

Test individual functions and classes:

```python
import unittest
from ssh_manager import SSHManager

class TestSSHManager(unittest.TestCase):
    def setUp(self):
        self.ssh = SSHManager('localhost', 'user', 'pass')

    def test_connect_success(self):
        success, message = self.ssh.connect()
        self.assertTrue(success)

    def test_execute_command(self):
        exit_code, stdout, stderr = self.ssh.execute_command('whoami')
        self.assertEqual(exit_code, 0)
```

#### Integration Tests

Test components working together:

```python
import unittest
from ssh_mcp_server import ssh_execute

class TestSSHIntegration(unittest.TestCase):
    def test_execute_command(self):
        result = ssh_execute(
            username='testuser',
            command='whoami',
            host='localhost'
        )
        self.assertTrue(result.success)
```

### Test Organization

```
tests/
├── unit/
│   ├── test_ssh_manager.py
│   ├── test_config.py
│   └── test_mcp_server.py
├── integration/
│   ├── test_ssh_integration.py
│   └── test_file_transfer.py
└── fixtures/
    ├── config.yaml
    └── test_files/
```

### Test Naming

```python
# Good
def test_ssh_connection_success()
def test_file_upload_with_permissions_error()
def test_command_execution_timeout()

# Bad
def test_ssh()
def test_file()
def test_command()
```

### Test Fixtures

```python
import pytest
from ssh_manager import SSHManager

@pytest.fixture
def ssh_connection():
    """Provide SSH connection for tests"""
    ssh = SSHManager('localhost', 'user', 'pass')
    ssh.connect()
    yield ssh
    ssh.close()

def test_with_fixture(ssh_connection):
    exit_code, stdout, stderr = ssh_connection.execute_command('whoami')
    assert exit_code == 0
```

### Testing Best Practices

1. **Test one thing per test**
2. **Use descriptive test names**
3. **Mock external dependencies**
4. **Clean up after tests**
5. **Test edge cases**
6. **Test error conditions**

---

## Documentation Standards

### Code Documentation

#### Module Docstrings

```python
"""
SSH MCP Server - Real-time SSH tools for Claude

This server provides SSH functionality to Claude through the Model
Context Protocol (MCP). It exposes tools for command execution,
file operations, and system monitoring.

Example:
    To use this server, configure it in Claude Desktop's
    claude_desktop_config.json file.
"""
```

#### Function Docstrings

Include:
- Description
- Parameters (with types)
- Returns (with types)
- Raises (if applicable)
- Examples (if helpful)

### Documentation Files

When updating features, update relevant documentation:

1. **README.md** - Update if changing user-facing features
2. **ARCHITECTURE.md** - Update if changing architecture
3. **CONFIGURATION.md** - Update if changing configuration
4. **SECURITY.md** - Update if changing security features
5. **TROUBLESHOOTING.md** - Add new issues and solutions

### Documentation Style

- Use clear, simple language
- Provide examples for all features
- Include diagrams for complex concepts
- Keep documentation up-to-date
- Use consistent formatting

---

## Pull Request Process

### Before Submitting

1. **Update documentation**
   - Add/update docstrings
   - Update relevant docs
   - Add examples if needed

2. **Add tests**
   - Unit tests for new code
   - Integration tests for features
   - Update existing tests

3. **Run tests**
   ```bash
   python test_mcp_server.py
   python test_mcp_stdio.py
   python test_file_transfer.py
   ```

4. **Format code**
   ```bash
   black .
   isort .
   ```

5. **Check for issues**
   ```bash
   mypy ssh_mcp_server.py
   pylint ssh_mcp_server.py
   ```

### Pull Request Template

```markdown
## Description
[Brief description of changes]

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests added/updated
- [ ] All tests passing

## Documentation
- [ ] Code documented with docstrings
- [ ] Relevant documentation files updated
- [ ] Examples added (if applicable)

## Checklist
- [ ] Code follows style guidelines
- [ ] No new warnings generated
- [ ] Changes backward compatible (or noted in migration guide)
- [ ] Added tests for new functionality
- [ ] Documentation updated

## Related Issues
Fixes #123
Related to #456
```

### Review Process

1. **Automated checks**
   - CI/CD pipeline runs tests
   - Code quality checks
   - Security scan

2. **Manual review**
   - Maintainer reviews code
   - Request changes if needed
   - Approve when ready

3. **Merge**
   - Squash commits
   - Merge to main
   - Delete branch

### Responding to Feedback

- Address all review comments
- Update PR as requested
- Ask questions if unclear
- Be patient with process

---

## Adding New Features

### Feature Proposal

Before implementing, propose the feature:

1. **Open an issue** describing the feature
2. **Discuss with maintainers**
3. **Get approval** before implementing
4. **Follow implementation** guidelines

### Implementation Steps

1. **Design**
   - Define API surface
   - Plan architecture
   - Consider backwards compatibility

2. **Implement**
   - Write code following style guide
   - Add comprehensive tests
   - Document thoroughly

3. **Test**
   - Unit tests
   - Integration tests
   - Manual testing

4. **Document**
   - Update README
   - Add examples
   - Update architecture docs

5. **Submit PR**
   - Use PR template
   - Address feedback
   - Iterate until approved

### Example: Adding New MCP Tool

```python
# 1. Define Pydantic model
class NewResult(BaseModel):
    success: bool = Field(description="...")
    data: str = Field(description="...")

# 2. Implement tool function
@mcp.tool()
def ssh_new_tool(username: str, param: str,
                 host: str = None, password: str = None) -> NewResult:
    """Tool description

    Args:
        username: SSH username
        param: Parameter description
        host: Remote host (optional)
        password: SSH password (optional)

    Returns:
        NewResult with ...
    """
    ssh = get_ssh_connection(username, host, password)
    try:
        # Implementation
        return NewResult(success=True, data="...")
    finally:
        ssh.close()

# 3. Add test
def test_ssh_new_tool():
    result = ssh_new_tool(
        username='testuser',
        param='test',
        host='localhost'
    )
    assert result.success

# 4. Update documentation
# - Add to API reference
# - Add examples
# - Update tool count
```

---

## Bug Reporting

### Bug Report Template

```markdown
## Bug Description
[Clear description of the bug]

## Steps to Reproduce
1. Step 1
2. Step 2
3. Step 3

## Expected Behavior
[What should happen]

## Actual Behavior
[What actually happens]

## Environment
- OS: [e.g., Windows 11, Ubuntu 22.04]
- Python Version: [e.g., 3.11.0]
- SSH MCP Server Version: [e.g., 1.0]

## Logs
```
[Paste relevant logs here]
```

## Additional Context
[Any other relevant information]
```

### Bug Fix Process

1. **Reproduce bug**
2. **Add failing test**
3. **Fix bug**
4. **Verify test passes**
5. **Submit PR with fix**

---

## Development Tips

### Useful Commands

```bash
# Format code
black .

# Sort imports
isort .

# Type check
mypy ssh_mcp_server.py

# Run tests
pytest

# Check coverage
pytest --cov=ssh_mcp_server --cov-report=html

# Run linter
pylint ssh_mcp_server.py
```

### Debugging

```python
# Add debug logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Use pdb for debugging
import pdb; pdb.set_trace()

# Or use breakpoint() (Python 3.7+)
breakpoint()
```

### Common Patterns

#### Error Handling

```python
try:
    result = ssh.execute_command(command)
except paramiko.AuthenticationException:
    return CommandResult(
        success=False,
        exit_code=-1,
        stdout="",
        stderr="Authentication failed"
    )
except paramiko.SSHException as e:
    return CommandResult(
        success=False,
        exit_code=-1,
        stdout="",
        stderr=f"SSH error: {str(e)}"
    )
```

#### Resource Cleanup

```python
ssh = get_ssh_connection(username, host, password)
try:
    result = ssh.execute_command(command)
    return result
finally:
    ssh.close()  # Always cleanup
```

---

## Recognition

Contributors will be:
- Listed in CONTRIBUTORS.md
- Mentioned in release notes
- Credited in significant features

Thank you for contributing!

---

## Questions?

- Open an issue for questions
- Check existing documentation
- Contact maintainers

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
