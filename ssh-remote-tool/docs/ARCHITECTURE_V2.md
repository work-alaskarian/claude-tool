# SSH Remote MCP Server - Architecture Specification v2

## Core Concept

**One MCP server** (`ssh_remote`) that exposes focused tools for remote SSH operations.

**Flow:** `AI/client` → `MCP tool call` → `MCP server` → `SSH to remote server`

---

## Tool Groups (Priority Order)

### Group 1: Host Management
- `ssh.list_hosts` - List available servers
- `ssh.get_host_info` - Get host details

### Group 2: Commands (START HERE)
- `ssh.exec` - Execute single command

### Group 3: Files
- `ssh.list_dir` - List directory contents
- `ssh.read_file` - Read file content
- `ssh.write_file` - Write file content
- `ssh.edit_file` - Find and replace in file (better than full rewrite)

### Group 4: Transfer
- `ssh.upload_file` - Upload local to remote
- `ssh.download_file` - Download remote to local

### Group 5: Sync
- `ssh.compare_dirs` - Compare local and remote directories
- `ssh.sync_to_remote` - Sync local → remote
- `ssh.sync_from_remote` - Sync remote → local

### Group 6: Services & Monitoring
- `ssh.service_status` - Check service state
- `ssh.service_restart` - Restart service
- `ssh.tail_file` - Tail log file

### Group 7: Interactive Terminal (ADD LATER)
- `ssh.open_session` - Open shell session
- `ssh.write_input` - Send input to session
- `ssh.read_output` - Read session output
- `ssh.close_session` - Close session

---

## Proposed Directory Structure

```
ssh-remote-tool/
├── mcp_server/
│   ├── __init__.py
│   ├── main.py              # MCP server entry point
│   └── tools/
│       ├── __init__.py
│       ├── hosts.py         # Host management tools
│       ├── exec.py          # Command execution tools
│       ├── files.py         # File operations
│       ├── transfer.py      # Upload/download
│       ├── sync.py          # Directory sync
│       ├── services.py      # Service control
│       └── session.py       # Interactive terminal (later)
│
├── core/
│   ├── __init__.py
│   ├── host_registry.py     # Host configuration management
│   ├── policy.py            # Security & permission layer
│   ├── audit.py             # Audit logging
│   └── session_manager.py   # Interactive session tracking
│
├── ssh/
│   ├── __init__.py
│   ├── client.py            # SSH client wrapper
│   ├── transfer.py          # SFTP/SCP operations
│   └── syncer.py            # Directory comparison & sync
│
├── config/
│   ├── hosts.yaml           # Host registry configuration
│   └── policy.yaml          # Security policy configuration
│
├── tests/
│   ├── test_tools.py
│   ├── test_sync.py
│   └── test_security.py
│
├── scripts/
│   ├── setup_mcp.py         # MCP server setup
│   └── migrate_config.py    # Migrate from old config
│
└── docs/
    ├── ARCHITECTURE.md
    ├── API.md
    └── SECURITY.md
```

---

## Component Responsibilities

### `core/host_registry.py`
- Stores allowed servers
- Maps `hostId` → connection info (hostname, port, username, auth)
- Validates host access requests
- Supports multiple auth types (password, ssh_key)

### `core/policy.py`
- Checks which commands are allowed
- Validates path access (block dangerous paths)
- Enforces tool-level permissions per host
- Implements approval workflow for dangerous operations

### `core/audit.py`
- Logs every action (who, what, when, result)
- Structured log format for SIEM integration
- Retention and rotation policies

### `core/session_manager.py`
- Creates unique session IDs
- Tracks active shell sessions
- Manages session state (stdin/stdout buffers, cursor position)
- Handles session cleanup and timeouts

### `ssh/client.py`
- Opens SSH connections
- Runs commands with timeout
- Manages connection pooling
- Handles authentication (password, key)

### `ssh/transfer.py`
- SFTP/SCP file transfer
- Progress tracking
- Resume capability for large files

### `ssh/syncer.py`
- Compares local/remote directories
- Detects added, changed, deleted files
- Efficient transfer (only changed files)
- Supports exclude patterns, dry-run, deleteExtra

---

## Host Registry Format

```yaml
# config/hosts.yaml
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
      - session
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
    # NO sync, NO session on prod
    tags:
      - prod
      - linux
```

---

## Tool Input/Output Examples

### `ssh.exec`

**Input:**
```json
{
  "hostId": "staging-server",
  "command": "docker ps",
  "cwd": "/var/www/app",
  "timeoutSec": 15
}
```

**Output:**
```json
{
  "hostId": "staging-server",
  "command": "docker ps",
  "stdout": "CONTAINER ID   IMAGE     STATUS\nabc123      nginx:latest  Up 2 hours",
  "stderr": "",
  "exitCode": 0,
  "timedOut": false
}
```

### `ssh.read_file`

**Input:**
```json
{
  "hostId": "staging-server",
  "path": "/var/www/app/.env"
}
```

**Output:**
```json
{
  "path": "/var/www/app/.env",
  "content": "APP_ENV=staging\nDEBUG=false\nPORT=3000",
  "size": 35,
  "modified": "2026-03-10T10:30:00Z"
}
```

### `ssh.edit_file`

**Input:**
```json
{
  "hostId": "staging-server",
  "path": "/app/.env",
  "find": "DEBUG=false",
  "replace": "DEBUG=true"
}
```

**Output:**
```json
{
  "path": "/app/.env",
  "replacements": 1,
  "backup": "/app/.env.bak"
}
```

### `ssh.sync_to_remote`

**Input:**
```json
{
  "hostId": "staging-server",
  "localPath": "./app",
  "remotePath": "/var/www/app",
  "exclude": ["node_modules", ".git", "dist"],
  "deleteExtra": false,
  "dryRun": true
}
```

**Output:**
```json
{
  "uploaded": ["src/app.ts", "src/api.ts"],
  "skipped": ["package.json"],
  "deleted": [],
  "dryRun": true,
  "summary": "2 files would be uploaded"
}
```

### `ssh.service_restart`

**Input:**
```json
{
  "hostId": "staging-server",
  "service": "nginx"
}
```

**Output:**
```json
{
  "service": "nginx",
  "status": "restarted",
  "previousStatus": "running",
  "newStatus": "running"
}
```

---

## Implementation Phases

### Phase 1: Foundation (Current sprint)
- ✅ Refactor to new directory structure
- ✅ Implement host_registry.py
- ✅ Implement policy.py (basic)
- ✅ Implement audit.py (basic)
- ✅ Migrate existing tools to new structure
- ✅ Add `ssh.list_hosts` tool

### Phase 2: Core Tools
- ✅ Refine `ssh.exec` with policy checks
- ✅ Add `ssh.list_dir` tool
- ✅ Add `ssh.read_file` tool
- ✅ Add `ssh.write_file` tool
- ✅ Add `ssh.edit_file` tool

### Phase 3: Transfer & Sync
- ✅ Add `ssh.upload_file` tool
- ✅ Add `ssh.download_file` tool
- ✅ Implement ssh/syncer.py
- ✅ Add `ssh.compare_dirs` tool
- ✅ Add `ssh.sync_to_remote` tool
- ✅ Add `ssh.sync_from_remote` tool

### Phase 4: Services
- ✅ Add `ssh.service_status` tool
- ✅ Add `ssh.service_restart` tool
- ✅ Add `ssh.tail_file` tool

### Phase 5: Interactive Terminal (Future)
- ✅ Implement core/session_manager.py
- ✅ Add `ssh.open_session` tool
- ✅ Add `ssh.write_input` tool
- ✅ Add `ssh.read_output` tool
- ✅ Add `ssh.close_session` tool

---

## Security Model

### Policy Layers

1. **Host-level permissions**
   - Each host has `allowed_tools` list
   - prod servers don't get sync/session tools

2. **Command filtering**
   - Allow: `ls`, `cat`, `git status`, `docker ps`
   - Review: `rm`, `restart`, `chmod`
   - Block: `rm -rf /`, `shutdown`, `reboot`, `mkfs`

3. **Path restrictions**
   - Block dangerous paths: `/etc`, `/usr/bin`, `/root`, `/var/lib`
   - Require explicit allow for production paths

4. **Audit logging**
   - Log every action with timestamp, user, host, tool, result
   - Structured format for SIEM integration

5. **Approval workflow** (for dangerous ops)
   - Delete operations
   - Service restart on prod
   - Config changes on prod

---

## Migration from Current Implementation

### Current State
- 8 tools in single `ssh_mcp_server.py` file
- Flat config in `~/.ssh-remote/config.yaml`
- Username-based credential lookup
- No policy layer
- No audit logging

### Migration Steps
1. Create new directory structure
2. Implement `host_registry.py` (migrate existing hosts)
3. Implement `policy.py` (start empty/allow-all)
4. Implement `audit.py` (basic logging)
5. Move tool functions to `mcp_server/tools/` directory
6. Update tool implementations to use host_registry
7. Add policy checks to each tool
8. Add audit logging to each tool
9. Test all existing functionality
10. Add new tools per phase

### Compatibility
- Keep existing config format during migration
- Provide migration script
- Maintain backward compatibility where possible
- Document breaking changes clearly

---

## Testing Strategy

### Unit Tests
- Each component in isolation
- Mock SSH connections
- Test policy enforcement
- Test audit logging

### Integration Tests
- Real SSH connections to test server
- Test each tool end-to-end
- Test error handling
- Test timeout handling

### Security Tests
- Test policy violations
- Test path traversal attempts
- Test command injection attempts
- Test audit log completeness

### Performance Tests
- Large file transfers
- Many small files sync
- Concurrent connections
- Session memory usage

---

## Next Steps

1. **Team reviews this architecture document**
2. **Code reviewer assesses current code vs new structure**
3. **Architect creates detailed implementation plan**
4. **Component designer designs host_registry and policy modules**
5. **DevOps sets up new project structure**
6. **QA creates test plan for new architecture**
7. **Security specialist reviews security model**
8. **Begin phased implementation**

---

## Key Principles

1. **One tool = one responsibility**
2. **Structured I/O** (JSON-like with success, output, error)
3. **Safe boundaries** (no dangerous behavior by default)
4. **Host-based access control** (hostId, not raw IPs)
5. **Comprehensive audit** (log everything)
6. **Phased implementation** (start simple, add complexity)
7. **Interactive terminal last** (hardest, add later)

---

*This architecture prioritizes safety, clarity, and maintainability over feature count.*
