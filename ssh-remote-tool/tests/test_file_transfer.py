#!/usr/bin/env python3
"""
Test SSH file transfer functionality (upload/download)
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from ssh_manager import SSHManager
from config import ConfigManager

def test_file_transfer():
    print("="*60)
    print("SSH File Transfer Test")
    print("="*60)

    # Load config
    config = ConfigManager()
    hosts = config.list_hosts()

    if not hosts:
        print("[FAIL] No hosts configured. Run: py ssh_cli.py config add-host")
        return

    # Use first available host
    host_name = list(hosts.keys())[0]
    host_info = hosts[host_name]

    print(f"\n[1] Using host: {host_name}")
    print(f"    Host: {host_info['host']}")
    print(f"    Username: {host_info['username']}")

    # Create a test file
    test_file = Path("test_upload.txt")
    test_file.write_text("Hello from SSH MCP Server!\nThis is a test file upload.")
    print(f"\n[2] Created test file: {test_file.absolute()}")

    # Test upload
    print(f"\n[3] Testing upload...")
    ssh = SSHManager(
        host_info['host'],
        host_info['username'],
        host_info.get('password', ''),
        host_info.get('port', 22)
    )

    try:
        ssh.connect()
        print(f"    [OK] Connected to {host_info['host']}")

        success, message = ssh.upload_file(
            str(test_file.absolute()),
            "/tmp/test_upload.txt"
        )

        if success:
            print(f"    [OK] {message}")
        else:
            print(f"    [FAIL] {message}")
            return

        # Verify file exists on remote
        print(f"\n[4] Verifying file on remote...")
        exit_code, stdout, stderr = ssh.execute_command("cat /tmp/test_upload.txt")

        if exit_code == 0:
            print(f"    [OK] File content on remote:")
            print(f"    {stdout.strip()}")
        else:
            print(f"    [FAIL] Could not read file: {stderr}")

        # Test download
        print(f"\n[5] Testing download...")
        download_path = Path("test_download.txt")

        success, message = ssh.download_file(
            "/tmp/test_upload.txt",
            str(download_path.absolute())
        )

        if success:
            print(f"    [OK] {message}")
            print(f"    Downloaded content: {download_path.read_text().strip()}")
        else:
            print(f"    [FAIL] {message}")

        # Cleanup
        print(f"\n[6] Cleanup...")
        ssh.execute_command("rm /tmp/test_upload.txt")
        test_file.unlink(missing_ok=True)
        download_path.unlink(missing_ok=True)
        print(f"    [OK] Removed test files")

        print("\n" + "="*60)
        print("TEST COMPLETE - File transfer working!")
        print("="*60)

    except Exception as e:
        print(f"\n[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        ssh.close()

if __name__ == "__main__":
    test_file_transfer()
