# SSH MCP Server - Migration Guide

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [Version History](#version-history)
3. [Upgrading from 0.x to 1.0](#upgrading-from-0x-to-10)
4. [Future Migration Path](#future-migration-path)
5. [Breaking Changes](#breaking-changes)
6. [Deprecated Features](#deprecated-features)
7. [Configuration Migration](#configuration-migration)
8. [API Migration](#api-migration)

---

## Overview

This guide helps you migrate between versions of the SSH MCP Server. It covers:

- Current version status
- Breaking changes
- Configuration changes
- API changes
- Future migration plans

### Current Version: 1.0

**Status:** Stable, Production Ready

**Features:**
- 8 MCP tools
- Plain text credential storage
- Password authentication
- Basic file operations
- Command execution

---

## Version History

### Version 1.0 (Current)

**Release Date:** 2025-03-10

**Features:**
- Initial stable release
- 8 MCP tools
- CLI interfaces
- Configuration management
- Basic security features

### Version 0.x (Development)

**Status:** Deprecated

**Features:**
- Experimental releases
- Beta testing
- Feature development

---

## Upgrading from 0.x to 1.0

### Breaking Changes

None - Version 1.0 is backward compatible with 0.x releases.

### New Features

1. **Additional MCP Tools:**
   - `ssh_rsync_sync` - Directory synchronization

2. **Improved Error Handling:**
   - Better error messages
   - More robust connection handling

3. **Enhanced Documentation:**
   - Comprehensive guides
   - Architecture documentation
   - Security best practices

### Upgrade Steps

1. **Backup Configuration:**
   ```bash
   cp ~/.ssh-remote/config.yaml ~/.ssh-remote/config.yaml.backup
   ```

2. **Update Code:**
   ```bash
   git pull origin main
   ```

3. **Update Dependencies:**
   ```bash
   pip install --upgrade -r requirements.txt
   ```

4. **Test Configuration:**
   ```bash
   python ssh_cli.py config list-hosts
   ```

5. **Run Tests:**
   ```bash
   python test_mcp_server.py
   ```

6. **Restart Claude Desktop:**
   - Fully quit Claude Desktop
   - Restart the application

---

## Future Migration Path

### Version 2.0 (Planned)

**Target Release:** Q2 2025

**New Features:**
- SSH key authentication
- Encrypted credential storage
- Connection pooling
- Async/await support
- Enhanced audit logging

**Breaking Changes:**
- Configuration file format changes
- New authentication methods

### Version 3.0 (Planned)

**Target Release:** Q4 2025

**New Features:**
- Multi-server batch operations
- Advanced file operations
- Tunneling and port forwarding
- Session management
- Performance optimizations

**Breaking Changes:**
- API changes for batch operations
- New configuration options

---

## Breaking Changes

### Planned Breaking Changes

#### 1. Configuration Format (Version 2.0)

**Current Format:**
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    password: mypassword
    port: 22
```

**New Format (Version 2.0):**
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    authentication:
      type: password  # or "ssh_key"
      value: mypassword  # or key_path
    port: 22
    options:
      timeout: 30
      keepalive: true
```

#### 2. API Changes (Version 2.0)

**Current API:**
```python
result = ssh_execute(
    username="myuser",
    command="whoami",
    host="192.168.1.100",
    password="mypassword"
)
```

**New API (Version 2.0):**
```python
result = ssh_execute(
    username="myuser",
    command="whoami",
    host="192.168.1.100",
    auth=PasswordAuth("mypassword")  # or SSHKeyAuth("/path/to/key")
)
```

---

## Deprecated Features

### Current Deprecations

None - Version 1.0 has no deprecated features.

### Planned Deprecations

#### 1. Plain Text Passwords (Version 2.0)

**Status:** Will be deprecated in favor of encrypted storage

**Migration:**
```yaml
# Old (deprecated in 2.0)
hosts:
  myserver:
    password: mypassword

# New (required in 2.0)
hosts:
  myserver:
    authentication:
      type: password
      value: ${SSH_REMOTE_PASSWORD}  # Environment variable
```

#### 2. AutoAddPolicy (Version 2.0)

**Status:** Will be deprecated in favor of known_hosts verification

**Migration:**
```python
# Old (deprecated in 2.0)
client.set_missing_host_key_policy(paramiko.AutoAddPolicy())

# New (required in 2.0)
client.set_missing_host_key_policy(paramiko.RejectPolicy())
# Load known_hosts from file
client.load_system_host_keys()
client.load_host_keys('~/.ssh/known_hosts')
```

---

## Configuration Migration

### Automated Migration Script

**Version 2.0 Migration Script:**

```python
#!/usr/bin/env python3
"""
Migrate configuration from version 1.0 to 2.0 format
"""

import yaml
import os
from pathlib import Path

def migrate_config(config_path):
    """Migrate configuration to new format"""

    # Load old configuration
    with open(config_path, 'r') as f:
        old_config = yaml.safe_load(f)

    # Create new configuration structure
    new_config = {
        'version': 2.0,
        'hosts': {},
        'scripts': old_config.get('scripts', {})
    }

    # Migrate hosts
    for name, host_config in old_config.get('hosts', {}).items():
        new_config['hosts'][name] = {
            'host': host_config['host'],
            'username': host_config['username'],
            'port': host_config.get('port', 22),
            'authentication': {
                'type': 'password',
                'value': host_config.get('password', '')
            },
            'options': {
                'timeout': 30,
                'keepalive': True
            }
        }

    # Backup old configuration
    backup_path = config_path + '.v1.bak'
    os.rename(config_path, backup_path)

    # Write new configuration
    with open(config_path, 'w') as f:
        yaml.dump(new_config, f, default_flow_style=False)

    print(f"Configuration migrated to version 2.0 format")
    print(f"Backup saved to: {backup_path}")

if __name__ == '__main__':
    config_path = Path.home() / '.ssh-remote' / 'config.yaml'
    migrate_config(str(config_path))
```

**Usage:**
```bash
python migrate_config.py
```

### Manual Migration

**Step 1: Backup current configuration**
```bash
cp ~/.ssh-remote/config.yaml ~/.ssh-remote/config.yaml.backup
```

**Step 2: Update format**
Edit `~/.ssh-remote/config.yaml` to match new format

**Step 3: Verify configuration**
```bash
python ssh_cli.py config list-hosts
```

**Step 4: Test connections**
```bash
python test_mcp_server.py
```

---

## API Migration

### Tool Signature Changes

#### Version 1.0 to 2.0

**ssh_execute**

**Version 1.0:**
```python
def ssh_execute(username: str, command: str,
                host: str = None, password: str = None) -> CommandResult:
```

**Version 2.0:**
```python
def ssh_execute(username: str, command: str,
                host: str = None,
                auth: AuthMethod = None) -> CommandResult:
```

**Migration:**
```python
# Old (1.0)
result = ssh_execute(
    username="myuser",
    command="whoami",
    password="mypassword"
)

# New (2.0)
from ssh_mcp_server import PasswordAuth

result = ssh_execute(
    username="myuser",
    command="whoami",
    auth=PasswordAuth("mypassword")
)
```

#### New Authentication Classes (Version 2.0)

```python
class PasswordAuth:
    def __init__(self, password: str):
        self.password = password

class SSHKeyAuth:
    def __init__(self, key_path: str, passphrase: str = None):
        self.key_path = key_path
        self.passphrase = passphrase
```

### Return Type Changes

#### Enhanced Results (Version 2.0)

**Version 1.0:**
```python
class CommandResult(BaseModel):
    success: bool
    exit_code: int
    stdout: str
    stderr: str
```

**Version 2.0:**
```python
class CommandResult(BaseModel):
    success: bool
    exit_code: int
    stdout: str
    stderr: str
    execution_time: float  # New
    memory_used: int       # New
    connection_info: Dict  # New
```

---

## Testing Migration

### Migration Test Suite

```python
#!/usr/bin/env python3
"""
Test migration to new version
"""

import subprocess
import sys

def test_migration():
    """Test that migration was successful"""

    tests = [
        ("Configuration", "python ssh_cli.py config list-hosts"),
        ("MCP Server", "python test_mcp_stdio.py"),
        ("Connection", "python test_mcp_server.py"),
        ("File Transfer", "python test_file_transfer.py"),
    ]

    failed = []

    for name, command in tests:
        print(f"Testing {name}...")
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True
        )

        if result.returncode != 0:
            print(f"  ✗ FAILED")
            print(f"  Error: {result.stderr}")
            failed.append(name)
        else:
            print(f"  ✓ PASSED")

    if failed:
        print(f"\nFailed tests: {', '.join(failed)}")
        sys.exit(1)
    else:
        print("\nAll tests passed!")
        sys.exit(0)

if __name__ == '__main__':
    test_migration()
```

**Usage:**
```bash
python test_migration.py
```

---

## Rollback Procedure

If migration fails:

### Version 2.0 to 1.0 Rollback

1. **Restore backup:**
   ```bash
   cp ~/.ssh-remote/config.yaml.backup ~/.ssh-remote/config.yaml
   ```

2. **Revert code:**
   ```bash
   git checkout v1.0
   ```

3. **Reinstall dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Test:**
   ```bash
   python test_mcp_server.py
   ```

---

## Migration Checklist

### Before Migration

- [ ] Backup configuration file
- [ ] Document current configuration
- [ ] Test current version
- [ ] Read release notes
- [ ] Plan migration downtime

### During Migration

- [ ] Run migration script
- [ ] Verify new configuration
- [ ] Test connections
- [ ] Run test suite
- [ ] Update documentation

### After Migration

- [ ] Monitor for issues
- [ ] Update team documentation
- [ ] Train users on new features
- [ ] Archive old configuration
- [ ] Update automation/scripts

---

## Conclusion

This guide covers:

1. **Current migration path** from 0.x to 1.0
2. **Future migration plans** for versions 2.0 and 3.0
3. **Breaking changes** and how to handle them
4. **Configuration migration** procedures
5. **API migration** guidelines

### Key Takeaways

- Version 1.0 is stable with no breaking changes from 0.x
- Version 2.0 will introduce SSH key authentication
- Automated migration scripts will be provided
- Always backup before migrating
- Test thoroughly after migration

### Additional Resources

- [README.md](README.md) - Main documentation
- [ARCHITECTURE.md](ARCHITECTURE.md) - Architecture overview
- [CONFIGURATION.md](CONFIGURATION.md) - Configuration guide
- [GitHub Releases](https://github.com/your-repo/releases) - Release notes

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
