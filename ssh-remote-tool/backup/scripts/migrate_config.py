#!/usr/bin/env python3
"""
Migrate SSH Remote Tool configuration from v1 to v2 format

This script converts the old ~/.ssh-remote/config.yaml format
to the new modular hosts.yaml and policy.yaml format.
"""

import sys
from pathlib import Path
import yaml
import shutil
from datetime import datetime


def load_old_config(config_path):
    """Load the old configuration format."""
    if not config_path.exists():
        print(f"[FAIL] Old config not found: {config_path}")
        return None

    with open(config_path) as f:
        return yaml.safe_load(f)


def convert_to_new_format(old_config):
    """Convert old config to new format."""
    if not old_config or "hosts" not in old_config:
        print("[FAIL] Invalid old config format")
        return None, None

    old_hosts = old_config["hosts"]

    # Convert hosts
    new_hosts = {}
    for host_name, host_info in old_hosts.items():
        new_host = {
            "hostname": host_info.get("host", host_info.get("hostname", "localhost")),
            "port": host_info.get("port", 22),
            "username": host_info.get("username"),
            "auth_type": "password" if host_info.get("password") else "ssh_key",
            "allowed_tools": [
                "hosts", "exec", "files", "transfer", "sync", "services"
            ],
            "tags": ["migrated"],
            "description": f"Migrated from old config: {host_name}"
        }

        # Add password if present (NOT recommended for production)
        if host_info.get("password"):
            new_host["password"] = host_info["password"]

        # Add SSH key path if present
        if host_info.get("ssh_key_path"):
            new_host["auth_type"] = "ssh_key"
            new_host["key_path"] = host_info["ssh_key_path"]

        new_hosts[host_name] = new_host

    # Create default policy
    new_policy = {
        "version": "1.0",
        "commands": {
            "allow": [
                "ls", "pwd", "whoami", "hostname", "date",
                "df -h", "free -h", "uptime", "ps aux",
                "docker ps", "git status", "systemctl status"
            ],
            "review": [
                "rm", "mv", "cp", "chmod", "chown",
                "systemctl restart", "systemctl stop"
            ],
            "block": [
                "rm -rf /", "shutdown", "reboot", "poweroff",
                "mkfs", "dd if=/dev/zero"
            ]
        },
        "paths": {
            "blocked": [
                "/etc/shadow", "/etc/passwd", "/root",
                "/boot", "/sys", "/proc/sys"
            ],
            "restricted": [
                "/etc", "/usr/bin", "/usr/sbin", "/var/www"
            ],
            "allowed": [
                "/tmp", "/var/tmp", "./", "/opt/app"
            ]
        },
        "tools": {
            "exec": {
                "max_command_length": 1000,
                "timeout_seconds": 300
            },
            "files": {
                "max_file_size_mb": 100
            },
            "transfer": {
                "max_file_size_mb": 500,
                "chunk_size_mb": 10
            },
            "sync": {
                "max_total_size_gb": 10,
                "default_exclude_patterns": [
                    "node_modules", ".git", "__pycache__", "*.pyc"
                ]
            }
        },
        "audit": {
            "enabled": True,
            "log_path": "/var/log/ssh-mcp-server/audit.log",
            "log_level": "INFO",
            "retention_days": 90
        }
    }

    return new_hosts, new_policy


def backup_old_config(config_path):
    """Create a backup of the old configuration."""
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = config_path.parent / f"config.yaml.backup_{timestamp}"

    try:
        shutil.copy2(config_path, backup_path)
        print(f"[OK] Backed up old config to: {backup_path}")
        return backup_path
    except Exception as e:
        print(f"[FAIL] Could not backup config: {e}")
        return None


def save_new_configs(new_hosts, new_policy, config_dir):
    """Save the new configuration files."""
    config_dir = Path(config_dir)
    config_dir.mkdir(parents=True, exist_ok=True)

    hosts_path = config_dir / "hosts.yaml"
    policy_path = config_dir / "policy.yaml"

    try:
        # Save hosts configuration
        with open(hosts_path, 'w') as f:
            yaml.dump({"hosts": new_hosts}, f, default_flow_style=False)
        print(f"[OK] Created: {hosts_path}")

        # Save policy configuration
        with open(policy_path, 'w') as f:
            yaml.dump({"policy": new_policy}, f, default_flow_style=False)
        print(f"[OK] Created: {policy_path}")

        return True
    except Exception as e:
        print(f"[FAIL] Could not save new configs: {e}")
        return False


def main():
    """Main migration function."""
    print("=" * 60)
    print("SSH Remote Tool Configuration Migration (v1 → v2)")
    print("=" * 60)
    print()

    # Paths
    old_config_path = Path.home() / ".ssh-remote" / "config.yaml"
    new_config_dir = Path.home() / ".ssh-remote-v2"

    # Step 1: Load old config
    print("[1/5] Loading old configuration...")
    old_config = load_old_config(old_config_path)
    if not old_config:
        print("[FAIL] Migration aborted: Could not load old config")
        return 1
    print(f"[OK] Loaded old config from: {old_config_path}")
    print()

    # Step 2: Backup old config
    print("[2/5] Creating backup of old configuration...")
    backup_path = backup_old_config(old_config_path)
    if not backup_path:
        print("[WARN] Continuing without backup (not recommended)")
    print()

    # Step 3: Convert to new format
    print("[3/5] Converting to new format...")
    new_hosts, new_policy = convert_to_new_format(old_config)
    if not new_hosts or not new_policy:
        print("[FAIL] Migration aborted: Could not convert config")
        return 1
    print(f"[OK] Converted {len(new_hosts)} hosts")
    print()

    # Step 4: Save new configs
    print("[4/5] Saving new configuration files...")
    if not save_new_configs(new_hosts, new_policy, new_config_dir):
        print("[FAIL] Migration aborted: Could not save new configs")
        return 1
    print()

    # Step 5: Summary
    print("[5/5] Migration complete!")
    print()
    print("=" * 60)
    print("MIGRATION SUMMARY")
    print("=" * 60)
    print(f"Old config: {old_config_path}")
    print(f"Backup: {backup_path}")
    print(f"New config directory: {new_config_dir}")
    print(f"  - hosts.yaml: {len(new_hosts)} hosts migrated")
    print(f"  - policy.yaml: Default policy created")
    print()
    print("NEXT STEPS:")
    print("1. Review the new configuration files:")
    print(f"   {new_config_dir}/hosts.yaml")
    print(f"   {new_config_dir}/policy.yaml")
    print()
    print("2. Update the config directory in your application:")
    print(f"   config_path = {new_config_dir}")
    print()
    print("3. Test the new configuration:")
    print("   python scripts/test_migration.py")
    print()
    print("4. Once verified, you can remove the old config:")
    print(f"   rm {old_config_path}")
    print()
    print("SECURITY NOTE:")
    print("- Passwords have been migrated from the old config")
    print("- Consider migrating to SSH key authentication")
    print("- Review the policy.yaml file for your security requirements")
    print("=" * 60)

    return 0


if __name__ == "__main__":
    sys.exit(main())
