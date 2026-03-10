#!/usr/bin/env python3
"""
Verify SSH MCP server is correctly configured for Claude CLI
"""

import subprocess
import sys
import json
from pathlib import Path

print("="*60)
print("SSH MCP Server - Claude CLI Configuration Verification")
print("="*60)

# Check plugin files exist
plugin_dir = Path.home() / ".claude" / "plugins" / "ssh-remote"
mcp_json = plugin_dir / ".mcp.json"
plugin_json = plugin_dir / ".claude-plugin" / "plugin.json"

print(f"\n[1] Plugin Directory: {plugin_dir}")
print(f"    Exists: {plugin_dir.exists()}")

print(f"\n[2] MCP Config: {mcp_json}")
print(f"    Exists: {mcp_json.exists()}")

if mcp_json.exists():
    with open(mcp_json) as f:
        mcp_config = json.load(f)
    print(f"    Server name: {list(mcp_config.keys())[0]}")
    print(f"    Type: {mcp_config['ssh-remote']['type']}")
    print(f"    Command: {mcp_config['ssh-remote']['command']}")
    print(f"    Args: {mcp_config['ssh-remote']['args']}")

print(f"\n[3] Plugin Metadata: {plugin_json}")
print(f"    Exists: {plugin_json.exists()}")

if plugin_json.exists():
    with open(plugin_json) as f:
        plugin_meta = json.load(f)
    print(f"    Name: {plugin_meta['name']}")
    print(f"    Display Name: {plugin_meta['displayName']}")

# Check installed plugins
installed_plugins = Path.home() / ".claude" / "plugins" / "installed_plugins.json"
print(f"\n[4] Installed Plugins: {installed_plugins}")
print(f"    Exists: {installed_plugins.exists()}")

if installed_plugins.exists():
    with open(installed_plugins) as f:
        plugins = json.load(f)
    print(f"    SSH Remote registered: {'ssh-remote' in plugins['plugins']}")

# Test server startup
print(f"\n[5] Testing Server Startup...")
server_script = Path("C:/Users/ASK 1/Documents/yousef/claude-tool/ssh-remote-tool/ssh_mcp_server.py")
print(f"    Server script: {server_script}")
print(f"    Exists: {server_script.exists()}")

if server_script.exists():
    try:
        # Test import
        sys.path.insert(0, str(Path("C:/Users/ASK 1/Documents/yousef/claude-tool/ssh-remote-tool")))
        from ssh_mcp_server import mcp

        print(f"    [OK] Server imports successfully")

        # List tools
        import asyncio

        async def check_tools():
            tools = await mcp.list_tools()
            print(f"    [OK] Tools available: {len(tools)}")
            for tool in tools:
                print(f"       - {tool.name}")

        asyncio.run(check_tools())

    except Exception as e:
        print(f"    [FAIL] Error: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "="*60)
print("VERIFICATION COMPLETE")
print("="*60)
print("\nNext Steps:")
print("1. Start a NEW Claude CLI session")
print("2. Ask: 'What tools do you have available?'")
print("3. Look for: ssh_execute, ssh_gpu_status, ssh_system_info, ssh_mkdir, ssh_list_files")
print("4. Test: 'Check the GPU on alaskarian's server'")
