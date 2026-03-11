# SSH Remote Execution - How It Works

## Current Implementation (Synchronous)

### Flow Diagram:
```
Claude CLI → MCP Server → SSH Client → Remote Server
     ↓            ↓            ↓              ↓
  Request     Tool Call    Connection    Execute Cmd
     ↓            ↓            ↓              ↓
  Response    Return Result   Get Output   Result
     ↓            ↓            ↓              ↓
  Display     Structured     Parse        stdout/
  to User      JSON          stderr       stderr
```

---

## 1. Current Synchronous Model

### How It Works Now:

```python
# In ssh_mcp_server.py
@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None, password: str = None):
    """Execute command - WAITS for completion"""

    # Step 1: Get connection (from pool - fast!)
    ssh = get_ssh_connection(username, host, password)

    # Step 2: Execute command (BLOCKS until complete)
    ssh.connect()
    exit_code, stdout, stderr = ssh.execute_command(command, timeout=30)

    # Step 3: Return structured result
    return {
        "success": exit_code == 0,
        "exit_code": exit_code,
        "stdout": stdout,
        "stderr": stderr
    }
```

### Timeout Behavior:
- **Default timeout:** 30 seconds
- **If timeout:** Command is cancelled, returns error
- **If long-running:** Increase timeout parameter

### Example:
```
User: "Run 'nvidia-smi' on the server"

Flow:
1. Claude calls ssh_execute tool
2. MCP server connects to 192.168.0.199 (from pool: ~5ms)
3. Executes 'nvidia-smi' command
4. Waits for output (typically 100-500ms)
5. Returns GPU info to Claude
6. Claude displays to user

Total time: ~200ms (fast!)
```

---

## 2. Long-Running Commands

### Problem Commands:
```bash
# These take time - need special handling
pip install package-name         # Can take 2-5 minutes
docker build -t app .            # Can take 10+ minutes
rsync -av large_dir/ /backup/    # Depends on size
git clone large-repo             # Can take minutes
npm install                      # Can take 2-10 minutes
```

### Current Behavior:
```
❌ If command takes > 30 seconds → TIMEOUT
❌ User sees: "Command execution timed out"
❌ No progress updates
❌ Can't cancel mid-execution
```

---

## 3. Solution: Async Execution with Session Tracking

### Implementation Plan:

```python
# New tool for background execution
@mcp.tool()
def ssh_execute_async(username: str, command: str,
                      timeout: int = 600) -> AsyncExecuteResult:
    """
    Execute command in background, return session ID for tracking

    Returns immediately with session_id
    User can poll for status
    """

    # Start background thread
    session_id = generate_session_id()

    # Execute in background thread
    thread = threading.Thread(
        target=_execute_background,
        args=(session_id, username, command, timeout)
    )
    thread.start()

    return {
        "session_id": session_id,
        "status": "running",
        "message": "Command started in background"
    }

@mcp.tool()
def ssh_get_session_status(session_id: str) -> SessionStatusResult:
    """Check status of background command"""

    session = get_session(session_id)

    return {
        "session_id": session_id,
        "status": session.status,  # running/completed/failed
        "exit_code": session.exit_code,
        "stdout": session.stdout,
        "stderr": session.stderr,
        "progress": session.progress  # If available
    }
```

### User Experience:
```
User: "Install torch package on server"

Claude: I'll start the installation in the background.
[Calls ssh_execute_async]

Claude: Installation started! Session ID: abc123
This typically takes 2-5 minutes.

[2 minutes later]

User: "Check installation status"

Claude: Let me check that for you.
[Calls ssh_get_session_status]

Claude: Installation is 60% complete...
Still running. I'll check again in a minute.

[3 minutes later]

User: "Check status again"

Claude: Installation complete! ✓
Successfully installed torch-2.1.0
```

---

## 4. Progress Tracking Options

### Option A: Output Parsing (Simple)
```python
def _track_progress(output_line: str) -> Optional[int]:
    """Parse progress from command output"""

    # pip install progress
    if "Downloading" in output_line:
        return extract_percentage(output_line)

    # rsync progress
    if output_line.endswith("%"):
        return int(output_line.strip().rstrip("%"))

    return None
```

### Option B: Periodic Checks
```python
# Check file size during transfer
def check_transfer_progress(remote_path: str) -> int:
    """Get current size of file being transferred"""

    cmd = f"ls -lh {remote_path} | awk '{{print $5}}'"
    size = execute_command(cmd)

    return parse_size(size)
```

### Option C: Process Monitoring
```python
def get_process_info(pid: int) -> dict:
    """Get info about running process"""

    cmd = f"ps -p {pid} -o pid,pcpu,pmem,etime"
    output = execute_command(cmd)

    return {
        "pid": pid,
        "cpu_percent": parse_cpu(output),
        "memory_percent": parse_mem(output),
        "elapsed_time": parse_time(output)
    }
```

---

## 5. Data Flow - Real Examples

### Example 1: Quick Command (< 1 second)
```
User: "Check GPU status"

Timeline:
T+0ms:    Claude calls ssh_gpu_status
T+5ms:    Connection retrieved from pool
T+10ms:   Command sent: nvidia-smi
T+150ms:  Output received
T+155ms:  Parsed into structured data
T+160ms:  Returned to Claude
T+165ms:  Displayed to user

User sees result in ~165ms (FEELS INSTANT)
```

### Example 2: Medium Command (5-10 seconds)
```
User: "List all files in home directory with details"

Timeline:
T+0ms:    Claude calls ssh_execute
T+5ms:    Connection retrieved
T+10ms:   Command sent: ls -la ~
T+8000ms: Output received (large directory)
T+8010ms: Parsed
T+8015ms: Returned to Claude
T+8020ms:  Displayed to user

User waits 8 seconds - sees progress indicator
```

### Example 3: Long Command (async, recommended)
```
User: "Download large dataset"

Claude: This will take several minutes. I'll run it in background.

Timeline:
T+0ms:    Claude calls ssh_execute_async
T+5ms:    Background thread started
T+10ms:   Returns session_id immediately
T+15ms:   Claude displays: "Started! Session: xyz789"

[User continues working...]

T+30000ms (30 sec later):
User: "Check download status"
Claude calls ssh_get_session_status
Returns: "50% complete, 150MB/300MB downloaded"

T+120000ms (2 min later):
User: "Check status again"
Returns: "Complete! 300MB downloaded"
```

---

## 6. Current Timeout Behavior

### In `working/ssh_manager.py`:
```python
def execute_command(self, command: str, timeout: int = 30):
    """Execute command with timeout"""

    stdin, stdout, stderr = self.client.exec_command(
        command,
        timeout=timeout  # ← Timeout in seconds
    )

    # Read output
    stdout_text = stdout.read().decode('utf-8')
    stderr_text = stderr.read().decode('utf-8')
    exit_code = stdout.channel.recv_exit_status()

    return exit_code, stdout_text, stderr_text
```

### Timeout Hierarchy:
```
Connection timeout:  30 seconds (default)
Command timeout:     30 seconds (default)
Total:               60 seconds max
```

### Custom Timeout:
```python
# For long-running commands
exit_code, stdout, stderr = ssh.execute_command(
    "pip install torch",
    timeout=600  # 10 minutes
)
```

---

## 7. Data Transfer Mechanisms

### Small Data (< 1MB)
```python
# Direct return in response
return {
    "success": True,
    "data": output  # stdout/stderr text
}
```

### Medium Data (1MB - 100MB)
```python
# Stream through SFTP
def read_file_chunks(remote_path: str, chunk_size: int = 8192):
    """Read file in chunks"""

    sftp = client.open_sftp()
    with sftp.file(remote_path, 'r') as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            yield chunk
```

### Large Data (> 100MB)
```python
# Use rsync with progress
def sync_with_progress(local_path: str, remote_path: str):
    """Sync with progress tracking"""

    cmd = f"rsync -av --progress {local_path} {remote_path}"
    exit_code, stdout, stderr = ssh.execute_command(cmd)

    # Parse progress from output
    for line in stderr.split('\n'):
        if '%' in line:
            progress = parse_progress(line)
            update_progress(progress)
```

---

## 8. Current MCP Data Flow

### Request Format:
```json
{
  "method": "tools/call",
  "params": {
    "name": "ssh_execute",
    "arguments": {
      "username": "alaskarian",
      "command": "ls -la",
      "host": "192.168.0.199"
    }
  }
}
```

### Response Format:
```json
{
  "content": [
    {
      "type": "text",
      "text": "Command executed successfully:\n\ntotal 48\ndrwxr-xr-x 12 alaskarian alaskarian 4096 Mar 10 10:00 ."
    }
  ]
}
```

---

## 9. Handling Slow Responses

### Current Limitations:
❌ No progress indicator during execution
❌ User waits without feedback
❌ Can't cancel long commands
❌ Timeout after 30 seconds

### Recommended Solutions:

#### Quick Fix: Increase Timeout
```python
# In tool call
@mcp.tool()
def ssh_execute(username: str, command: str,
                timeout: int = 300):  # 5 minutes
    """Execute with longer timeout"""
```

#### Better Solution: Background Execution
```python
# Implement async execution (see Section 3)
@mcp.tool()
def ssh_execute_async(username: str, command: str):
    """Start command in background"""
    # Returns immediately with session_id
```

#### Best Solution: Interactive Session
```python
# Full PTY session with real-time output
@mcp.tool()
def ssh_open_session(username: str):
    """Open interactive shell session"""

    session = create_pty_session(username)

    return {
        "session_id": session.id,
        "message": "Session opened. Use ssh_write_input and ssh_read_output"
    }
```

---

## 10. Recommended Implementation

### Phase 1: Quick Win (Current)
✅ Increase default timeout to 5 minutes
✅ Add timeout parameter to all tools

### Phase 2: Background Tasks (Next)
✅ Add ssh_execute_async tool
✅ Add ssh_get_session_status tool
✅ Store session state in memory

### Phase 3: Interactive Sessions (Advanced)
✅ Implement PTY session manager
✅ Real-time output streaming
✅ Cancel capability

---

## Summary

**Current State:**
- Synchronous execution (waits for completion)
- 30-second timeout
- Fast for quick commands (< 1s)
- Timeout on long commands

**For Long Commands:**
1. Use async execution (session-based)
2. Poll for status
3. Get progress updates
4. Cancel if needed

**For Interactive Sessions:**
1. Open PTY session
2. Write input
3. Read output
4. Close when done

---

**Next:** Would you like me to implement the async execution with session tracking?
