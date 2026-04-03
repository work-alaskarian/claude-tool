#!/usr/bin/env python3
"""
Configuration manager for SSH connections
"""

import yaml
import os
from pathlib import Path
from typing import Optional, Dict, Any


class ConfigManager:
    """Manages SSH connection configurations"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(Path.home(), '.ssh-remote', 'config.yaml')
        self.config_path = config_path
        self.config_dir = os.path.dirname(config_path)
        self.config: Dict[str, Any] = {}
        self._ensure_config_dir()
        self.load()

    def _ensure_config_dir(self):
        """Create config directory if it doesn't exist"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)

    def load(self):
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = {'hosts': {}}

    def save(self):
        """Save configuration to file"""
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)

    def add_host(self, name: str, host: str, username: str, password: str = None, port: int = 22):
        """Add or update a host configuration"""
        self.config['hosts'][name] = {
            'host': host,
            'username': username,
            'port': port
        }
        if password:
            self.config['hosts'][name]['password'] = password
        self.save()

    def get_host(self, name: str) -> Optional[Dict[str, Any]]:
        """Get host configuration by name"""
        return self.config.get('hosts', {}).get(name)

    def list_hosts(self) -> Dict[str, Dict[str, Any]]:
        """List all configured hosts"""
        return self.config.get('hosts', {})

    def remove_host(self, name: str) -> bool:
        """Remove a host configuration"""
        if name in self.config.get('hosts', {}):
            del self.config['hosts'][name]
            self.save()
            return True
        return False

    def add_script(self, name: str, commands: list):
        """Add a saved script/sequence of commands"""
        if 'scripts' not in self.config:
            self.config['scripts'] = {}
        self.config['scripts'][name] = commands
        self.save()

    def get_script(self, name: str) -> Optional[list]:
        """Get a saved script"""
        return self.config.get('scripts', {}).get(name)

    def list_scripts(self) -> Dict[str, list]:
        """List all saved scripts"""
        return self.config.get('scripts', {})
