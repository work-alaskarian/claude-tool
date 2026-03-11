# SSH MCP Server - Clean Implementation Plan

## Executive Summary

This document provides a complete reimplementation plan for the SSH MCP Server based on the clean, modular architecture concept. The goal is to build a production-ready MCP server with 30+ tools, properly organized, secure, and maintainable.

---

## Core Principles

### 1. One Tool = One Job
Each tool does exactly one thing well. No giant "do everything" tools.

### 2. Host-Based Access
Use `hostId` references instead of raw IPs. All connections go through host registry.

### 3. Structured I/O
All inputs validated, all outputs structured (JSON-like with success/error).

### 4. Safe Boundaries
No dangerous behavior by default. Policy layer enforces security.

### 5. Modular Architecture
Clear separation of concerns with dedicated components.

---

## Implementation Phases

### Phase 1: Foundation (Week 1-2)
**Goal:** Solid base with security and performance

#### 1.1 Core Infrastructure
```
core/
├── host_registry.py      # Host configuration management
├── policy.py              # Security & permissions
├── audit.py               # Audit logging
├── credentials_manager.py # Encrypted credential storage
├── connection_pool.py     # Connection pooling
└── base_tool.py           # Tool base class
```

**Components to Implement:**

1. **Host Registry** (`core/host_registry.py`)
```python
class HostRegistry:
    """Manages allowed SSH hosts"""

    def __init__(self, config_path: str):
        self.config_path = config_path
        self.hosts = self._load_config()

    def get_host(self, host_id: str) -> HostConfig:
        """Get host configuration by ID"""
        if host_id not in self.hosts:
            raise ValueError(f"Host '{host_id}' not found")
        return self.hosts[host_id]

    def list_hosts(self) -> List[str]:
        """List all available host IDs"""
        return list(self.hosts.keys())

    def add_host(self, host_id: str, config: HostConfig):
        """Add or update host"""
        self.hosts[host_id] = config
        self._save_config()
```

2. **Policy Layer** (`core/policy.py`)
```python
class SecurityPolicy:
    """Enforces security policies"""

    def __init__(self, policy_config: str):
        self.config = self._load_policies()
        self.command_blacklist = self.config.get('command_blacklist', [])
        self.path_blacklist = self.config.get('path_blacklist', [])

    def check_command(self, command: str) -> bool:
        """Check if command is allowed"""
        for pattern in self.command_blacklist:
            if pattern in command:
                raise SecurityError(f"Command blocked: {pattern}")
        return True

    def check_path(self, path: str) -> bool:
        """Check if path access is allowed"""
        for blocked in self.path_blacklist:
            if path.startswith(blocked):
                raise SecurityError(f"Path blocked: {path}")
        return True
```

3. **Audit Logger** (`core/audit.py`)
```python
class AuditLogger:
    """Logs all SSH operations"""

    def __init__(self, log_path: str):
        self.log_path = log_path

    def log(self, event: AuditEvent):
        """Log an event"""
        entry = {
            'timestamp': datetime.now().isoformat(),
            'host_id': event.host_id,
            'tool': event.tool,
            'user': event.user,
            'action': event.action,
            'result': event.result,
            'metadata': event.metadata
        }
        self._write_log(entry)
```

4. **Connection Pool** (`core/connection_pool.py`)
```python
class SSHConnectionPool:
    """Manages SSH connection pooling"""

    def __init__(self, max_connections: int = 10, ttl: int = 300):
        self._connections = {}
        self._max_connections = max_connections
        self._ttl = ttl

    def get_connection(self, host_id: str, registry: HostRegistry) -> SSHClient:
        """Get or create pooled connection"""
        # Check for existing connection
        if host_id in self._connections:
            conn = self._connections[host_id]
            if self._is_alive(conn):
                return conn

        # Get host config
        host_config = registry.get_host(host_id)

        # Create new connection
        conn = self._create_connection(host_config)
        self._connections[host_id] = conn
        return conn
```

5. **Credentials Manager** (`core/credentials_manager.py`)
```python
import keyring

class SecureCredentialsManager:
    """Manages SSH credentials securely using OS keyring"""

    SERVICE_NAME = "ssh-remote-tool"

    def get_credentials(self, host_id: str) -> tuple:
        """Get credentials for host"""
        host_config = self.registry.get_host(host_id)

        username = host_config.username
        hostname = host_config.hostname

        # Get password from keyring
        password = keyring.get_password(self.SERVICE_NAME, host_id)

        return hostname, username, password, host_config.port
```

#### 1.2 Security Fixes (CRITICAL)
- Implement encrypted credential storage (keyring)
- Enable host key verification (remove AutoAddPolicy)
- Add command injection prevention
- Add file path validation

#### 1.3 Base Tool Class
```python
class SSHToolBase:
    """Base class for all SSH tools"""

    def __init__(self, registry: HostRegistry, pool: ConnectionPool,
                 policy: SecurityPolicy, audit: AuditLogger):
        self.registry = registry
        self.pool = pool
        self.policy = policy
        self.audit = audit

    def execute(self, host_id: str, **kwargs) -> BaseModel:
        """Template method for tool execution"""
        # 1. Validate permissions
        self.policy.check_host_access(host_id)

        # 2. Get connection
        conn = self.pool.get_connection(host_id, self.registry)

        # 3. Execute tool-specific logic
        result = self._execute_tool(conn, **kwargs)

        # 4. Audit log
        self.audit.log(AuditEvent(host_id, self.__class__.__name__, result))

        # 5. Return formatted result
        return self._format_result(result)
```

---

### Phase 2: Core Tools (Week 2-3)
**Goal:** Implement essential tools for daily operations

#### 2.1 Host Management Tools
```python
# mcp_server/tools/hosts.py

@mcp.tool()
def ssh_list_hosts() -> ListHostsResult:
    """List all available SSH hosts"""
    registry = get_host_registry()
    hosts = registry.list_hosts()

    return ListHostsResult(
        hosts=[{
            'host_id': h,
            'hostname': registry.get_host(h).hostname,
            'tags': registry.get_host(h).tags
        } for h in hosts]
    )

@mcp.tool()
def ssh_get_host_info(hostId: str) -> HostInfoResult:
    """Get detailed information about a host"""
    registry = get_host_registry()
    host = registry.get_host(hostId)

    return HostInfoResult(
        host_id=hostId,
        hostname=host.hostname,
        port=host.port,
        username=host.username,
        tags=host.tags,
        allowed_tools=host.allowed_tools
    )
```

#### 2.2 Command Execution Tools
```python
# mcp_server/tools/exec.py

@mcp.tool()
def ssh_exec(hostId: str, command: str, cwd: str = None,
             timeoutSec: int = 30) -> ExecResult:
    """Execute a command on remote host"""
    policy = get_policy()
    policy.check_command(command)

    pool = get_connection_pool()
    conn = pool.get_connection(hostId, get_host_registry())

    exit_code, stdout, stderr = conn.exec_command(command, cwd, timeoutSec)

    return ExecResult(
        host_id=hostId,
        command=command,
        stdout=stdout,
        stderr=stderr,
        exit_code=exit_code,
        timed_out=(exit_code == -1)
    )
```

#### 2.3 File Operation Tools
```python
# mcp_server/tools/files.py

@mcp.tool()
def ssh_list_dir(hostId: str, path: str = "~") -> ListDirResult:
    """List directory contents"""
    policy = get_policy()
    policy.check_path(path)

    conn = get_connection(hostId)
    files = conn.list_directory(path)

    return ListDirResult(path=path, files=files)

@mcp.tool()
def ssh_read_file(hostId: str, path: str) -> ReadFileResult:
    """Read file contents"""
    policy = get_policy()
    policy.check_path(path)

    conn = get_connection(hostId)
    content = conn.read_file(path)

    return ReadFileResult(path=path, content=content)

@mcp.tool()
def ssh_write_file(hostId: str, path: str, content: str) -> WriteFileResult:
    """Write file contents"""
    policy = get_policy()
    policy.check_path(path)

    conn = get_connection(hostId)
    conn.write_file(path, content)

    return WriteFileResult(path=path, success=True)

@mcp.tool()
def ssh_edit_file(hostId: str, path: str, find: str,
                  replace: str) -> EditFileResult:
    """Find and replace in file"""
    conn = get_connection(hostId)
    content = conn.read_file(path)

    new_content = content.replace(find, replace)
    conn.write_file(path, new_content)

    return EditFileResult(path=path, replacements=1)
```

#### 2.4 Transfer Tools
```python
# mcp_server/tools/transfer.py

@mcp.tool()
def ssh_upload_file(hostId: str, localPath: str, remotePath: str) -> UploadResult:
    """Upload file to remote host"""
    pool = get_connection_pool()
    conn = pool.get_connection(hostId, get_host_registry())

    size = conn.upload_file(localPath, remotePath)

    return UploadResult(
        local_path=localPath,
        remote_path=remotePath,
        size=size,
        success=True
    )

@mcp.tool()
def ssh_download_file(hostId: str, remotePath: str,
                       localPath: str) -> DownloadResult:
    """Download file from remote host"""
    pool = get_connection_pool()
    conn = pool.get_connection(hostId, get_host_registry())

    size = conn.download_file(remotePath, localPath)

    return DownloadResult(
        remote_path=remotePath,
        local_path=localPath,
        size=size,
        success=True
    )
```

#### 2.5 Sync Tools
```python
# mcp_server/tools/sync.py

@mcp.tool()
def ssh_compare_dirs(hostId: str, localPath: str, remotePath: str,
                     exclude: List[str] = None) -> CompareResult:
    """Compare local and remote directories"""
    syncer = get_syncer()

    comparison = syncer.compare(
        get_host_registry().get_host(hostId),
        localPath,
        remotePath,
        exclude or []
    )

    return CompareResult(
        local_path=localPath,
        remote_path=remotePath,
        added=comparison.added,
        changed=comparison.changed,
        deleted=comparison.deleted
    )

@mcp.tool()
def ssh_sync_to_remote(hostId: str, localPath: str, remotePath: str,
                       exclude: List[str] = None, deleteExtra: bool = False,
                       dryRun: bool = False) -> SyncResult:
    """Sync local directory to remote"""
    policy = get_policy()
    policy.check_path(remotePath)

    syncer = get_syncer()

    result = syncer.sync_to_remote(
        get_host_registry().get_host(hostId),
        localPath,
        remotePath,
        exclude or [],
        deleteExtra,
        dryRun
    )

    return SyncResult(
        direction="push",
        local_path=localPath,
        remote_path=remotePath,
        uploaded=result.uploaded,
        skipped=result.skipped,
        deleted=result.deleted,
        dry_run=dryRun
    )
```

#### 2.6 Service Tools
```python
# mcp_server/tools/services.py

@mcp.tool()
def ssh_service_status(hostId: str, service: str) -> ServiceStatusResult:
    """Check service status"""
    conn = get_connection(hostId)
    status = conn.get_service_status(service)

    return ServiceStatusResult(
        service=service,
        status=status.status,
        enabled=status.enabled,
        active=status.active
    )

@mcp.tool()
def ssh_service_restart(hostId: str, service: str) -> ServiceRestartResult:
    """Restart service"""
    policy = get_policy()
    policy.check_service_action(hostId, service, "restart")

    conn = get_connection(hostId)
    result = conn.restart_service(service)

    return ServiceRestartResult(
        service=service,
        success=result.success,
        previous_status=result.previous,
        new_status=result.current
    )
```

---

### Phase 3: Interactive Terminal (Week 4)
**Goal:** Add real shell session support

#### 3.1 Session Management Tools
```python
# mcp_server/tools/session.py

@mcp.tool()
def ssh_open_session(hostId: str, rows: int = 24,
                     cols: int = 80) -> OpenSessionResult:
    """Open interactive shell session"""
    session_mgr = get_session_manager()

    session_id = session_mgr.create_session(
        hostId,
        get_host_registry().get_host(hostId),
        rows,
        cols
    )

    return OpenSessionResult(session_id=session_id)

@mcp.tool()
def ssh_write_input(sessionId: str, input: str) -> WriteInputResult:
    """Send input to session"""
    session_mgr = get_session_manager()
    session_mgr.write(sessionId, input)

    return WriteInputResult(session_id=sessionId, success=True)

@mcp.tool()
def ssh_read_output(sessionId: str, cursor: int = 0) -> ReadOutputResult:
    """Read output from session"""
    session_mgr = get_session_manager()
    output = session_mgr.read(sessionId, cursor)

    return ReadOutputResult(
        session_id=sessionId,
        output=output.text,
        next_cursor=output.next_cursor,
        closed=output.closed
    )

@mcp.tool()
def ssh_close_session(sessionId: str) -> CloseSessionResult:
    """Close session"""
    session_mgr = get_session_manager()
    session_mgr.close(sessionId)

    return CloseSessionResult(session_id=sessionId, success=True)
```

---

### Phase 4: Advanced Tools (Week 5+)
**Goal:** Add monitoring, logging, and deployment tools

#### 4.1 Monitoring Tools
```python
@mcp.tool()
def ssh_tail_file(hostId: str, path: str, lines: int = 100) -> TailResult:
    """Tail log file"""
    conn = get_connection(hostId)
    log_lines = conn.tail(path, lines)

    return TailResult(path=path, lines=log_lines)

@mcp.tool()
def ssh_system_info(hostId: str) -> SystemInfoResult:
    """Get system information"""
    conn = get_connection(hostId)
    info = conn.get_system_info()

    return SystemInfoResult(
        hostname=info.hostname,
        os=info.os,
        cpu_cores=info.cpu_cores,
        memory_gb=info.memory_gb,
        disk_usage=info.disk_usage
    )
```

#### 4.2 Deployment Tools
```python
@mcp.tool()
def ssh_deploy(hostId: str, localPath: str, remotePath: str,
               pre_command: str = None, post_command: str = None) -> DeployResult:
    """Deploy with pre/post hooks"""
    # Sync files
    sync_result = ssh_sync_to_remote(hostId, localPath, remotePath)

    # Run pre-command
    if pre_command:
        exec_result = ssh_exec(hostId, pre_command)

    # Restart service
    restart_result = ssh_service_restart(hostId, "app")

    return DeployResult(
        sync=sync_result,
        pre_command=exec_result if pre_command else None,
        service_restart=restart_result
    )
```

---

## Directory Structure (Final)

```
ssh-remote-tool/
├── mcp_server/
│   ├── __init__.py
│   ├── main.py              # MCP server entry point
│   └── tools/
│       ├── __init__.py
│       ├── hosts.py         # Host management tools
│       ├── exec.py          # Command execution
│       ├── files.py         # File operations
│       ├── transfer.py      # Upload/download
│       ├── sync.py          # Directory sync
│       ├── services.py      # Service control
│       ├── session.py       # Interactive terminal
│       ├── monitoring.py    # Monitoring & logs
│       └── deploy.py        # Deployment tools
│
├── core/
│   ├── __init__.py
│   ├── host_registry.py     # Host configuration
│   ├── policy.py            # Security policies
│   ├── audit.py             # Audit logging
│   ├── credentials_manager.py # Encrypted storage
│   ├── connection_pool.py   # Connection pooling
│   └── base_tool.py         # Tool base class
│
├── ssh/
│   ├── __init__.py
│   ├── client.py            # SSH client wrapper
│   ├── transfer.py          # SFTP/SCP operations
│   ├── syncer.py            # Directory sync
│   └── session.py           # PTY sessions
│
├── models/
│   ├── __init__.py
│   ├── requests.py          # Request models
│   └── responses.py         # Response models (Pydantic)
│
├── config/
│   ├── hosts.yaml           # Host registry
│   └── policy.yaml          # Security policies
│
├── tests/
│   ├── test_core.py
│   ├── test_tools.py
│   ├── test_integration.py
│   └── test_security.py
│
├── docs/
│   ├── README.md
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── SECURITY.md
│
└── working/                 # Legacy implementation (reference)
```

---

## Host Registry Format

**config/hosts.yaml:**
```yaml
hosts:
  dev-server:
    hostname: "10.0.0.10"
    port: 22
    username: "devuser"
    auth_type: "ssh_key"
    key_path: "~/.ssh/id_rsa"
    allowed_tools:
      - exec
      - files
      - sync
      - services
      - session
    tags:
      - dev
      - linux

  staging-server:
    hostname: "10.0.0.20"
    port: 22
    username: "deploy"
    auth_type: "password"
    allowed_tools:
      - exec
      - files
      - sync
      - services
    tags:
      - staging
      - linux

  prod-server:
    hostname: "10.0.0.30"
    port: 22
    username: "deploy"
    auth_type: "ssh_key"
    key_path: "~/.ssh/deploy_key"
    allowed_tools:
      - exec
      - files
      - services
    tags:
      - prod
      - linux
```

---

## Security Policy Format

**config/policy.yaml:**
```yaml
command_blacklist:
  - "rm -rf /"
  - "mkfs"
  - "dd if=/dev/zero"
  - "shutdown"
  - "reboot"
  - ":(){ :|:& };:"  # Fork bomb

path_blacklist:
  - "/etc"
  - "/usr/bin"
  - "/root"
  - "/var/lib"
  - "~/.ssh"

host_restrictions:
  prod-server:
    allowed_commands:
      - "ls"
      - "cat"
      - "git status"
      - "systemctl status"
    blocked_commands:
      - "rm"
      - "mv"
      - "chmod"
      - "systemctl restart"
    require_approval: true
```

---

## Migration Strategy

### From Current Implementation

1. **Week 1: Core Infrastructure**
   - Create new directory structure
   - Implement core components
   - Add security fixes

2. **Week 2: Migrate Tools**
   - Migrate existing 8 tools to new structure
   - Add host registry
   - Add policy layer
   - Test thoroughly

3. **Week 3: Add New Tools**
   - Add host management tools
   - Add file operation tools
   - Add sync tools
   - Add service tools

4. **Week 4: Interactive Terminal**
   - Implement session manager
   - Add PTY support
   - Add session tools

5. **Week 5+: Advanced Features**
   - Monitoring tools
   - Deployment tools
   - Advanced sync features

---

## Success Criteria

### Phase 1 Complete When:
- ✅ Core components implemented and tested
- ✅ Security fixes applied
- ✅ Connection pooling working
- ✅ All 8 existing tools migrated
- ✅ 10x performance improvement

### Phase 2 Complete When:
- ✅ 20+ tools implemented
- ✅ Host registry active
- ✅ Policy layer enforcing
- ✅ Audit logging active
- ✅ All tools tested

### Phase 3 Complete When:
- ✅ Interactive terminal working
- ✅ 30+ tools total
- ✅ Production-ready security
- ✅ Comprehensive documentation
- ✅ >80% test coverage

---

## Next Steps

1. **Review this plan** and confirm approach
2. **Start Phase 1** - Core infrastructure
3. **Apply security fixes** immediately
4. **Migrate existing tools** to new structure
5. **Add new tools** incrementally
6. **Test thoroughly** at each phase

**This plan provides a clean, modular, secure, and maintainable SSH MCP server implementation.**
