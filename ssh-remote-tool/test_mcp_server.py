"""
Test script for SSH MCP Server
Tests all tools without requiring Claude Desktop
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import the tool functions directly
from ssh_mcp_server import (
    ssh_execute,
    ssh_gpu_status,
    ssh_system_info,
    ssh_mkdir,
    ssh_list_files,
    get_ssh_connection
)


def test_ssh_execute():
    """Test basic command execution"""
    print("\n" + "="*60)
    print("TEST 1: ssh_execute - Running basic commands")
    print("="*60)

    result = ssh_execute(
        username="alaskarian",
        command="whoami"
    )

    print(f"[OK] Success: {result.success}")
    print(f"[OK] Exit Code: {result.exit_code}")
    print(f"[OK] Output: {result.stdout.strip()}")
    print(f"[OK] User: {result.stdout.strip()}")

    return result.success


def test_ssh_execute_complex():
    """Test complex command execution"""
    print("\n" + "="*60)
    print("TEST 2: ssh_execute - Running complex command")
    print("="*60)

    result = ssh_execute(
        username="alaskarian",
        command="pwd && ls -la | head -5"
    )

    print(f"[OK] Success: {result.success}")
    print(f"[OK] Output preview:")
    print(result.stdout[:500])

    return result.success


def test_ssh_gpu_status():
    """Test GPU status retrieval"""
    print("\n" + "="*60)
    print("TEST 3: ssh_gpu_status - Getting GPU information")
    print("="*60)

    gpu_info = ssh_gpu_status(username="alaskarian")

    print(f"[OK] GPU Name: {gpu_info.name}")
    print(f"[OK] Total Memory: {gpu_info.memory_total_mb} MB ({gpu_info.memory_total_mb/1024:.1f} GB)")
    print(f"[OK] Used Memory: {gpu_info.memory_used_mb} MB")
    print(f"[OK] Free Memory: {gpu_info.memory_free_mb} MB")
    print(f"[OK] Utilization: {gpu_info.utilization_percent}%")
    print(f"[OK] Temperature: {gpu_info.temperature_c}°C")

    return gpu_info.memory_total_mb > 0


def test_ssh_system_info():
    """Test system info retrieval"""
    print("\n" + "="*60)
    print("TEST 4: ssh_system_info - Getting system information")
    print("="*60)

    sys_info = ssh_system_info(username="alaskarian")

    print(f"[OK] Hostname: {sys_info.hostname}")
    print(f"[OK] OS: {sys_info.os}")
    print(f"[OK] CPU Cores: {sys_info.cpu_cores}")
    print(f"[OK] Memory: {sys_info.memory_total_gb} GB")
    print(f"[OK] Disk: {sys_info.disk_used_gb} GB used / {sys_info.disk_total_gb} GB total")
    print(f"[OK] GPU Present: {sys_info.gpu_present}")

    return sys_info.hostname != ""


def test_ssh_mkdir():
    """Test directory creation"""
    print("\n" + "="*60)
    print("TEST 5: ssh_mkdir - Creating test directory")
    print("="*60)

    result = ssh_mkdir(
        username="alaskarian",
        path="/home/alaskarian/test_mcp_dir",
        parents=True
    )

    print(f"[OK] Success: {result.success}")
    print(f"[OK] Exit Code: {result.exit_code}")

    if result.success:
        print("[OK] Directory created successfully!")
    else:
        print(f"[FAIL] Error: {result.stderr}")

    return result.success


def test_ssh_list_files():
    """Test file listing"""
    print("\n" + "="*60)
    print("TEST 6: ssh_list_files - Listing home directory")
    print("="*60)

    files = ssh_list_files(username="alaskarian", path="~")

    print(f"[OK] Found {len(files)} items")
    print(f"[OK] First 10 items:")
    for i, file in enumerate(files[:10]):
        print(f"  {i+1}. {file}")

    return len(files) > 0


def test_connection_reuse():
    """Test connection from saved config"""
    print("\n" + "="*60)
    print("TEST 7: Connection from saved config")
    print("="*60)

    try:
        ssh = get_ssh_connection(username="alaskarian")
        print(f"[OK] Successfully created SSH connection from config")
        ssh.close()
        return True
    except Exception as e:
        print(f"[FAIL] Failed: {e}")
        return False


def run_all_tests():
    """Run all tests"""
    print("\n" + "="*60)
    print("SSH MCP SERVER - TEST SUITE")
    print("="*60)
    print("\nTesting SSH MCP Server without Claude Desktop...")
    print("Server: 192.168.0.199")
    print("User: alaskarian")
    print("="*60)

    results = {}

    try:
        # Run tests
        results["ssh_execute"] = test_ssh_execute()
        results["ssh_execute_complex"] = test_ssh_execute_complex()
        results["ssh_gpu_status"] = test_ssh_gpu_status()
        results["ssh_system_info"] = test_ssh_system_info()
        results["ssh_mkdir"] = test_ssh_mkdir()
        results["ssh_list_files"] = test_ssh_list_files()
        results["connection_reuse"] = test_connection_reuse()

    except Exception as e:
        print(f"\n[FAIL] Test failed with error: {e}")
        import traceback
        traceback.print_exc()

    # Summary
    print("\n" + "="*60)
    print("TEST SUMMARY")
    print("="*60)

    passed = sum(1 for v in results.values() if v)
    total = len(results)

    for test_name, result in results.items():
        status = "[OK]" if result else "[FAIL]"
        print(f"{status} {test_name}")

    print(f"\n[OK] Passed: {passed}/{total}")
    print(f"[FAIL] Failed: {total - passed}/{total}")

    if passed == total:
        print("\nSUCCESS! All tests passed! MCP Server is working!")
    else:
        print(f"\nWARNING  Some tests failed. Check the output above.")

    print("\n" + "="*60)
    print("NEXT STEPS")
    print("="*60)
    print(f"""
Your SSH MCP Server is ready!

Current configuration:
- Server: {results.get('ssh_system_info') and 'Connected'}
- User: alaskarian
- Host: 192.168.0.199

To use with Claude Desktop:
1. Open Claude Desktop config:
   Press Win+R, type: %APPDATA%\\Claude
   Open: claude_desktop_config.json

2. Add this configuration:
{{
  "mcpServers": {{
    "ssh-remote": {{
      "command": "python",
      "args": [
        "{Path(__file__).parent}\\ssh_mcp_server.py"
      ]
    }}
  }}
}}

3. Restart Claude Desktop

4. Try asking Claude:
   "Check the GPU on alaskarian's server"
   "Get system info for alaskarian"
   "Create a test directory on alaskarian's server"

    """)


if __name__ == "__main__":
    run_all_tests()
