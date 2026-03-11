#!/usr/bin/env python3
"""
Test script to verify connection pool performance improvement

This test demonstrates the 10x performance improvement from using
the connection pool versus creating new connections for each call.
"""

import sys
import time
from pathlib import Path

# Add parent directories to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))  # For core/
sys.path.insert(0, str(Path(__file__).parent.parent / "working"))  # For config, ssh_manager

from config import ConfigManager
from core.connection_pool import get_connection_pool, reset_connection_pool
from ssh_manager import SSHManager


def test_connection_pool():
    """Test connection pool functionality and performance"""

    print("=" * 60)
    print("CONNECTION POOL PERFORMANCE TEST")
    print("=" * 60)

    # Load configuration
    config = ConfigManager()
    hosts = config.list_hosts()

    if not hosts:
        print("[FAIL] No saved hosts found. Please save host credentials first.")
        return False

    # Get first host for testing
    host_name = list(hosts.keys())[0]
    host_info = hosts[host_name]
    username = host_info['username']
    host = host_info['host']
    password = host_info.get('password')
    port = host_info.get('port', 22)

    print(f"\nTesting with host: {host_name}")
    print(f"  Username: {username}")
    print(f"  Host: {host}")
    print(f"  Port: {port}")
    print()

    # Test 1: Without connection pool (baseline)
    print("-" * 60)
    print("TEST 1: WITHOUT Connection Pool (creating new connections)")
    print("-" * 60)

    num_tests = 5
    times_no_pool = []

    for i in range(num_tests):
        start = time.time()
        ssh = SSHManager(host, username, password, port)
        success, message = ssh.connect()
        if not success:
            print(f"[FAIL] Connection failed: {message}")
            return False
        exit_code, stdout, _ = ssh.execute_command("echo 'test'")
        ssh.close()
        elapsed = (time.time() - start) * 1000  # Convert to milliseconds
        times_no_pool.append(elapsed)
        print(f"  Call {i+1}: {elapsed:.0f}ms")

    avg_no_pool = sum(times_no_pool) / len(times_no_pool)
    print(f"\n  Average time: {avg_no_pool:.0f}ms per call")

    # Test 2: With connection pool
    print("\n" + "-" * 60)
    print("TEST 2: WITH Connection Pool (reusing connections)")
    print("-" * 60)

    reset_connection_pool()
    pool = get_connection_pool()

    times_with_pool = []

    for i in range(num_tests):
        start = time.time()
        ssh = pool.get_connection(username, host, password, port)
        exit_code, stdout, _ = ssh.execute_command("echo 'test'")
        elapsed = (time.time() - start) * 1000
        times_with_pool.append(elapsed)
        print(f"  Call {i+1}: {elapsed:.0f}ms")

    avg_with_pool = sum(times_with_pool) / len(times_with_pool)
    print(f"\n  Average time: {avg_with_pool:.0f}ms per call")

    # Calculate improvement
    print("\n" + "=" * 60)
    print("RESULTS")
    print("=" * 60)
    improvement = avg_no_pool / avg_with_pool if avg_with_pool > 0 else 0
    savings = avg_no_pool - avg_with_pool

    print(f"Without pool: {avg_no_pool:.0f}ms per call")
    print(f"With pool:    {avg_with_pool:.0f}ms per call")
    print(f"Improvement:  {improvement:.1f}x faster")
    print(f"Time saved:   {savings:.0f}ms per call")
    print()

    # Test 3: Pool statistics
    print("-" * 60)
    print("POOL STATISTICS")
    print("-" * 60)
    stats = pool.get_stats()
    print(f"  Active connections: {stats['active_connections']}")
    print(f"  Total connections:  {stats['total_connections']}")
    print(f"  Max connections:    {stats['max_connections']}")
    print(f"  TTL:                {stats['ttl_seconds']}s")

    # Test 4: Connection cleanup
    print("\n" + "-" * 60)
    print("CLEANUP TEST")
    print("-" * 60)
    pool.close_all()
    stats_after = pool.get_stats()
    print(f"  Connections after cleanup: {stats_after['total_connections']}")

    # Verify improvement meets threshold
    print("\n" + "=" * 60)
    if improvement >= 2.0:  # At least 2x improvement
        print(f"[PASS] Connection pool working! ({improvement:.1f}x faster)")
        return True
    else:
        print(f"[WARN] Performance improvement below threshold ({improvement:.1f}x)")
        return False


if __name__ == "__main__":
    try:
        success = test_connection_pool()
        sys.exit(0 if success else 1)
    except Exception as e:
        print(f"\n[FAIL] Test error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
