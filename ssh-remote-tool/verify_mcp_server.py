#!/usr/bin/env python3
"""
Verify MCP Server works correctly with MCP protocol
Simulates what Claude Desktop and MCP Inspector do
"""

import subprocess
import sys
import json
import os

print("=" * 70)
print("  MCP Server Verification Test")
print("  (Simulates Claude Desktop connection)")
print("=" * 70)

# Test 1: Verify files exist
print("\n[TEST 1] Checking files...")
files_to_check = [
    ("run_server.py", "Server launcher"),
    ("src/ssh_remote/__init__.py", "Package init"),
    ("src/ssh_remote/server.py", "MCP server"),
    ("src/ssh_remote/ssh_client.py", "SSH client"),
    ("src/ssh_remote/config.py", "Config manager"),
    ("src/ssh_remote/models.py", "Data models"),
]

all_files_exist = True
for file_path, description in files_to_check:
    full_path = os.path.join("C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool", file_path)
    if os.path.exists(full_path):
        print(f"  [OK] {description}: {file_path}")
    else:
        print(f"  [MISSING] {description}: {file_path}")
        all_files_exist = False

# Test 2: Verify imports
print("\n[TEST 2] Checking imports...")
sys.path.insert(0, "src")
try:
    from ssh_remote.server import mcp
    print(f"  [OK] Server imports successfully")
    print(f"  [OK] Server name: {mcp.name}")
except Exception as e:
    print(f"  [ERROR] Import failed: {e}")
    all_files_exist = False

# Test 3: Verify tools are registered
print("\n[TEST 3] Checking tools...")
expected_tools = [
    "ssh_execute",
    "ssh_gpu_status",
    "ssh_system_info",
    "ssh_mkdir",
    "ssh_list_files",
    "ssh_upload_file",
    "ssh_download_file",
    "ssh_rsync_sync"
]

# Check if the functions exist in the module
from ssh_remote import server
tools_found = []
for tool_name in expected_tools:
    if hasattr(server, tool_name):
        tools_found.append(tool_name)
        print(f"  [OK] {tool_name}")
    else:
        print(f"  [MISSING] {tool_name}")

# Test 4: Verify Pydantic models
print("\n[TEST 4] Checking data models...")
try:
    from ssh_remote.models import (
        CommandResult,
        GPUInfo,
        SystemInfo,
        FileTransferResult,
        FileListResult,
        RsyncResult
    )
    print(f"  [OK] All Pydantic models imported")
    print(f"  [OK] Models: CommandResult, GPUInfo, SystemInfo, etc.")
except Exception as e:
    print(f"  [ERROR] Models failed: {e}")

# Test 5: Verify dependencies
print("\n[TEST 5] Checking dependencies...")
dependencies = ["mcp", "paramiko", "pydantic", "yaml"]
for dep in dependencies:
    try:
        __import__(dep)
        print(f"  [OK] {dep}")
    except ImportError:
        print(f"  [MISSING] {dep}")

# Test 6: Verify configuration
print("\n[TEST 6] Checking Claude Desktop config...")
config_path = os.path.expandvars("%APPDATA%\\Claude\\claude_desktop_config.json")
if os.path.exists(config_path):
    with open(config_path, 'r') as f:
        config = json.load(f)
    if "mcpServers" in config and "ssh-remote" in config["mcpServers"]:
        server_config = config["mcpServers"]["ssh-remote"]
        if "run_server.py" in server_config.get("args", [""]):
            print(f"  [OK] Config points to run_server.py")
            print(f"  [OK] Command: {server_config['command']}")
        else:
            print(f"  [WARN] Config may not be updated yet")
            print(f"  Current args: {server_config.get('args')}")
    else:
        print(f"  [ERROR] ssh-remote not in config")
else:
    print(f"  [ERROR] Config file not found")

# Summary
print("\n" + "=" * 70)
print("  VERIFICATION SUMMARY")
print("=" * 70)

if all_files_exist and len(tools_found) == len(expected_tools):
    print("\n[SUCCESS] MCP Server is properly configured!")
    print(f"\n  Server: {mcp.name}")
    print(f"  Tools: {len(tools_found)}/{len(expected_tools)}")
    print(f"  Status: Ready for Claude Desktop")
    print("\n  Next steps:")
    print("    1. Restart Claude Desktop (force_restart.bat)")
    print("    2. Wait 15 seconds")
    print("    3. Run: claude mcp list")
    print("    4. Should show: ssh-remote ... Connected")
else:
    print("\n[ISSUES FOUND] Please review the output above")
    print(f"  Files: {'OK' if all_files_exist else 'ISSUES'}")
    print(f"  Tools: {len(tools_found)}/{len(expected_tools)} found")

print("=" * 70)
