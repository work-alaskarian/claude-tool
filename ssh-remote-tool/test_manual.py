#!/usr/bin/env python3
"""Manual test of MCP server communication"""
import subprocess
import json
import sys

print("Testing MCP Server manually...")
print("=" * 60)

# Start the server
proc = subprocess.Popen(
    [sys.executable, "run_server.py"],
    stdin=subprocess.PIPE,
    stdout=subprocess.PIPE,
    stderr=subprocess.PIPE,
    text=True,
    cwd="C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool"
)

print("[1] Server started, PID:", proc.pid)

# Send initialize request
init_request = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2024-11-05",
        "capabilities": {},
        "clientInfo": {
            "name": "test-client",
            "version": "1.0.0"
        }
    }
}

print("\n[2] Sending initialize request...")
print(json.dumps(init_request, indent=2))

try:
    # Write request to stdin
    proc.stdin.write(json.dumps(init_request) + "\n")
    proc.stdin.flush()

    # Wait a bit for response
    import time
    time.sleep(2)

    # Check if process is still running
    if proc.poll() is None:
        print("\n[3] Server is running...")
        print("    Process is alive")

        # Try to read stdout
        try:
            # Set non-blocking or timeout
            import select
            import os

            # Check if there's data to read
            if select.select([proc.stdout], [], [], 1)[0]:
                output = proc.stdout.read(1024)
                print("\n[4] Server response:")
                print(output)
            else:
                print("\n[4] No immediate output (waiting for initialized...)")

                # Send initialized notification
                initialized_notif = {
                    "jsonrpc": "2.0",
                    "method": "notifications/initialized"
                }
                proc.stdin.write(json.dumps(initialized_notif) + "\n")
                proc.stdin.flush()

                time.sleep(1)

                # List tools request
                list_tools = {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/list"
                }
                proc.stdin.write(json.dumps(list_tools) + "\n")
                proc.stdin.flush()

                time.sleep(2)

                if select.select([proc.stdout], [], [], 1)[0]:
                    output = proc.stdout.read(4096)
                    print("\n[5] Tools list response:")
                    print(output[:1000])  # First 1000 chars

        except Exception as e:
            print(f"\n[ERROR] Reading output: {e}")

        # Terminate
        print("\n[6] Terminating server...")
        proc.terminate()
        proc.wait(timeout=5)
        print("    Server terminated")

    else:
        print(f"\n[ERROR] Server exited with code: {proc.returncode}")
        stderr = proc.stderr.read()
        if stderr:
            print("    Stderr:", stderr)

except Exception as e:
    print(f"\n[ERROR] {e}")
    import traceback
    traceback.print_exc()
    proc.kill()

print("=" * 60)
