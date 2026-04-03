#!/usr/bin/env python3
"""Test MCP server directly by importing and checking tools"""

import sys
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

print("=" * 60)
print("  MCP Server Direct Test")
print("=" * 60)

try:
    from ssh_remote.server import mcp

    print("\n[1] Server loaded successfully")
    print(f"    Name: {mcp.name}")

    print("\n[2] Server is ready to run")
    print("    FastMCP tools are registered via decorators")

    print("\n[3] Testing tool decorators exist...")
    # Import and check if the module has the expected functions
    from ssh_remote import server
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

    found_count = 0
    for tool_name in expected_tools:
        if hasattr(server, tool_name):
            func = getattr(server, tool_name)
            if callable(func):
                print(f"    [OK] {tool_name}")
                found_count += 1
            else:
                print(f"    [WARN] {tool_name} exists but not callable")
        else:
            print(f"    [MISSING] {tool_name}")

    print(f"\n[4] Summary: {found_count}/{len(expected_tools)} tools found")

    if found_count == len(expected_tools):
        print("\n[SUCCESS] All tools are properly defined!")
        print("\nThe MCP server should expose these tools when running.")
        print("If tools don't appear in Claude Desktop, check:")
        print("  1. Config file path is correct")
        print("  2. Python executable path is correct")
        print("  3. No errors in Claude Desktop logs")
    else:
        print("\n[WARNING] Some tools are missing!")

except Exception as e:
    print(f"\n[ERROR] {e}")
    import traceback
    traceback.print_exc()

print("=" * 60)
