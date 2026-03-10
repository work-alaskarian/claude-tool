"""
Automatic Claude Desktop Configuration Setup
This script will configure Claude Desktop to use your SSH MCP Server
"""

import json
import os
import shutil
from pathlib import Path


def setup_claude_desktop():
    """Configure Claude Desktop to use SSH MCP Server"""

    print("="*60)
    print("SSH MCP Server - Claude Desktop Setup")
    print("="*60)

    # Get the current directory
    current_dir = Path(__file__).parent.absolute()
    server_path = current_dir / "ssh_mcp_server.py"

    print(f"\n[OK] Server path: {server_path}")

    # Get Claude Desktop config path
    appdata = os.path.expandvars("%APPDATA%")
    claude_dir = Path(appdata) / "Claude"
    config_file = claude_dir / "claude_desktop_config.json"

    print(f"[OK] Claude config path: {config_file}")

    # Create Claude directory if it doesn't exist
    claude_dir.mkdir(parents=True, exist_ok=True)
    print(f"[OK] Claude directory exists/created")

    # Load existing config or create new one
    existing_config = {}
    if config_file.exists():
        with open(config_file, 'r') as f:
            existing_config = json.load(f)
        print(f"[OK] Loaded existing config")

    # Add SSH MCP server configuration
    if "mcpServers" not in existing_config:
        existing_config["mcpServers"] = {}

    existing_config["mcpServers"]["ssh-remote"] = {
        "command": "python",
        "args": [str(server_path)]
    }

    # Backup existing config
    if config_file.exists():
        backup_path = config_file.with_suffix('.json.backup')
        shutil.copy(config_file, backup_path)
        print(f"[OK] Backup created: {backup_path}")

    # Write new config
    with open(config_file, 'w') as f:
        json.dump(existing_config, f, indent=2)

    print(f"[OK] Configuration written to: {config_file}")

    print("\n" + "="*60)
    print("Setup Complete!")
    print("="*60)
    print("\nConfiguration added:")
    print(json.dumps(existing_config["mcpServers"]["ssh-remote"], indent=2))

    print("\nNext steps:")
    print("1. Restart Claude Desktop")
    print("2. Start a new conversation")
    print("3. Try asking Claude:")
    print("   - 'Check the GPU on alaskarian's server'")
    print("   - 'Get system info for alaskarian'")
    print("   - 'List files in alaskarian home directory'")

    print("\nAvailable tools:")
    print("  - ssh_execute: Run any command")
    print("  - ssh_gpu_status: Check GPU")
    print("  - ssh_system_info: Get system info")
    print("  - ssh_mkdir: Create directories")
    print("  - ssh_list_files: List files")

    print("\n" + "="*60)


if __name__ == "__main__":
    try:
        setup_claude_desktop()
    except Exception as e:
        print(f"\n[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        print("\nPlease manually configure Claude Desktop:")
        print("1. Open: %APPDATA%\\Claude\\claude_desktop_config.json")
        print("2. Add the mcpServers configuration")
        print("3. Restart Claude Desktop")
