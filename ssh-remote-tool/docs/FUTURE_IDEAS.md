# Future Enhancements - SSH MCP Tools

## Ideas from Node.js Implementation

### 1. Rsync Directory Sync
The Node.js version had an `ssh_rsync` tool that could sync entire directories.

**Pros:**
- Efficient incremental transfers
- Can exclude patterns (node_modules, .git, etc.)
- Bidirectional sync (push/pull)
- Dry-run mode for testing

**Cons:**
- Requires rsync installed on Windows (complicated)
- More complex implementation

**Python Implementation Options:**
- Use subprocess to call rsync (if available)
- Implement pure Python sync using paramiko + file comparison
- Use library like `rsync` Python package

### 2. Auto-Install & Diagnostics Script
The Node.js auto-install script had good diagnostic patterns:

**Checks:**
- Python installation
- Required packages (paramiko, pydantic, mcp)
- MCP configuration
- SSH connectivity test

**Could implement:**
```bash
py ssh_cli.py --diagnose
py ssh_cli.py --auto-install
```

### 3. Connection Pooling
Node.js version maintained a connection pool. Python version creates new connections each time.

**Potential optimization:**
- Cache SSH connections in ssh_manager.py
- Reuse connections within a session
- Auto-close on timeout

### 4. Delete File Tool
Node.js had `ssh_delete` - Python doesn't have this yet.

**Easy to add:**
```python
@mcp.tool()
def ssh_delete_file(username: str, remote_path: str, ...) -> CommandResult:
    """Delete file on remote server"""
```

### 5. File Info Tool
Node.js had `getFileInfo` with detailed stats.

**Easy to add:**
```python
@mcp.tool()
def ssh_file_info(username: str, remote_path: str, ...) -> FileInfo:
    """Get detailed file information"""
```

## Priority

| Feature | Difficulty | Value | Priority |
|---------|-----------|-------|----------|
| Delete file | Low | Medium | 🔴 High |
| File info | Low | Medium | 🔴 High |
| Connection pooling | Medium | Low | 🟡 Medium |
| Directory sync | High | High | 🟢 Low (rsync complexity) |
| Auto-diagnose | Medium | Medium | 🟡 Medium |

## Current Status
- ✅ 7 tools working
- ✅ File upload/download
- ✅ All basic operations covered
- ✅ Configured globally in Claude CLI

No immediate need for enhancements - current implementation is solid!
