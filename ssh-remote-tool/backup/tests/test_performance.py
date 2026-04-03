"""
Performance Tests for SSH MCP Server

These tests verify:
- Connection pooling performance
- Memory leak detection
- Concurrent request handling
- Resource cleanup

Run with: pytest tests/test_performance.py -v -m slow
"""

import pytest
import time
import psutil
import os
from unittest.mock import Mock, MagicMock, patch
from threading import Thread
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import sys
import gc

sys.path.insert(0, str(Path(__file__).parent.parent))

from session_manager import SessionManager, SessionState
from config import ConfigManager
from policy_layer import SecurityPolicyManager


# ============================================================================
# Helper Functions
# ============================================================================

def get_memory_usage():
    """Get current process memory usage in MB"""
    process = psutil.Process(os.getpid())
    return process.memory_info().rss / 1024 / 1024


# ============================================================================
# Session Manager Performance Tests
# ============================================================================

class TestSessionManagerPerformance:
    """Test session manager performance characteristics"""

    @pytest.mark.slow
    def test_session_creation_performance(self):
        """Test session creation speed"""
        manager = SessionManager(max_sessions=1000)
        start_time = time.time()

        for i in range(100):
            session = manager.create_session(
                host=f"host{i}.com",
                username=f"user{i}",
                port=22
            )

        elapsed = time.time() - start_time
        assert elapsed < 1.0, f"Session creation too slow: {elapsed}s for 100 sessions"

    @pytest.mark.slow
    def test_session_lookup_performance(self):
        """Test session lookup speed"""
        manager = SessionManager(max_sessions=1000)
        sessions = {}

        # Create sessions
        for i in range(100):
            session = manager.create_session(f"host{i}.com", f"user{i}")
            sessions[session.session_id] = session

        # Measure lookup time
        start_time = time.time()
        for session_id in sessions.keys():
            manager.get_session(session_id)

        elapsed = time.time() - start_time
        assert elapsed < 0.1, f"Session lookup too slow: {elapsed}s for 100 lookups"

    @pytest.mark.slow
    def test_session_cleanup_performance(self):
        """Test cleanup performance with many expired sessions"""
        manager = SessionManager(timeout_seconds=1, max_sessions=1000)

        # Create many sessions
        for i in range(100):
            session = manager.create_session(f"host{i}.com", f"user{i}")
            # Make them expired
            session.last_activity = session.last_activity.replace(
                year=2020, month=1, day=1
            )

        start_time = time.time()
        cleaned = manager.cleanup_expired_sessions()
        elapsed = time.time() - start_time

        assert cleaned == 100
        assert elapsed < 1.0, f"Cleanup too slow: {elapsed}s for 100 sessions"

    @pytest.mark.slow
    def test_concurrent_session_access(self):
        """Test thread-safe concurrent session access"""
        manager = SessionManager(max_sessions=1000)
        errors = []

        def create_sessions(count):
            try:
                for i in range(count):
                    session = manager.create_session(
                        f"host{i}.com",
                        f"user{i}"
                    )
                    time.sleep(0.001)  # Small delay
            except Exception as e:
                errors.append(e)

        def update_sessions(session_ids):
            try:
                for sid in session_ids:
                    manager.update_activity(sid)
                    time.sleep(0.001)
            except Exception as e:
                errors.append(e)

        # Create sessions
        threads = []
        for i in range(5):
            t = Thread(target=create_sessions, args=(20,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        # Check for errors
        assert len(errors) == 0, f"Concurrent access errors: {errors}"
        assert manager.session_count == 100


# ============================================================================
# Memory Leak Detection Tests
# ============================================================================

class TestMemoryLeaks:
    """Test for memory leaks in various operations"""

    @pytest.fixture(autouse=True)
    def setup(self):
        """Force garbage collection before each test"""
        gc.collect()

    @pytest.mark.slow
    def test_session_manager_memory_leak(self):
        """Test for memory leaks in session manager"""
        initial_memory = get_memory_usage()
        manager = SessionManager(max_sessions=1000)

        # Create and destroy many sessions
        for _ in range(10):
            sessions = []
            for i in range(100):
                session = manager.create_session(f"host{i}.com", f"user{i}")
                sessions.append(session)

            # Close all sessions
            for session in sessions:
                manager.close_session(session.session_id)

        gc.collect()
        final_memory = get_memory_usage()
        memory_growth = final_memory - initial_memory

        # Memory growth should be reasonable (< 50 MB for this test)
        assert memory_growth < 50, f"Potential memory leak: {memory_growth:.2f} MB growth"

    @pytest.mark.slow
    def test_policy_manager_memory_leak(self):
        """Test for memory leaks in policy manager"""
        initial_memory = get_memory_usage()
        manager = SecurityPolicyManager()

        # Perform many policy checks
        for i in range(1000):
            manager.check_command_allowed("user", "host", f"command_{i}")
            manager.assess_risk(f"test command {i}")

        gc.collect()
        final_memory = get_memory_usage()
        memory_growth = final_memory - initial_memory

        # Memory growth should be minimal
        assert memory_growth < 20, f"Potential memory leak: {memory_growth:.2f} MB growth"

    @pytest.mark.slow
    def test_config_manager_memory_leak(self, tmp_path):
        """Test for memory leaks in config manager"""
        initial_memory = get_memory_usage()
        config_path = tmp_path / "test_config.yaml"

        # Create and destroy config manager many times
        for i in range(100):
            manager = ConfigManager(str(config_path))
            manager.add_host(f"host{i}", "192.168.1.1", "user", "pass", 22)
            manager.get_host(f"host{i}")
            del manager

        gc.collect()
        final_memory = get_memory_usage()
        memory_growth = final_memory - initial_memory

        assert memory_growth < 20, f"Potential memory leak: {memory_growth:.2f} MB growth"

    @pytest.mark.slow
    def test_audit_log_memory_leak(self, tmp_path):
        """Test for memory leaks in audit logging"""
        log_path = tmp_path / "audit.log"
        manager = SecurityPolicyManager(audit_log_path=str(log_path))

        initial_memory = get_memory_usage()

        # Generate many audit entries
        for i in range(1000):
            manager.check_command_allowed("user", "host", f"cmd_{i}")
            manager.assess_risk(f"command {i}")

        gc.collect()
        final_memory = get_memory_usage()
        memory_growth = final_memory - initial_memory

        assert memory_growth < 30, f"Potential memory leak: {memory_growth:.2f} MB growth"


# ============================================================================
# Concurrent Request Handling Tests
# ============================================================================

class TestConcurrentRequests:
    """Test handling of concurrent requests"""

    @pytest.mark.slow
    def test_concurrent_policy_checks(self):
        """Test concurrent policy checking"""
        manager = SecurityPolicyManager()
        errors = []
        results = []

        def check_commands(count, start_idx):
            try:
                for i in range(start_idx, start_idx + count):
                    result = manager.check_command_allowed(
                        f"user{i}",
                        f"host{i}",
                        f"command_{i}"
                    )
                    results.append(result)
            except Exception as e:
                errors.append(e)

        # Run concurrent checks
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = []
            for i in range(10):
                future = executor.submit(check_commands, 100, i * 100)
                futures.append(future)

            for future in as_completed(futures):
                future.result()

        assert len(errors) == 0, f"Concurrent check errors: {errors}"
        assert len(results) == 1000

    @pytest.mark.slow
    def test_concurrent_session_lifecycle(self):
        """Test concurrent session creation, update, and cleanup"""
        manager = SessionManager(max_sessions=500)
        errors = []
        session_ids = []

        def lifecycle_operations(worker_id):
            try:
                for i in range(20):
                    # Create
                    session = manager.create_session(
                        f"host{worker_id}_{i}.com",
                        f"user{worker_id}",
                        metadata={"worker": worker_id}
                    )
                    session_ids.append(session.session_id)

                    # Update
                    manager.update_activity(session.session_id)

                    # Small delay
                    time.sleep(0.001)

                    # Sometimes close
                    if i % 3 == 0:
                        manager.close_session(session.session_id)

            except Exception as e:
                errors.append(e)

        # Run concurrent operations
        threads = []
        for i in range(10):
            t = Thread(target=lifecycle_operations, args=(i,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        assert len(errors) == 0, f"Concurrent lifecycle errors: {errors}"

    @pytest.mark.slow
    def test_concurrent_config_operations(self, tmp_path):
        """Test concurrent config read/write operations"""
        config_path = tmp_path / "concurrent_test.yaml"
        errors = []

        def read_operations(count):
            try:
                manager = ConfigManager(str(config_path))
                for i in range(count):
                    manager.list_hosts()
                    manager.get_host("test1")
            except Exception as e:
                errors.append(e)

        def write_operations(count):
            try:
                manager = ConfigManager(str(config_path))
                for i in range(count):
                    manager.add_host(f"host{i}", "192.168.1.1", "user")
            except Exception as e:
                errors.append(e)

        # Run concurrent operations
        threads = []
        for i in range(5):
            t1 = Thread(target=read_operations, args=(50,))
            t2 = Thread(target=write_operations, args=(10,))
            threads.extend([t1, t2])
            t1.start()
            t2.start()

        for t in threads:
            t.join()

        # Some errors might occur due to file locking, but should be minimal
        assert len(errors) < 5, f"Too many concurrent config errors: {errors}"


# ============================================================================
# Buffer Performance Tests
# ============================================================================

class TestBufferPerformance:
    """Test buffer performance and limits"""

    from session_manager import SessionBuffer

    @pytest.mark.slow
    def test_buffer_write_performance(self):
        """Test buffer write speed"""
        from session_manager import SessionBuffer
        buffer = SessionBuffer(max_size=10 * 1024 * 1024)  # 10MB

        start_time = time.time()
        for i in range(1000):
            data = b"x" * 1024  # 1KB chunks
            buffer.write_stdout(data)

        elapsed = time.time() - start_time
        assert elapsed < 0.5, f"Buffer write too slow: {elapsed}s"

    @pytest.mark.slow
    def test_buffer_size_enforcement(self):
        """Test that buffer size limit is enforced"""
        from session_manager import SessionBuffer
        buffer = SessionBuffer(max_size=100)

        # Write within limit
        assert buffer.write_stdout(b"x" * 50) is True

        # Write that would exceed limit
        assert buffer.write_stdout(b"x" * 100) is False

        # Buffer should still contain first write
        assert buffer._stdout_size == 50

    @pytest.mark.slow
    def test_buffer_clear_performance(self):
        """Test buffer clear/retrieval performance"""
        from session_manager import SessionBuffer
        buffer = SessionBuffer(max_size=10 * 1024 * 1024)

        # Fill buffer
        for i in range(1000):
            buffer.write_stdout(f"Line {i}\n".encode())

        # Measure clear time
        start_time = time.time()
        content = buffer.get_stdout()
        elapsed = time.time() - start_time

        assert elapsed < 0.1, f"Buffer clear too slow: {elapsed}s"
        assert len(content) > 0
        assert buffer._stdout_size == 0


# ============================================================================
# Cleanup Performance Tests
# ============================================================================

class TestCleanupPerformance:
    """Test cleanup and resource management"""

    @pytest.mark.slow
    def test_session_manager_start_stop_performance(self):
        """Test session manager startup and shutdown"""
        manager = SessionManager(max_sessions=1000)

        # Test startup
        start_time = time.time()
        manager.start()
        startup_time = time.time() - start_time
        assert startup_time < 0.1, f"Startup too slow: {startup_time}s"

        # Create some sessions
        for i in range(100):
            manager.create_session(f"host{i}.com", f"user{i}")

        # Test shutdown
        start_time = time.time()
        manager.stop()
        shutdown_time = time.time() - start_time
        assert shutdown_time < 1.0, f"Shutdown too slow: {shutdown_time}s"

    @pytest.mark.slow
    def test_bulk_cleanup_performance(self):
        """Test bulk cleanup of many sessions"""
        manager = SessionManager(timeout_seconds=1, max_sessions=10000)

        # Create many sessions
        for i in range(1000):
            session = manager.create_session(f"host{i}.com", f"user{i}")
            # Make half of them expired
            if i % 2 == 0:
                session.last_activity = session.last_activity.replace(
                    year=2020, month=1, day=1
                )

        # Measure cleanup time
        start_time = time.time()
        cleaned = manager.cleanup_expired_sessions()
        elapsed = time.time() - start_time

        assert cleaned == 500  # Half should be expired
        assert elapsed < 1.0, f"Bulk cleanup too slow: {elapsed}s for 1000 sessions"

    @pytest.mark.slow
    def test_callback_performance(self):
        """Test callback performance doesn't degrade"""
        manager = SessionManager(max_sessions=1000)

        callback_counts = {"create": 0, "close": 0, "timeout": 0}

        def on_create(session):
            callback_counts["create"] += 1

        def on_close(session):
            callback_counts["close"] += 1

        manager.set_callbacks(on_create=on_create, on_close=on_close)

        # Create and close many sessions
        for i in range(100):
            session = manager.create_session(f"host{i}.com", f"user{i}")
            if i % 2 == 0:
                manager.close_session(session.session_id)

        assert callback_counts["create"] == 100
        assert callback_counts["close"] == 50


# ============================================================================
# Stress Tests
# ============================================================================

class TestStress:
    """Stress tests for system limits"""

    @pytest.mark.slow
    def test_rapid_session_creation_destruction(self):
        """Test rapid create/destroy cycles"""
        manager = SessionManager(max_sessions=1000)
        errors = []

        def rapid_cycle(worker_id):
            try:
                for i in range(100):
                    session = manager.create_session(
                        f"host{worker_id}_{i}.com",
                        f"user{worker_id}"
                    )
                    manager.update_activity(session.session_id)
                    manager.close_session(session.session_id)
            except Exception as e:
                errors.append(e)

        threads = []
        for i in range(5):
            t = Thread(target=rapid_cycle, args=(i,))
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        assert len(errors) == 0
        assert manager.session_count == 0  # All should be closed

    @pytest.mark.slow
    def test_policy_cache_performance(self):
        """Test that policy checking doesn't slow down over time"""
        manager = SecurityPolicyManager()

        # Warm up
        for i in range(100):
            manager.check_command_allowed("user", "host", "ls")

        # Measure time for first batch
        start_time = time.time()
        for i in range(1000):
            manager.check_command_allowed("user", "host", "ls")
        first_batch = time.time() - start_time

        # Measure time for second batch (should be similar)
        start_time = time.time()
        for i in range(1000):
            manager.check_command_allowed("user", "host", "ls")
        second_batch = time.time() - start_time

        # Second batch should not be significantly slower
        ratio = second_batch / first_batch if first_batch > 0 else 1
        assert ratio < 2.0, f"Policy checking degrading: {ratio:.2f}x slower"


if __name__ == "__main__":
    pytest.main([__file__, "-v", "-m", "slow"])
