"""
Test if MCP server can run via stdio (like Claude Desktop does)
"""

import subprocess
import sys

print("Testing MCP Server via stdio...")

# This simulates how Claude Desktop starts the MCP server
cmd = [
    "py",
    r"C:\Users\ASK 1\Documents\yousef\claude-tool\ssh-remote-tool\ssh_mcp_server.py"
]

print(f"Command: {' '.join(cmd)}")
print("\nStarting server... (will timeout after 5 seconds)\n")

try:
    # Start the process
    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True
    )

    # Wait a bit for it to start
    import time
    time.sleep(2)

    # Check if it's still running
    poll_result = proc.poll()

    if poll_result is None:
        print("[OK] Server is running!")
        print("[OK] Process ID:", proc.pid)

        # Terminate it
        proc.terminate()
        proc.wait(timeout=5)
        print("[OK] Server stopped successfully")
    else:
        print(f"[FAIL] Server exited with code: {poll_result}")

        # Get stderr
        stdout, stderr = proc.communicate()
        if stderr:
            print(f"[FAIL] Stderr output:\n{stderr}")
        if stdout:
            print(f"[INFO] Stdout output:\n{stdout}")

except Exception as e:
    print(f"[FAIL] Error: {e}")
    import traceback
    traceback.print_exc()
