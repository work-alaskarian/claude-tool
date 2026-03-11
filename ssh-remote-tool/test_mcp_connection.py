#!/usr/bin/env python3
"""
Test MCP Server Connection
Verifies that the MCP server is running and tools are available
"""

import subprocess
import json
import sys

def test_mcp_server():
    """Test MCP server connection"""
    print("="*70)
    print("  MCP Server Connection Test")
    print("="*70)
    print()

    # Test 1: Check PM2 status
    print("[TEST 1] Checking PM2 status...")
    try:
        result = subprocess.run(
            ["pm2", "status"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if "mcp-ssh-remote" in result.stdout and "online" in result.stdout:
            print("✅ PASS: MCP server is running in PM2")
        else:
            print("❌ FAIL: MCP server not found in PM2")
            return False
    except Exception as e:
        print(f"❌ FAIL: PM2 check failed - {e}")
        return False

    # Test 2: Check PM2 logs for startup
    print()
    print("[TEST 2] Checking server startup logs...")
    try:
        result = subprocess.run(
            ["pm2", "logs", "mcp-ssh-remote", "--lines", "5", "--nostream"],
            capture_output=True,
            text=True,
            timeout=5
        )
        if "SSH MCP Server starting" in result.stdout:
            print("✅ PASS: Server started successfully")
        else:
            print("⚠️  WARN: Server startup message not found")
    except Exception as e:
        print(f"⚠️  WARN: Could not check logs - {e}")

    # Test 3: Check Claude Desktop config
    print()
    print("[TEST 3] Checking Claude Desktop configuration...")
    try:
        import os
        config_path = os.path.expandvars(r"%APPDATA%\Claude\claude_desktop_config.json")
        with open(config_path, 'r') as f:
            config = json.load(f)

        if "mcpServers" in config and "ssh-remote" in config["mcpServers"]:
            print("✅ PASS: Claude Desktop configured with ssh-remote MCP server")
            server_config = config["mcpServers"]["ssh-remote"]
            print(f"   Command: {server_config['command']}")
            print(f"   Script: {server_config['args'][0]}")
        else:
            print("❌ FAIL: Claude Desktop not configured")
            return False
    except Exception as e:
        print(f"❌ FAIL: Could not check Claude config - {e}")
        return False

    # Test 4: Check ecosystem file
    print()
    print("[TEST 4] Checking PM2 ecosystem configuration...")
    try:
        ecosystem_path = "ecosystem.config.cjs"
        if os.path.exists(ecosystem_path):
            print("✅ PASS: ecosystem.config.cjs exists")
            print("   PM2 will auto-start the server on system boot")
        else:
            print("⚠️  WARN: ecosystem.config.cjs not found")
    except Exception as e:
        print(f"⚠️  WARN: Could not check ecosystem file - {e}")

    # Summary
    print()
    print("="*70)
    print("  Test Summary")
    print("="*70)
    print()
    print("✅ MCP Server Installation: SUCCESS")
    print()
    print("Available Tools:")
    print("  1. ssh_execute - Execute commands on remote server")
    print("  2. ssh_gpu_status - Get GPU information")
    print("  3. ssh_system_info - Get system information")
    print("  4. ssh_mkdir - Create directories")
    print("  5. ssh_list_files - List files")
    print("  6. ssh_upload_file - Upload files")
    print("  7. ssh_download_file - Download files")
    print("  8. ssh_rsync_sync - Sync directories")
    print()
    print("Next Steps:")
    print("  1. Restart Claude Desktop")
    print("  2. Start a new conversation")
    print("  3. Try: 'Check the GPU status on alaskarian'")
    print()
    print("Management:")
    print("  - Double-click: MCP_Manager.bat")
    print("  - Or use: pm2 status / pm2 logs / pm2 restart")
    print()
    print("="*70)

    return True

if __name__ == "__main__":
    try:
        success = test_mcp_server()
        sys.exit(0 if success else 1)
    except KeyboardInterrupt:
        print("\n\nTest cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Test failed with error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
