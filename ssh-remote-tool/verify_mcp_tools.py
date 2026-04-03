#!/usr/bin/env python3
"""
Verify MCP Server Tools Discovery
Checks that all 8 tools are properly registered and discoverable
"""

import sys
import json
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

from ssh_remote.server import mcp


def main():
    print("="*70)
    print("  MCP SERVER TOOLS DISCOVERY VERIFICATION")
    print("="*70)

    # Get all tools from the MCP server
    tools = mcp._tools

    print(f"\n[OK] MCP Server initialized: {mcp.name}")
    print(f"[OK] Total tools registered: {len(tools)}")

    expected_tools = {
        "ssh_execute": "Execute shell commands on remote server",
        "ssh_system_info": "Get system information (hostname, CPU, RAM, disk, GPU)",
        "ssh_list_files": "List files in directory on remote server",
        "ssh_mkdir": "Create directory on remote server",
        "ssh_gpu_status": "Get GPU information using nvidia-smi",
        "ssh_upload_file": "Upload file from local to remote server",
        "ssh_download_file": "Download file from remote to local",
        "ssh_rsync_sync": "Sync directories using rsync over SSH",
    }

    print("\n" + "-"*70)
    print("Registered Tools:")
    print("-"*70)

    all_found = True
    for tool_name, description in expected_tools.items():
        if tool_name in tools:
            print(f"  [OK] {tool_name}")
            print(f"       {description}")
        else:
            print(f"  [MISSING] {tool_name}")
            all_found = False

    print("-"*70)

    # Additional verification - check server metadata
    print("\nServer Metadata:")
    print(f"  Name: {mcp.name}")
    print(f"  Instructions: {mcp.instructions[:80]}...")

    # Print JSON representation for verification
    print("\n" + "="*70)
    print("  TOOLS MANIFEST (JSON)")
    print("="*70)

    tools_manifest = []
    for tool_name in expected_tools.keys():
        if tool_name in tools:
            tool = tools[tool_name]
            tools_manifest.append({
                "name": tool_name,
                "description": tool.description,
                "parameters": tool.parameters_schema
            })

    print(json.dumps(tools_manifest, indent=2))

    print("\n" + "="*70)
    if all_found:
        print("  VERIFICATION PASSED - ALL 8 TOOLS DISCOVERABLE")
    else:
        print("  VERIFICATION FAILED - SOME TOOLS MISSING")
    print("="*70 + "\n")

    return all_found


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
