# Contributing to SSH MCP Server

Thank you for your interest in contributing to SSH MCP Server! This document provides guidelines and instructions for contributing.

## Table of Contents

1. [Code of Conduct](#code-of-conduct)
2. [Getting Started](#getting-started)
3. [Development Workflow](#development-workflow)
4. [Coding Standards](#coding-standards)
5. [Testing Guidelines](#testing-guidelines)
6. [Documentation](#documentation)
7. [Pull Request Process](#pull-request-process)

## Code of Conduct

- Be respectful and inclusive
- Provide constructive feedback
- Focus on what is best for the community
- Show empathy towards other community members

## Getting Started

### Prerequisites

- Python 3.10 or higher
- Git
- Familiarity with SSH and MCP concepts

### Initial Setup

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/yourusername/claude-tool.git
   cd claude-tool
   ```

3. Set up the development environment:
   ```bash
   # Linux/Mac
   ./setup.sh

   # Windows
   setup.bat
   ```

4. Create a virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate.bat
   ```

5. Install development dependencies:
   ```bash
   pip install -r ssh-remote-tool/requirements.txt
   pip install black flake8 mypy pytest pytest-cov pre-commit
   ```

6. Install pre-commit hooks:
   ```bash
   pre-commit install
   ```

## Development Workflow

### 1. Create a Feature Branch

```bash
git checkout -b feature/your-feature-name
# or
git checkout -b fix/your-bug-fix
```

### 2. Make Your Changes

- Write clean, readable code
- Follow the coding standards below
- Add tests for new functionality
- Update documentation as needed

### 3. Test Your Changes

```bash
# Run the test suite
python ssh-remote-tool/test_mcp_server.py

# Run with pytest (if available)
pytest ssh-remote-tool/tests/

# Check code formatting
black --check ssh-remote-tool/

# Run linting
flake8 ssh-remote-tool/

# Type checking
mypy ssh-remote-tool/
```

### 4. Commit Your Changes

Follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

```
feat: add SSH key authentication support
fix: resolve connection timeout issue
docs: update installation instructions
test: add tests for file upload feature
refactor: improve SSH manager error handling
```

Commit message format:
```
<type>(<scope>): <subject>

<body>

<footer>
```

### 5. Push Your Changes

```bash
git push origin feature/your-feature-name
```

### 6. Create a Pull Request

- Provide a clear description of the changes
- Reference related issues
- Include screenshots if applicable
- Ensure CI checks pass

## Coding Standards

### Python Style Guide

- Follow [PEP 8](https://pep8.org/)
- Use [Black](https://black.readthedocs.io/) for formatting
- Maximum line length: 100 characters

### Code Organization

```python
# 1. Imports (standard library, third-party, local)
import os
from typing import Optional

import paramiko
from mcp.server import FastMCP

from ssh_manager import SSHManager

# 2. Constants
DEFAULT_TIMEOUT = 30
MAX_RETRIES = 3

# 3. Classes
class MySSHManager:
    """Class docstring"""

    def __init__(self):
        """Initialize the manager."""
        pass

# 4. Functions
def my_function(param: str) -> bool:
    """Function docstring.

    Args:
        param: Description of parameter

    Returns:
        Description of return value
    """
    return True
```

### Type Hints

Use type hints for all function signatures:

```python
from typing import Optional, List, Dict

def execute_command(
    command: str,
    timeout: int = 30,
    env: Optional[Dict[str, str]] = None
) -> tuple[int, str, str]:
    """Execute a command on the remote server.

    Returns:
        Tuple of (exit_code, stdout, stderr)
    """
    pass
```

### Error Handling

```python
try:
    result = ssh.execute_command(command)
except SSHException as e:
    logger.error(f"SSH error: {e}")
    raise
except TimeoutError as e:
    logger.warning(f"Command timeout: {e}")
    return None
```

### Logging

```python
import logging

logger = logging.getLogger(__name__)

logger.debug("Detailed debug information")
logger.info("General information")
logger.warning("Warning message")
logger.error("Error occurred")
logger.critical("Critical issue")
```

## Testing Guidelines

### Test Structure

```python
def test_ssh_execute_success():
    """Test successful command execution."""
    result = ssh_execute("alaskarian", "echo 'test'")
    assert result.success == True
    assert result.exit_code == 0
    assert "test" in result.stdout

def test_ssh_execute_failure():
    """Test command execution with error."""
    result = ssh_execute("alaskarian", "false")
    assert result.success == False
    assert result.exit_code != 0
```

### Test Coverage

- Aim for >80% code coverage
- Test both success and failure cases
- Test edge cases and boundary conditions
- Mock external dependencies when appropriate

### Integration Tests

Integration tests should:

- Test against a real SSH server (when possible)
- Use test-specific credentials
- Clean up resources after tests
- Be idempotent (can run multiple times)

## Documentation

### Docstrings

Use Google-style docstrings:

```python
def ssh_execute(
    username: str,
    command: str,
    host: Optional[str] = None,
    password: Optional[str] = None
) -> CommandResult:
    """Execute a command on a remote server via SSH.

    This function connects to the specified server using the provided
    credentials and executes the given command.

    Args:
        username: SSH username for authentication
        command: Command to execute on the remote server
        host: Optional remote host address. If not provided, loads from config.
        password: Optional password. If not provided, loads from config.

    Returns:
        CommandResult containing success status, exit code, and output.

    Raises:
        SSHException: If connection cannot be established
        TimeoutError: If command execution times out

    Example:
        >>> result = ssh_execute("user", "ls -la", host="192.168.1.100")
        >>> print(result.stdout)
    """
    pass
```

### README Updates

When adding features:

- Update the feature list in README.md
- Add usage examples
- Update MCP tools list if applicable
- Add relevant documentation links

### API Documentation

For new MCP tools:

1. Add to MCP tools section in README
2. Update MCP_SETUP.md
3. Add example usage in HOWTOUSE.md
4. Document parameters and return values

## Pull Request Process

### Before Submitting

- [ ] Code follows style guidelines
- [ ] Tests pass locally
- [ ] New tests added for new features
- [ ] Documentation updated
- [ ] Commit messages follow conventions
- [ ] No merge conflicts

### PR Description Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Testing
- [ ] Unit tests added/updated
- [ ] Integration tests pass
- [ ] Manual testing completed

## Checklist
- [ ] Code follows style guidelines
- [ ] Self-review completed
- [ ] Documentation updated
- [ ] No new warnings generated

## Related Issues
Fixes #123
Related to #456
```

### Review Process

1. Automated checks must pass
2. At least one maintainer approval required
3. Address review feedback
4. Squash commits if requested
5. Merge when approved

## Release Process

Maintainers follow this process for releases:

1. Update version in `pyproject.toml` and `setup.py`
2. Update CHANGELOG.md
3. Create release tag
4. Push to PyPI
5. Create GitHub release

## Getting Help

- Open an issue for bugs or feature requests
- Start a discussion for questions
- Check existing issues and documentation first

## License

By contributing, you agree that your contributions will be licensed under the MIT License.

## Recognition

Contributors are recognized in:
- CONTRIBUTORS.md file
- Release notes
- Project documentation

Thank you for contributing to SSH MCP Server!
