#!/usr/bin/env python3
"""
Test Configuration Manager - YAML-based configuration for testing tool
Similar to ConfigManager from SSH tool
"""

import yaml
import os
from pathlib import Path
from typing import Optional, Dict, Any, List


class TestConfigManager:
    """Manages testing tool configurations"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(Path.home(), '.testing-tool', 'config.yaml')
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
            self.config = self._get_default_config()
            self.save()

    def save(self):
        """Save configuration to file"""
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration"""
        return {
            'browsers': ['chromium'],
            'default_timeout': 30000,
            'retry_attempts': 3,
            'headless': True,
            'screenshot_on_failure': True,
            'video_on_failure': False,
            'test_data': {
                'users': {
                    'admin': {
                        'username': 'admin',
                        'password': 'admin123'
                    },
                    'test_user': {
                        'username': 'tester',
                        'password': 'test123'
                    }
                }
            },
            'sites': {},
            'reports': {
                'output_dir': './test-reports',
                'formats': ['html', 'json'],
                'include_screenshots': True,
                'include_videos': False,
                'include_console_logs': True
            }
        }

    def add_site(self, name: str, url: str, login_url: str = None,
                 default_user: str = 'test_user', description: str = None):
        """Add or update a site configuration"""
        self.config.setdefault('sites', {})
        self.config['sites'][name] = {
            'url': url,
            'login_url': login_url or f"{url}/login",
            'default_user': default_user,
            'description': description or f"Site: {name}"
        }
        self.save()

    def get_site(self, name: str) -> Optional[Dict[str, Any]]:
        """Get site configuration by name"""
        return self.config.get('sites', {}).get(name)

    def list_sites(self) -> Dict[str, Dict[str, Any]]:
        """List all configured sites"""
        return self.config.get('sites', {})

    def remove_site(self, name: str) -> bool:
        """Remove a site configuration"""
        if name in self.config.get('sites', {}):
            del self.config['sites'][name]
            self.save()
            return True
        return False

    def get_user(self, username: str) -> Optional[Dict[str, Any]]:
        """Get user credentials"""
        return self.config.get('test_data', {}).get('users', {}).get(username)

    def list_users(self) -> Dict[str, Dict[str, Any]]:
        """List all configured users"""
        return self.config.get('test_data', {}).get('users', {})

    def add_user(self, username: str, password: str, email: str = None,
                role: str = 'user'):
        """Add or update a user"""
        self.config.setdefault('test_data', {})
        self.config['test_data'].setdefault('users', {})
        self.config['test_data']['users'][username] = {
            'username': username,
            'password': password,
            'email': email,
            'role': role
        }
        self.save()

    def get_browsers(self) -> List[str]:
        """Get configured browsers"""
        return self.config.get('browsers', ['chromium'])

    def get_timeout(self) -> int:
        """Get default timeout in milliseconds"""
        return self.config.get('default_timeout', 30000)

    def get_retry_attempts(self) -> int:
        """Get number of retry attempts"""
        return self.config.get('retry_attempts', 3)

    def is_headless(self) -> bool:
        """Get headless mode setting"""
        return self.config.get('headless', True)

    def should_screenshot_on_failure(self) -> bool:
        """Get screenshot on failure setting"""
        return self.config.get('screenshot_on_failure', True)

    def should_video_on_failure(self) -> bool:
        """Get video on failure setting"""
        return self.config.get('video_on_failure', False)

    def get_report_config(self) -> Dict[str, Any]:
        """Get report configuration"""
        return self.config.get('reports', {
            'output_dir': './test-reports',
            'formats': ['html', 'json'],
            'include_screenshots': True,
            'include_videos': False,
            'include_console_logs': True
        })

    def set_report_config(self, output_dir: str = None, formats: List[str] = None,
                         include_screenshots: bool = None, include_videos: bool = None,
                         include_console_logs: bool = None):
        """Update report configuration"""
        report_config = self.config.setdefault('reports', {})
        if output_dir is not None:
            report_config['output_dir'] = output_dir
        if formats is not None:
            report_config['formats'] = formats
        if include_screenshots is not None:
            report_config['include_screenshots'] = include_screenshots
        if include_videos is not None:
            report_config['include_videos'] = include_videos
        if include_console_logs is not None:
            report_config['include_console_logs'] = include_console_logs
        self.save()

    def get_api_base_url(self, site_name: str = None) -> Optional[str]:
        """Get API base URL for a site"""
        if site_name:
            site = self.get_site(site_name)
            if site:
                return site.get('api_base_url')
        return self.config.get('api_base_url')
