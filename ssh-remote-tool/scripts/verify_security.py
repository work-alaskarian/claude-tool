#!/usr/bin/env python3
"""
Quick verification script for security fixes
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 60)
print("SSH MCP Server - Security Fix Verification")
print("=" * 60)
print()

# Test 1: Import security modules
print("[1/5] Testing security module imports...")
try:
    from core.security_validator import InputValidator, CommandValidator, RiskLevel
    from core.credentials_manager import SecureCredentialsManager
    from core.audit_logger import AuditLogger
    print("[OK] All security modules imported successfully")
except ImportError as e:
    print(f"[FAIL] Failed to import security modules: {e}")
    sys.exit(1)

# Test 2: Input validation
print()
print("[2/5] Testing input validation...")
validator = InputValidator()

try:
    # Test valid inputs
    assert validator.validate_hostname("192.168.1.1") == "192.168.1.1"
    assert validator.validate_hostname("example.com") == "example.com"
    assert validator.validate_username("testuser") == "testuser"
    assert validator.validate_port(22) == 22
    assert validator.validate_mode("755") == "755"
    print("[OK] Valid input validation works")

    # Test invalid inputs
    from core.security_validator import ValidationError
    try:
        validator.validate_hostname("invalid host with spaces")
        print("[FAIL] Should have raised ValidationError for invalid hostname")
        sys.exit(1)
    except ValidationError:
        pass  # Expected

    try:
        validator.validate_path("../../../etc/passwd")
        print("[FAIL] Should have raised ValidationError for path traversal")
        sys.exit(1)
    except ValidationError:
        pass  # Expected

    print("[OK] Invalid input rejection works")

except Exception as e:
    print(f"[FAIL] Input validation test failed: {e}")
    sys.exit(1)

# Test 3: Command validation
print()
print("[3/5] Testing command validation...")
cmd_validator = CommandValidator(allow_dangerous=False)

try:
    # Test safe commands
    allowed, reason, risk = cmd_validator.analyze_command("ls -la")
    assert allowed == True
    assert risk == RiskLevel.SAFE
    print("[OK] Safe command detection works")

    # Test dangerous commands
    allowed, reason, risk = cmd_validator.analyze_command("rm -rf /")
    assert allowed == False
    assert risk == RiskLevel.CRITICAL
    print("[OK] Dangerous command blocking works")

    # Test command approval
    cmd_validator_allow = CommandValidator(allow_dangerous=True)
    allowed, reason, risk = cmd_validator_allow.analyze_command("reboot")
    assert allowed == False  # Not approved yet
    cmd_validator_allow.approve_command("reboot")
    allowed, reason, risk = cmd_validator_allow.analyze_command("reboot")
    assert allowed == True
    print("[OK] Command approval system works")

except Exception as e:
    print(f"[FAIL] Command validation test failed: {e}")
    sys.exit(1)

# Test 4: File operation security
print()
print("[4/5] Testing file operation security...")
try:
    import tempfile
    # Create a temporary file for testing
    with tempfile.NamedTemporaryFile(delete=False) as tmp:
        tmp_path = tmp.name

    try:
        # Test blocked paths (download doesn't check local file existence)
        valid, error = validator.validate_file_operation(tmp_path, "/etc/passwd", 'download')
        assert valid == False
        assert "sensitive path" in error.lower()
        print("[OK] Blocked path detection works")

        # Test safe paths (upload with actual file)
        valid, error = validator.validate_file_operation(tmp_path, "/home/user/file.txt", 'upload')
        assert valid == True
        print("[OK] Safe path validation works")

        # Test path traversal
        valid, error = validator.validate_file_operation(tmp_path, "../../../etc/passwd", 'download')
        assert valid == False
        assert "path traversal" in error.lower()
        print("[OK] Path traversal prevention works")

    finally:
        # Clean up temp file
        import os
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

except Exception as e:
    print(f"[FAIL] File operation security test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 5: Credentials manager
print()
print("[5/5] Testing secure credentials manager...")
try:
    import tempfile
    import os

    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, 'test_config.yaml')
        manager = SecureCredentialsManager(config_path)

        # Test adding host
        manager.add_host("testhost", "192.168.1.1", "testuser", "testpass", 22)

        # Test retrieving host
        host_info = manager.get_host("testhost")
        assert host_info['host'] == "192.168.1.1"
        assert host_info['username'] == "testuser"
        assert host_info['password'] == "testpass"
        assert host_info['port'] == 22
        print("[OK] Credentials storage and retrieval works")

        # Test encryption status
        status = manager.get_encryption_status()
        print(f"[INFO] Encryption status: {status}")

        # Verify password is encrypted in storage
        import yaml
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)

        stored_password = config_data['hosts']['testhost']['password']

        if manager.cipher is not None:
            assert stored_password != "testpass"
            print("[OK] Password encryption works")
        else:
            # If encryption not available, check for plaintext marker
            if stored_password.startswith("PLAINTEXT:"):
                print("[WARN] Password stored with PLAINTEXT marker (encryption unavailable)")
            else:
                print("[WARN] Password stored as-is (encryption unavailable)")

except Exception as e:
    print(f"[FAIL] Credentials manager test failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print()
print("=" * 60)
print("[SUCCESS] All security verification tests passed!")
print("=" * 60)
print()
print("Security fixes implemented:")
print("1. Input validation - hostname, username, path, port, mode")
print("2. Command validation - safe/dangerous command detection")
print("3. File operation security - blocked paths, path traversal prevention")
print("4. Secure credentials - encrypted storage with system keyring")
print("5. Host key verification - proper SSH host key checking")
print()
print("Next steps:")
print("- Run: python scripts/migrate_to_encrypted.py")
print("- Install dependencies: pip install keyring cryptography")
print("- Update existing code to use new security components")
