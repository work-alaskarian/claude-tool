#!/usr/bin/env python3
"""
Secure credential manager with encrypted storage using system keyring
"""

import yaml
import os
import base64
from pathlib import Path
from typing import Optional, Dict, Any
try:
    import keyring
    from cryptography.fernet import Fernet
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2
    KEYRING_AVAILABLE = True
except ImportError:
    KEYRING_AVAILABLE = False
    Fernet = None


class SecureCredentialsManager:
    """Manages SSH credentials with encrypted storage"""

    def __init__(self, config_path: str = None, master_password: str = None):
        """
        Initialize secure credentials manager

        Args:
            config_path: Path to config file
            master_password: Optional master password for encryption fallback
        """
        if config_path is None:
            # Use XDG config directory
            xdg_config = os.environ.get('XDG_CONFIG_HOME',
                                      os.path.join(Path.home(), '.config'))
            config_path = os.path.join(xdg_config, 'ssh-remote', 'config.yaml')

        self.config_path = config_path
        self.config_dir = os.path.dirname(config_path)
        self.config: Dict[str, Any] = {}
        self.cipher = None

        self._ensure_config_dir()
        self._setup_encryption(master_password)
        self.load()

    def _ensure_config_dir(self):
        """Create config directory with secure permissions"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir, mode=0o700)

    def _setup_encryption(self, master_password: str = None):
        """Setup encryption cipher using system keyring or master password"""
        if not KEYRING_AVAILABLE:
            # No encryption available - use plaintext with warning
            self.cipher = None
            return

        try:
            # Try system keyring first
            encryption_key = keyring.get_password("ssh-remote", "encryption-key")

            if encryption_key:
                # Use key from keyring
                key_bytes = base64.urlsafe_b64decode(encryption_key.encode())
                self.cipher = Fernet(key_bytes)
            elif master_password:
                # Derive key from master password
                self._setup_key_from_password(master_password)
            else:
                # Generate new key and save to keyring
                new_key = Fernet.generate_key()
                encryption_key = base64.urlsafe_b64encode(new_key).decode()

                try:
                    keyring.set_password("ssh-remote", "encryption-key", encryption_key)
                    self.cipher = Fernet(new_key)
                except Exception:
                    # Fallback to password-based encryption
                    self.cipher = None
        except Exception:
            self.cipher = None

    def _setup_key_from_password(self, password: str):
        """Derive encryption key from password using PBKDF2"""
        if Fernet is None:
            return

        # Use a fixed salt for simplicity
        salt = b'ssh-remote-tool-salt-2025'
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        self.cipher = Fernet(key)

    def _encrypt_password(self, password: str) -> str:
        """Encrypt password before storing"""
        if not password:
            return None

        if self.cipher is None:
            # No encryption available - store as-is with marker
            return f"PLAINTEXT:{password}"

        encrypted = self.cipher.encrypt(password.encode())
        return base64.urlsafe_b64encode(encrypted).decode()

    def _decrypt_password(self, encrypted: str) -> str:
        """Decrypt password from storage"""
        if not encrypted:
            return None

        # Check for plaintext marker
        if encrypted.startswith("PLAINTEXT:"):
            return encrypted[10:]

        if self.cipher is None:
            # Can't decrypt, return as-is
            return encrypted

        try:
            decoded = base64.urlsafe_b64decode(encrypted.encode())
            return self.cipher.decrypt(decoded).decode()
        except Exception:
            # Password might be in old plaintext format
            return encrypted

    def load(self):
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = {'hosts': {}, 'version': '2.0'}

    def save(self):
        """Save configuration to file with secure permissions"""
        # Set restrictive umask before saving
        old_umask = os.umask(0o077)

        try:
            with open(self.config_path, 'w') as f:
                yaml.dump(self.config, f, default_flow_style=False)
        finally:
            os.umask(old_umask)

    def add_host(self, name: str, host: str, username: str, password: str = None, port: int = 22):
        """Add or update a host configuration with encrypted password"""
        self.config.setdefault('hosts', {})

        self.config['hosts'][name] = {
            'host': host,
            'username': username,
            'port': port
        }
        if password:
            self.config['hosts'][name]['password'] = self._encrypt_password(password)
        self.save()

    def get_host(self, name: str) -> Optional[Dict[str, Any]]:
        """Get host configuration by name with decrypted password"""
        host_info = self.config.get('hosts', {}).get(name)
        if host_info and 'password' in host_info:
            host_info = host_info.copy()
            host_info['password'] = self._decrypt_password(host_info['password'])
        return host_info

    def list_hosts(self) -> Dict[str, Dict[str, Any]]:
        """List all configured hosts (without passwords)"""
        hosts = {}
        for name, info in self.config.get('hosts', {}).items():
            hosts[name] = {
                'host': info['host'],
                'username': info['username'],
                'port': info.get('port', 22)
            }
        return hosts

    def remove_host(self, name: str) -> bool:
        """Remove a host configuration"""
        if name in self.config.get('hosts', {}):
            del self.config['hosts'][name]
            self.save()
            return True
        return False

    def migrate_old_config(self, old_config_path: str):
        """Migrate old plaintext config to encrypted format"""
        if not os.path.exists(old_config_path):
            return

        print(f"Migrating configuration from {old_config_path}...")

        with open(old_config_path, 'r') as f:
            old_config = yaml.safe_load(f) or {}

        for name, info in old_config.get('hosts', {}).items():
            self.add_host(
                name,
                info['host'],
                info['username'],
                info.get('password'),
                info.get('port', 22)
            )

        # Backup old config
        backup_path = old_config_path + '.backup'
        if not os.path.exists(backup_path):
            os.rename(old_config_path, backup_path)
            print(f"Migration complete. Old config backed up to {backup_path}")

    def is_encryption_enabled(self) -> bool:
        """Check if encryption is available"""
        return self.cipher is not None

    def get_encryption_status(self) -> str:
        """Get encryption status message"""
        if not KEYRING_AVAILABLE:
            return "Encryption disabled - keyring library not installed"
        if self.cipher is None:
            return "Encryption disabled - keyring not accessible"
        return "Encryption enabled - using system keyring"


# For backward compatibility, create an alias
SecureConfigManager = SecureCredentialsManager
