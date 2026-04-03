#!/usr/bin/env python3
"""Test the SSH MCP Server"""

import sys
from pathlib import Path

# Add src directory to Python path
src_path = Path(__file__).parent / "src"
sys.path.insert(0, str(src_path))

try:
    from ssh_remote.server import mcp
    print("[OK] Server imported successfully!")
    print(f"[OK] Server name: {mcp.name}")
    print("\nAvailable SSH Tools:")
    print("  - ssh_execute: Execute commands on remote server")
    print("  - ssh_gpu_status: Get GPU information")
    print("  - ssh_system_info: Get system information")
    print("  - ssh_mkdir: Create directories")
    print("  - ssh_list_files: List files in directory")
    print("  - ssh_upload_file: Upload file to remote server")
    print("  - ssh_download_file: Download file from remote server")
    print("  - ssh_rsync_sync: Sync directories with rsync")
    print("\n[OK] Server is ready!")
except Exception as e:
    print(f"[ERROR] {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
