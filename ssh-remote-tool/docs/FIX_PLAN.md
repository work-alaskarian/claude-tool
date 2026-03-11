# SSH MCP Server Fix Plan - Step by Step

## Current Status:
✅ SSH MCP Server is FULLY FUNCTIONAL
✅ Server speaks MCP protocol correctly
✅ All 5 tools exposed with proper schemas
✅ Config file updated with PYTHONPATH

## Problem:
Claude Desktop is NOT loading the SSH MCP server

---

## Step-by-Step Fix Procedure:

### STEP 1: Complete Shutdown (CRITICAL)

**Option A: Use the script (EASIEST)**
```bash
cd "C:\Users\ASK 1\Documents\yousef\claude-tool\ssh-remote-tool"
restart_claude_desktop.bat
```

**Option B: Manual shutdown**
1. Close Claude Desktop
2. Open Task Manager (Ctrl+Shift+Esc)
3. Find and end these processes:
   - Claude Desktop.exe
   - Claude.exe
   - Claude Desktop Helper.exe
4. Wait 10 seconds

### STEP 2: Clear Claude Desktop Cache

```bash
# Delete cache folders
rmdir /s /q "%APPDATA%\Claude\Cache"
rmdir /s /q "%APPDATA%\Claude\Code Cache"
```

### STEP 3: Restart Claude Desktop

1. Launch Claude Desktop
2. **Wait 30 seconds** (MCP servers load asynchronously)
3. Start a NEW chat (not an existing one)

### STEP 4: Test Tool Availability

**Ask Claude Desktop:**
```
What tools do you have available?
```

**Expected Result:**
You should SEE these tools in the list:
- ✅ ssh_execute
- ✅ ssh_gpu_status
- ✅ ssh_system_info
- ✅ ssh_mkdir
- ✅ ssh_list_files

### STEP 5: Test GPU Tool

**Ask Claude Desktop:**
```
Check the GPU on alaskarian's server
```

**Expected Result:**
```
GPU Name: NVIDIA GeForce RTX 4060
Memory: 8188 MB total
Temperature: ~30-40°C
Utilization: 0-5%
```

---

## If It STILL Doesn't Work:

### Diagnostic Command 1: Check Config
```bash
type "%APPDATA%\Claude\claude_desktop_config.json"
```

### Diagnostic Command 2: Test Server Directly
```bash
cd "C:\Users\ASK 1\Documents\yousef\claude-tool\ssh-remote-tool"
py test_mcp_stdio.py
```

### Diagnostic Command 3: Check Logs
```bash
notepad "%APPDATA%\Claude\logs\main.log"
```
Look for errors containing "mcp" or "ssh"

---

## What We Fixed:

### Fix 1: Added PYTHONPATH
```json
"env": {
  "PYTHONPATH": "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool"
}
```
This ensures Python can find ssh_manager and config modules.

### Fix 2: Removed Namespace Collision
Removed `import mcp.server.stdio` from ssh_mcp_server.py which was shadowing the FastMCP instance.

### Fix 3: Used "py" Command
Changed from "python" to "py" to use the actual Python installation instead of Windows Store shortcut.

---

## Expected Timeline:

1. Shutdown: 1 minute
2. Clear cache: 30 seconds
3. Restart Claude Desktop: 2 minutes
4. Wait for MCP loading: 30 seconds
5. Test tools: 2 minutes

**Total: ~6 minutes**

---

## Success Criteria:

✅ Claude Desktop shows SSH tools in tool list
✅ "Check GPU on alaskarian's server" works
✅ GPU information displays correctly
✅ All 5 tools functional

---

## Troubleshooting:

**If tools still don't appear:**
1. Check Claude Desktop is actually closed (Task Manager)
2. Check config file is not corrupted
3. Try alternative config (see Phase 2.2 in full plan)
4. Check Windows Event Viewer for Python errors

**If GPU check fails:**
1. Verify SSH connection: `py ssh.py alaskarian "whoami"`
2. Check nvidia-smi is installed on server
3. Check credentials are saved in ~/.ssh-remote/config.yaml

---

## Files Modified:

1. `C:/Users/ASK 1/AppData/Roaming/Claude/claude_desktop_config.json`
   - Added PYTHONPATH environment variable

2. `C:\Users\ASK 1\Documents\yousef\claude-tool\ssh-remote-tool\ssh_mcp_server.py`
   - Removed namespace collision

3. `C:\Users\ASK 1\Documents\yousef\claude-tool\ssh-remote-tool\restart_claude_desktop.bat`
   - Created shutdown script

---

## Next Steps After Success:

1. Test all 5 tools individually
2. Create setup guide for other servers
3. Document working configuration
4. Create verification script
