#!/usr/bin/env python3
"""
Migration script to convert existing plaintext config to encrypted format
"""

import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.credentials_manager import SecureCredentialsManager


def main():
    old_config_path = os.path.join(Path.home(), '.ssh-remote', 'config.yaml')

    if not os.path.exists(old_config_path):
        print("No existing configuration found at ~/.ssh-remote/config.yaml")
        print("If you have a custom config location, please edit this script.")
        return

    print("=" * 60)
    print("SSH Remote Tool - Security Migration")
    print("=" * 60)
    print()
    print("This script will migrate your existing SSH configuration")
    print("to use encrypted credential storage.")
    print()
    print("Your passwords will be encrypted and stored securely.")
    print()

    response = input("Continue? (yes/no): ")
    if response.lower() != 'yes':
        print("Migration cancelled.")
        return

    # Optionally set master password
    master_password = input("Master password (press Enter to use system keyring): ")
    master_password = master_password or None

    # Create new secure config
    new_config_path = os.path.join(
        os.environ.get('XDG_CONFIG_HOME',
                      os.path.join(Path.home(), '.config')),
        'ssh-remote',
        'config.yaml'
    )

    secure_manager = SecureCredentialsManager(new_config_path, master_password)

    # Migrate old config
    secure_manager.migrate_old_config(old_config_path)

    print()
    print("Migration complete!")
    print(f"New config location: {new_config_path}")
    print(f"Old config backed up to: {old_config_path}.backup")
    print()
    print("Encryption status:", secure_manager.get_encryption_status())
    print()
    print("Please verify your configuration works and then")
    print("manually delete the backup file.")


if __name__ == '__main__':
    main()
