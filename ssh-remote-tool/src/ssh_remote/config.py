"""
Configuration Manager - Handles SSH connection credentials

Loads and saves SSH credentials from ~/.ssh-remote/config.yaml
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional


class ConfigManager:
    """
    Manages SSH connection configurations.

    Stores host credentials in ~/.ssh-remote/config.yaml
    """

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize config manager

        Args:
            config_path: Custom config file path (optional)
        """
        if config_path is None:
            config_path = os.path.join(Path.home(), ".ssh-remote", "config.yaml")

        self.config_path = config_path
        self.config_dir = os.path.dirname(config_path)
        self.config: Dict[str, Any] = {}
        self._ensure_config_dir()
        self.load()

    def _ensure_config_dir(self) -> None:
        """Create config directory if it doesn't exist"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)

    def load(self) -> None:
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, "r") as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = {"hosts": {}}

    def save(self) -> None:
        """Save configuration to file"""
        with open(self.config_path, "w") as f:
            yaml.dump(self.config, f, default_flow_style=False)

    def add_host(
        self,
        name: str,
        host: str,
        username: str,
        password: Optional[str] = None,
        port: int = 22,
    ) -> None:
        """
        Add or update a host configuration

        Args:
            name: Host name/alias
            host: Server hostname or IP
            username: SSH username
            password: SSH password (optional)
            port: SSH port (default: 22)
        """
        self.config["hosts"][name] = {
            "host": host,
            "username": username,
            "port": port,
        }
        if password:
            self.config["hosts"][name]["password"] = password
        self.save()

    def get_host(self, name: str) -> Optional[Dict[str, Any]]:
        """
        Get host configuration by name

        Args:
            name: Host name/alias

        Returns:
            Host configuration dict or None
        """
        return self.config.get("hosts", {}).get(name)

    def list_hosts(self) -> Dict[str, Dict[str, Any]]:
        """
        List all configured hosts

        Returns:
            Dict mapping host names to configurations
        """
        return self.config.get("hosts", {})

    def remove_host(self, name: str) -> bool:
        """
        Remove a host configuration

        Args:
            name: Host name/alias

        Returns:
            True if removed, False if not found
        """
        if name in self.config.get("hosts", {}):
            del self.config["hosts"][name]
            self.save()
            return True
        return False

    def find_host_by_username(self, username: str) -> Optional[Dict[str, Any]]:
        """
        Find host configuration by username

        Args:
            username: SSH username to search for

        Returns:
            Host configuration dict or None
        """
        for name, info in self.list_hosts().items():
            if info.get("username") == username:
                return {"name": name, **info}
        return None
