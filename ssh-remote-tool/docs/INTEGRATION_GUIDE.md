# SSH MCP Server - Integration Guide

## Component Integration Overview

This document provides detailed integration guidance for the new components (Session Manager, Policy Layer, and Interactive Shell) with the existing SSH MCP Server architecture.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         Claude Desktop                              │
│                    (MCP Client Application)                         │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      MCP Protocol Layer                             │
│                        (stdio transport)                            │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      MCP Server Layer                               │
│                   (ssh_mcp_server.py)                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              FastMCP Server Instance                         │  │
│  │  - Tool Registration                                         │  │
│  │  - Request/Response Handling                                 │  │
│  │  - Error Management                                          │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              MCP Tools (@mcp.tool())                         │  │
│  │  ┌─────────────────────────────────────────────────────┐    │  │
│  │  │ Existing Tools:                                      │    │  │
│  │  │  • ssh_execute()                                     │    │  │
│  │  │  • ssh_gpu_status()                                  │    │  │
│  │  │  • ssh_system_info()                                 │    │  │
│  │  │  • ssh_mkdir()                                       │    │  │
│  │  │  • ssh_list_files()                                  │    │  │
│  │  │  • ssh_upload_file()                                 │    │  │
│  │  │  • ssh_download_file()                               │    │  │
│  │  │  • ssh_rsync_sync()                                  │    │  │
│  │  └─────────────────────────────────────────────────────┘    │  │
│  │  ┌─────────────────────────────────────────────────────┐    │  │
│  │  │ New Tools:                                           │    │  │
│  │  │  • ssh_shell_start()                                 │    │  │
│  │  │  • ssh_shell_execute()                               │    │  │
│  │  │  • ssh_shell_resize()                                │    │  │
│  │  │  • ssh_shell_close()                                 │    │  │
│  │  │  • ssh_session_list()                                │    │  │
│  │  │  • ssh_session_info()                                │    │  │
│  │  │  • ssh_policy_check()                                │    │  │
│  │  │  • ssh_audit_logs()                                  │    │  │
│  │  └─────────────────────────────────────────────────────┘    │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │              Pydantic Data Models                           │  │
│  │  • CommandResult, GPUInfo, SystemInfo                       │  │
│  │  • SessionResult, ShellResult                               │  │
│  │  • PolicyCheckResult, AuditLogEntry                         │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    Security Policy Layer                            │
│                     (policy_layer.py)                               │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           SecurityPolicyManager                              │  │
│  │  • check_host_allowed()                                     │  │
│  │  • check_command_allowed()                                  │  │
│  │  • assess_risk()                                            │  │
│  │  • request_approval()                                       │  │
│  │  • approve_command()                                        │  │
│  │  • _log_audit_entry()                                       │  │
│  │  • get_audit_logs()                                         │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           Policy Components                                  │  │
│  │  • SecurityPolicy (configuration)                           │  │
│  │  • RiskLevel (enum: SAFE, LOW, MEDIUM, HIGH, CRITICAL)     │  │
│  │  • ApprovalRequest (workflow)                               │  │
│  │  • AuditLogEntry (logging)                                  │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                     Session Manager Layer                           │
│                    (session_manager.py)                             │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           SessionManager                                     │  │
│  │  • start() / stop()                                         │  │
│  │  • create_session()                                         │  │
│  │  • get_session()                                            │  │
│  │  • update_activity()                                        │  │
│  │  • set_state()                                              │  │
│  │  • close_session()                                          │  │
│  │  • list_sessions()                                          │  │
│  │  • cleanup_expired_sessions()                               │  │
│  │  • set_callbacks()                                          │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           Session Components                                 │  │
│  │  • SessionInfo (metadata and state)                         │  │
│  │  • SessionState (enum: lifecycle states)                    │  │
│  │  • SessionBuffer (I/O buffers)                              │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           Background Cleanup Thread                          │  │
│  │  • Runs every N seconds                                     │  │
│  │  • Removes expired sessions                                 │  │
│  │  • Triggers timeout callbacks                               │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  Interactive Shell Layer                            │
│                 (interactive_shell.py)                              │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           InteractiveShell                                   │  │
│  │  • start(term)                                               │  │
│  │  • write(data)                                               │  │
│  │  • read(timeout)                                             │  │
│  │  • resize(rows, cols)                                        │  │
│  │  • send_signal(sig)                                         │  │
│  │  • close()                                                   │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           Shell Components                                   │  │
│  │  • TerminalConfig (terminal settings)                       │  │
│  │  • StreamProcessor (I/O handling)                           │  │
│  │  • ShellSession (complete session wrapper)                  │  │
│  └──────────────────────────────────────────────────────────────┘  │
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           Background Read Thread                             │  │
│  │  • Reads from channel continuously                          │  │
│  │  • Buffers stdout/stderr                                    │  │
│  │  • Triggers output callbacks                                │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      SSH Manager Layer                               │
│                      (ssh_manager.py)                                │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           SSHManager                                         │  │
│  │  • connect(timeout)                                         │  │
│  │  • execute_command(command, timeout)                        │  │
│  │  • execute_commands(commands, stop_on_error)                │  │
│  │  • mkdir(path, parents, mode)                               │  │
│  │  • file_exists(path)                                        │  │
│  │  • upload_file(local_path, remote_path)                     │  │
│  │  • download_file(remote_path, local_path)                   │  │
│  │  • get_shell()                                              │  │
│  │  • close()                                                  │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Configuration Layer                            │
│                         (config.py)                                 │
├─────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  ┌──────────────────────────────────────────────────────────────┐  │
│  │           ConfigManager                                       │  │
│  │  • add_host(name, host, username, password, port)           │  │
│  │  • get_host(name)                                            │  │
│  │  • list_hosts()                                              │  │
│  │  • remove_host(name)                                         │  │
│  │  • add_script(name, commands)                                │  │
│  │  • get_script(name)                                          │  │
│  └──────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Paramiko Library                               │
│                    (SSH Protocol Implementation)                     │
└─────────────────────────────────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────┐
│                      Remote SSH Server                               │
└─────────────────────────────────────────────────────────────────────┘
```

## Data Flow Examples

### 1. Simple Command Execution Flow

```
User Request (Claude Desktop)
    │
    ├─> "Execute 'ls -la' on server"
    │
    ▼
MCP Tool: ssh_execute(username="user", command="ls -la")
    │
    ├─> Get SSH credentials from ConfigManager
    │
    ▼
Policy Check: SecurityPolicyManager.check_command_allowed()
    │
    ├─> Check host whitelist ✓
    ├─> Assess risk: RiskLevel.LOW
    ├─> Check blacklist patterns ✓
    ├─> Return: PolicyCheckResult(allowed=True)
    │
    ▼
Session Tracking: SessionManager (optional, for better tracking)
    │
    ├─> Create session (if not exists)
    ├─> Update activity timestamp
    │
    ▼
SSH Execution: SSHManager.execute_command()
    │
    ├─> Paramiko: client.exec_command("ls -la")
    ├─> Receive: (exit_code=0, stdout="...", stderr="")
    │
    ▼
Audit Logging: SecurityPolicyManager._log_audit_entry()
    │
    ├─> Write to audit log
    │
    ▼
Return Result: CommandResult(
    success=True,
    exit_code=0,
    stdout="file1.txt\nfile2.txt",
    stderr=""
)
    │
    ▼
Response to Claude Desktop
```

### 2. Interactive Shell Session Flow

```
User Request: "Start interactive shell"
    │
    ▼
MCP Tool: ssh_shell_start(username="user")
    │
    ├─> Get SSH credentials
    ├─> Policy check
    │
    ▼
Session Manager: create_session()
    │
    ├─> Generate session_id: "abc123"
    ├─> Create SessionInfo with SessionBuffer
    │
    ▼
SSH Manager: connect() + get_shell()
    │
    ├─> Establish SSH connection
    ├─> Invoke shell with PTY
    │
    ▼
Interactive Shell: start()
    │
    ├─> Configure terminal (24x80)
    ├─> Start background read thread
    │
    ▼
Return: SessionResult(
    success=True,
    session_id="abc123",
    state=SessionState.ACTIVE
)
    │
    ▼
User executes commands
    │
    ├─> ssh_shell_execute(session_id="abc123", command="ls -la")
    │   ├─> Get session from SessionManager
    │   ├─> Write to shell stdin
    │   ├─> Update activity
    │   └─> Return ShellResult with output
    │
    ├─> ssh_shell_resize(session_id="abc123", rows=40, cols=120)
    │   ├─> Update terminal size
    │   └─> Return success
    │
    └─> ssh_shell_close(session_id="abc123")
        ├─> Close shell
        ├─> Close SSH connection
        └─> Remove session
```

### 3. Policy Enforcement Flow

```
User Request: "Execute 'rm -rf /' on production"
    │
    ▼
MCP Tool: ssh_execute(username="user", command="rm -rf /")
    │
    ▼
Policy Check: SecurityPolicyManager.check_command_allowed()
    │
    ├─> Check host whitelist
    │   └─> Host: "production.example.com"
    │
    ├─> Assess risk
    │   └─> Pattern match: \brm\s+-rf?\s+[\/\*]
    │   └─> RiskLevel.CRITICAL
    │
    ├─> Check blacklist
    │   └─> Matches dangerous pattern!
    │
    ├─> Log audit entry
    │   └─> Event: "command_blocked"
    │   └─> Reason: "Matched blacklist pattern"
    │
    ▼
Return: CommandResult(
    success=False,
    exit_code=-1,
    stdout="",
    stderr="Command blocked by policy: Matches dangerous pattern"
)
    │
    ▼
Response to user with security warning
```

### 4. Approval Workflow Flow

```
User Request: "Restart web server"
    │
    ▼
MCP Tool: ssh_execute(username="user", command="sudo systemctl restart nginx")
    │
    ▼
Policy Check: SecurityPolicyManager.check_command_allowed()
    │
    ├─> Check host whitelist ✓
    ├─> Assess risk: RiskLevel.HIGH (sudo + systemctl)
    ├─> Check blacklist ✗
    ├─> Check approval required ✓
    │   └─> Matches: \bsystemctl\s+(stop|restart|disable)
    │
    ├─> Create approval request
    │   └─> request_id: "req-456"
    │   └─> expires_at: now + 5 minutes
    │
    ├─> Log audit entry
    │   └─> Event: "approval_requested"
    │
    ▼
Return: CommandResult(
    success=False,
    exit_code=-1,
    stdout="",
    stderr="Approval required. Request ID: req-456"
)
    │
    ▼
Admin approves via separate tool
    │
    ├─> ssh_approve_command(request_id="req-456", approve=True)
    │   ├─> Update ApprovalRequest status
    │   ├─> Log audit entry: "approval_granted"
    │   └─> Return success
    │
    ▼
User retries original command
    │
    ├─> Policy check finds approved request
    ├─> Command executes
    └─> Audit log: "command_executed"
```

## Component Initialization

### Main Server Initialization

```python
# ssh_mcp_server.py

from mcp.server import FastMCP
from ssh_manager import SSHManager
from config import ConfigManager
from session_manager import SessionManager
from policy_layer import SecurityPolicyManager
from pydantic import BaseModel

# Initialize core components
config_manager = ConfigManager()
session_manager = SessionManager(timeout_seconds=300, max_sessions=10)
policy_manager = SecurityPolicyManager(
    audit_log_path="~/.ssh-remote/audit.log"
)

# Start session manager
session_manager.start()

# Set up session lifecycle callbacks
session_manager.set_callbacks(
    on_create=lambda session: print(f"Session created: {session.session_id}"),
    on_close=lambda session: print(f"Session closed: {session.session_id}"),
    on_timeout=lambda session: print(f"Session timed out: {session.session_id}")
)

# Create MCP server
mcp = FastMCP("SSH Remote Tool Enhanced")
```

## Integration Points

### 1. SSHManager Integration

The SSHManager class needs minimal changes to work with the new components:

```python
# Enhanced SSHManager initialization
ssh_manager = SSHManager(
    host=host,
    username=username,
    password=password,
    port=port,
    session_manager=session_manager  # Optional: for session tracking
)
```

### 2. ConfigManager Integration

The ConfigManager can be extended to store policy configurations:

```python
# Add policy storage to ConfigManager
def add_policy(self, name: str, policy: SecurityPolicy):
    """Add a security policy"""
    if 'policies' not in self.config:
        self.config['policies'] = {}
    self.config['policies'][name] = policy
    self.save()

def get_policy(self, name: str) -> Optional[SecurityPolicy]:
    """Get a security policy"""
    return self.config.get('policies', {}).get(name)
```

### 3. Shell Integration

The interactive shell integrates with existing CLI tools:

```python
# shell.py enhancement
from interactive_shell import ShellSession

def main():
    # ... existing code ...

    # Start shell session
    shell_session = ShellSession(ssh.client, session_id=session_id)
    shell_session.start()

    # Command loop
    while True:
        cmd = input(prompt)
        if cmd == 'exit':
            break
        shell_session.execute_command(cmd)
        print(shell_session.get_output())

    shell_session.close()
```

## Testing Strategy

### Unit Tests

```python
# tests/test_session_manager.py
def test_session_creation():
    manager = SessionManager(max_sessions=5)
    session = manager.create_session("host", "user", 22)
    assert session.session_id is not None
    assert session.state == SessionState.CONNECTING

def test_session_timeout():
    manager = SessionManager(timeout_seconds=1)
    session = manager.create_session("host", "user", 22)
    time.sleep(2)
    assert session.is_expired

# tests/test_policy_layer.py
def test_dangerous_command_blocking():
    manager = SecurityPolicyManager()
    result = manager.check_command_allowed("user", "host", "rm -rf /")
    assert not result.allowed
    assert result.risk_level == RiskLevel.CRITICAL

def test_approval_workflow():
    manager = SecurityPolicyManager()
    request = manager.request_approval("user", "host", "sudo reboot", RiskLevel.HIGH)
    assert request.status == ApprovalStatus.PENDING
    manager.approve_command(request.request_id, "admin", True)
    assert request.status == ApprovalStatus.APPROVED
```

### Integration Tests

```python
# tests/test_integration.py
def test_command_execution_with_policy():
    # Test that commands are properly filtered
    pass

def test_shell_session_lifecycle():
    # Test complete shell session from start to close
    pass

def test_audit_logging():
    # Test that audit logs are written correctly
    pass
```

## Configuration Examples

### Security Policy Configuration

```yaml
# ~/.ssh-remote/policies/default.yaml
name: default
description: Default security policy
host_whitelist:
  - ".*\\.example\\.com$"
  - "192\\.168\\..*"
command_blacklist:
  - "\\brm\\s+-rf?\\s+[\\/\\*]"
  - "\\bdd\\s+if=/dev.*of=/dev"
command_restriction_level: 3
require_approval_for:
  - "\\bsudo\\b"
  - "\\breboot\\b"
max_execution_time: 300
allow_file_operations: true
allow_system_commands: false
```

### Session Manager Configuration

```yaml
# ~/.ssh-remote/session_config.yaml
timeout_seconds: 300
max_sessions: 10
cleanup_interval: 60
warning_threshold: 0.8
```

## Migration Path

### Phase 1: Core Components (Week 1-2)
- Implement SessionManager
- Implement SecurityPolicyManager
- Add basic audit logging
- Unit tests

### Phase 2: Integration (Week 3)
- Update SSHManager to use SessionManager
- Add policy checks to all MCP tools
- Update ConfigManager for policy storage
- Integration tests

### Phase 3: Interactive Shell (Week 4)
- Implement InteractiveShell
- Add shell MCP tools
- Terminal size management
- Shell tests

### Phase 4: Enhanced Features (Week 5)
- Approval workflow UI
- Advanced audit log queries
- Policy management tools
- Documentation

## Performance Considerations

1. **Session Cleanup**: Background thread runs every 60 seconds by default
2. **Audit Logging**: Async logging to prevent blocking
3. **Policy Checks**: Compiled regex patterns for performance
4. **Buffer Management**: Size limits prevent memory issues
5. **Connection Pooling**: Reuse SSH connections when possible

## Security Considerations

1. **Credential Storage**: Consider encrypted storage for passwords
2. **Audit Logs**: Make logs append-only and tamper-evident
3. **Session Isolation**: Ensure proper cleanup between sessions
4. **Resource Limits**: Enforce limits on sessions and buffers
5. **Input Validation**: Validate all user inputs

## Error Handling

All components follow consistent error handling:

```python
try:
    result = operation()
except SpecificException as e:
    # Log error
    # Return user-friendly error message
    # Clean up resources
except Exception as e:
    # Log unexpected error
    # Return generic error message
    # Clean up resources
finally:
    # Always clean up
```

## Monitoring and Observability

### Metrics to Track

- Session creation/closure rate
- Average session duration
- Policy check results (allowed/blocked/approval required)
- Command execution success rate
- Audit log growth rate

### Logging Strategy

- DEBUG: Detailed component internals
- INFO: Session lifecycle events
- WARN: Policy violations and timeouts
- ERROR: Failures and exceptions

## Conclusion

This integration guide provides a complete blueprint for integrating the new components with the existing SSH MCP Server. The modular design allows for gradual implementation and testing, with clear separation of concerns between the session management, security policy, and interactive shell components.
