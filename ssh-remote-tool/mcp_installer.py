#!/usr/bin/env python3
"""
MCP Installer CLI - Interactive tool for installing and managing MCP servers
Supports SSH MCP Server with PM2 background process management
"""

import os
import sys
import json
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Optional


class MCPInstaller:
    """MCP Server Installer and Manager"""

    def __init__(self):
        self.project_root = Path(__file__).parent.absolute()
        self.mcp_servers = self._get_available_mcp_servers()
        self.config_dir = Path.home() / ".ssh-remote"
        self.config_file = self.config_dir / "config.yaml"

    def _get_available_mcp_servers(self) -> Dict[str, Dict]:
        """Get available MCP servers in the project"""
        return {
            "ssh-remote": {
                "name": "SSH Remote Tool",
                "description": "Execute commands, transfer files, and monitor remote servers via SSH",
                "script": "working/ssh_mcp_server.py",
                "command": "python",
                "tools": [
                    "ssh_execute - Execute commands on remote server",
                    "ssh_gpu_status - Get GPU information",
                    "ssh_system_info - Get system information",
                    "ssh_mkdir - Create directories",
                    "ssh_list_files - List files",
                    "ssh_upload_file - Upload files",
                    "ssh_download_file - Download files",
                    "ssh_rsync_sync - Sync directories with rsync"
                ],
                "enabled": True
            },
            "ssh-websocket": {
                "name": "SSH WebSocket Server",
                "description": "SSH MCP Server with WebSocket transport for real-time communication",
                "script": "working/ssh_ws_mcp_server.py",
                "command": "python",
                "tools": [
                    "Real-time SSH command execution",
                    "WebSocket-based communication",
                    "Enhanced error handling"
                ],
                "enabled": False  # Optional/Advanced
            }
        }

    def print_header(self):
        """Print installer header"""
        print("\n" + "="*70)
        print("  MCP Server Installer & Manager".center(70))
        print("  Install and manage MCP servers for Claude Desktop/CLI".center(70))
        print("="*70 + "\n")

    def print_menu(self):
        """Print main menu"""
        print("Main Menu:")
        print("-" * 70)
        print("1. Install MCP Servers")
        print("2. List Available MCP Servers")
        print("3. Configure Claude Desktop")
        print("4. Manage Background Services (PM2)")
        print("5. View Installed Servers")
        print("6. Uninstall MCP Servers")
        print("7. Clean Up Temporary Files")
        print("0. Exit")
        print("-" * 70)

    def list_available_servers(self):
        """List all available MCP servers"""
        self.print_header()
        print("Available MCP Servers:")
        print("-" * 70)

        for server_id, server_info in self.mcp_servers.items():
            status = "[ENABLED]" if server_info["enabled"] else "[OPTIONAL]"
            print(f"\n{status} {server_id}")
            print(f"  Name: {server_info['name']}")
            print(f"  Description: {server_info['description']}")
            print(f"  Script: {server_info['script']}")
            print(f"  Tools:")
            for tool in server_info['tools']:
                print(f"    - {tool}")

        print("\n" + "-" * 70)

    def select_servers(self) -> List[str]:
        """Interactive server selection"""
        print("\nSelect MCP Servers to Install:")
        print("-" * 70)

        available = [k for k, v in self.mcp_servers.items() if v["enabled"]]

        for idx, server_id in enumerate(available, 1):
            server = self.mcp_servers[server_id]
            print(f"{idx}. {server_id} - {server['name']}")
            print(f"   {server['description']}")

        print("\0. Select All")
        print("-" * 70)

        choice = input("\nEnter server numbers (comma-separated, or '0' for all): ").strip()

        if choice == "0":
            return available

        selected = []
        try:
            for num in choice.split(','):
                idx = int(num.strip()) - 1
                if 0 <= idx < len(available):
                    selected.append(available[idx])
        except ValueError:
            print("[FAIL] Invalid input")
            return []

        return selected

    def install_dependencies(self):
        """Install Python dependencies"""
        print("\n[OK] Installing dependencies...")

        requirements_file = self.project_root / "working" / "requirements.txt"

        if not requirements_file.exists():
            print("[WARN] requirements.txt not found, creating default...")
            default_requirements = [
                "paramiko>=3.0.0",
                "click>=8.1.0",
                "rich>=13.0.0",
                "pyyaml>=6.0",
                "mcp>=0.1.0",
                "pydantic>=2.0.0"
            ]
            with open(requirements_file, 'w') as f:
                f.write('\n'.join(default_requirements))

        try:
            subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)],
                check=True,
                capture_output=True,
                text=True
            )
            print("[OK] Dependencies installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to install dependencies: {e.stderr}")
            return False

    def install_servers(self, server_ids: List[str]):
        """Install selected MCP servers"""
        if not server_ids:
            print("[FAIL] No servers selected")
            return False

        print(f"\n[OK] Installing {len(server_ids)} MCP server(s)...")

        # Install dependencies first
        if not self.install_dependencies():
            return False

        # Create config directory
        self.config_dir.mkdir(parents=True, exist_ok=True)
        print(f"[OK] Config directory: {self.config_dir}")

        # Verify server scripts exist
        for server_id in server_ids:
            server_info = self.mcp_servers[server_id]
            script_path = self.project_root / server_info["script"]

            if not script_path.exists():
                print(f"[FAIL] Server script not found: {script_path}")
                return False

            print(f"[OK] Server script verified: {server_id}")

        print(f"\n[OK] All {len(server_ids)} server(s) installed successfully!")
        return True

    def configure_claude_desktop(self, server_ids: List[str] = None):
        """Configure Claude Desktop with MCP servers"""
        if server_ids is None:
            server_ids = list(self.mcp_servers.keys())

        print("\n[OK] Configuring Claude Desktop...")

        # Get Claude Desktop config path
        if sys.platform == "win32":
            appdata = os.path.expandvars("%APPDATA%")
            claude_dir = Path(appdata) / "Claude"
        elif sys.platform == "darwin":
            claude_dir = Path.home() / "Library" / "Application Support" / "Claude"
        else:
            claude_dir = Path.home() / ".config" / "Claude"

        config_file = claude_dir / "claude_desktop_config.json"

        # Create directory if needed
        claude_dir.mkdir(parents=True, exist_ok=True)

        # Load existing config
        existing_config = {}
        if config_file.exists():
            with open(config_file, 'r') as f:
                existing_config = json.load(f)
            print(f"[OK] Loaded existing config")

        # Add MCP servers
        if "mcpServers" not in existing_config:
            existing_config["mcpServers"] = {}

        for server_id in server_ids:
            server_info = self.mcp_servers[server_id]
            script_path = self.project_root / server_info["script"]

            existing_config["mcpServers"][server_id] = {
                "command": server_info["command"],
                "args": [str(script_path.absolute())]
            }
            print(f"[OK] Added {server_id} to config")

        # Backup existing config
        if config_file.exists():
            backup_path = config_file.with_suffix('.json.backup')
            shutil.copy(config_file, backup_path)
            print(f"[OK] Backup created: {backup_path}")

        # Write config
        with open(config_file, 'w') as f:
            json.dump(existing_config, f, indent=2)

        print(f"[OK] Configuration written to: {config_file}")
        print("\nConfiguration added:")
        print(json.dumps(existing_config["mcpServers"], indent=2))
        print("\n[OK] Restart Claude Desktop to apply changes")

    def setup_pm2(self, server_ids: List[str]):
        """Setup PM2 for background process management"""
        print("\n[OK] Setting up PM2 background services...")

        # Check if PM2 is installed
        try:
            result = subprocess.run(
                ["pm2", "--version"],
                capture_output=True,
                text=True,
                timeout=5
            )
            if result.returncode != 0:
                print("[WARN] PM2 not found. Installing PM2...")
                self.install_pm2()
        except (FileNotFoundError, subprocess.TimeoutExpired):
            print("[WARN] PM2 not found. Installing PM2...")
            if not self.install_pm2():
                return False

        # Create PM2 ecosystem file
        ecosystem_file = self.project_root / "ecosystem.config.cjs"

        apps = []
        for server_id in server_ids:
            server_info = self.mcp_servers[server_id]
            script_path = self.project_root / server_info["script"]

            apps.append({
                "name": f"mcp-{server_id}",
                "script": sys.executable,
                "args": [str(script_path.absolute())],
                "cwd": str(self.project_root),
                "instances": 1,
                "autorestart": True,
                "watch": False,
                "max_memory_restart": "1G",
                "env": {
                    "PYTHONUNBUFFERED": "1",
                    "LOG_LEVEL": "INFO"
                }
            })

        ecosystem_config = {
            "apps": apps
        }

        # Write ecosystem file
        with open(ecosystem_file, 'w') as f:
            f.write(f"module.exports = {json.dumps(ecosystem_config, indent=2)};")

        print(f"[OK] PM2 ecosystem file created: {ecosystem_file}")

        # Start services with PM2
        try:
            subprocess.run(
                ["pm2", "start", str(ecosystem_file)],
                check=True,
                cwd=self.project_root
            )
            print("[OK] PM2 services started")

            # Save PM2 process list
            subprocess.run(
                ["pm2", "save"],
                check=True
            )
            print("[OK] PM2 process list saved")

            # Setup PM2 startup script
            print("\n[INFO] To enable PM2 to start on system boot, run:")
            print("  pm2 startup")
            print("  (follow the instructions provided)")

            return True

        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to start PM2 services: {e}")
            return False

    def install_pm2(self) -> bool:
        """Install PM2 process manager"""
        print("[OK] Installing PM2...")

        try:
            # Install PM2 globally via npm
            subprocess.run(
                ["npm", "install", "-g", "pm2"],
                check=True,
                capture_output=True,
                text=True
            )
            print("[OK] PM2 installed successfully")
            return True
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to install PM2: {e}")
            print("[INFO] Please install PM2 manually:")
            print("  npm install -g pm2")
            return False

    def manage_pm2_services(self):
        """Manage PM2 services"""
        print("\nPM2 Service Management:")
        print("-" * 70)
        print("1. Start Services")
        print("2. Stop Services")
        print("3. Restart Services")
        print("4. View Service Status")
        print("5. View Service Logs")
        print("6. Delete Services")
        print("0. Back to Main Menu")
        print("-" * 70)

        choice = input("\nEnter choice: ").strip()

        if choice == "1":
            self.start_pm2_services()
        elif choice == "2":
            self.stop_pm2_services()
        elif choice == "3":
            self.restart_pm2_services()
        elif choice == "4":
            self.view_pm2_status()
        elif choice == "5":
            self.view_pm2_logs()
        elif choice == "6":
            self.delete_pm2_services()

    def start_pm2_services(self):
        """Start PM2 services"""
        print("\n[OK] Starting PM2 services...")
        try:
            ecosystem_file = self.project_root / "ecosystem.config.cjs"
            if ecosystem_file.exists():
                subprocess.run(
                    ["pm2", "start", str(ecosystem_file)],
                    check=True
                )
                subprocess.run(["pm2", "save"], check=True)
                print("[OK] PM2 services started")
            else:
                print("[FAIL] ecosystem.config.cjs not found. Install MCP servers first.")
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to start services: {e}")

    def stop_pm2_services(self):
        """Stop PM2 services"""
        print("\n[OK] Stopping PM2 services...")
        try:
            subprocess.run(
                ["pm2", "stop", "all"],
                check=True
            )
            print("[OK] PM2 services stopped")
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to stop services: {e}")

    def restart_pm2_services(self):
        """Restart PM2 services"""
        print("\n[OK] Restarting PM2 services...")
        try:
            subprocess.run(
                ["pm2", "restart", "all"],
                check=True
            )
            print("[OK] PM2 services restarted")
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to restart services: {e}")

    def view_pm2_status(self):
        """View PM2 service status"""
        print("\n[OK] PM2 Service Status:")
        print("-" * 70)
        try:
            subprocess.run(["pm2", "status"])
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to get status: {e}")

    def view_pm2_logs(self):
        """View PM2 service logs"""
        print("\n[OK] PM2 Service Logs:")
        print("-" * 70)
        print("[INFO] Press Ctrl+C to exit logs")
        try:
            subprocess.run(["pm2", "logs"])
        except KeyboardInterrupt:
            print("\n[OK] Logs closed")
        except subprocess.CalledProcessError as e:
            print(f"[FAIL] Failed to get logs: {e}")

    def delete_pm2_services(self):
        """Delete PM2 services"""
        print("\n[WARN] This will delete all PM2 services")
        confirm = input("Are you sure? (yes/no): ").strip().lower()

        if confirm == "yes":
            try:
                subprocess.run(
                    ["pm2", "delete", "all"],
                    check=True
                )
                subprocess.run(["pm2", "save"], check=True)
                print("[OK] PM2 services deleted")
            except subprocess.CalledProcessError as e:
                print(f"[FAIL] Failed to delete services: {e}")
        else:
            print("[INFO] Operation cancelled")

    def view_installed_servers(self):
        """View installed MCP server configurations"""
        self.print_header()
        print("Installed MCP Servers:")
        print("-" * 70)

        # Get Claude Desktop config
        if sys.platform == "win32":
            appdata = os.path.expandvars("%APPDATA%")
            claude_dir = Path(appdata) / "Claude"
        elif sys.platform == "darwin":
            claude_dir = Path.home() / "Library" / "Application Support" / "Claude"
        else:
            claude_dir = Path.home() / ".config" / "Claude"

        config_file = claude_dir / "claude_desktop_config.json"

        if config_file.exists():
            with open(config_file, 'r') as f:
                config = json.load(f)

            if "mcpServers" in config:
                for server_id, server_config in config["mcpServers"].items():
                    print(f"\n{server_id}")
                    print(f"  Command: {server_config['command']}")
                    print(f"  Args: {server_config['args']}")
            else:
                print("[INFO] No MCP servers configured in Claude Desktop")
        else:
            print("[INFO] Claude Desktop config not found")

        # Check PM2 status
        print("\n" + "-" * 70)
        print("PM2 Service Status:")
        try:
            result = subprocess.run(
                ["pm2", "list"],
                capture_output=True,
                text=True
            )
            if result.returncode == 0:
                print(result.stdout)
            else:
                print("[INFO] PM2 services not running")
        except FileNotFoundError:
            print("[INFO] PM2 not installed")

    def uninstall_servers(self):
        """Uninstall MCP servers"""
        print("\n[WARN] Uninstall MCP Servers")
        print("-" * 70)

        # Remove from Claude Desktop config
        if sys.platform == "win32":
            appdata = os.path.expandvars("%APPDATA%")
            claude_dir = Path(appdata) / "Claude"
        elif sys.platform == "darwin":
            claude_dir = Path.home() / "Library" / "Application Support" / "Claude"
        else:
            claude_dir = Path.home() / ".config" / "Claude"

        config_file = claude_dir / "claude_desktop_config.json"

        if config_file.exists():
            with open(config_file, 'r') as f:
                config = json.load(f)

            if "mcpServers" in config:
                servers_to_remove = list(config["mcpServers"].keys())

                for server_id in servers_to_remove:
                    if server_id in self.mcp_servers:
                        del config["mcpServers"][server_id]
                        print(f"[OK] Removed {server_id} from Claude Desktop config")

                # Write updated config
                with open(config_file, 'w') as f:
                    json.dump(config, f, indent=2)

                print("[OK] Claude Desktop config updated")

        # Stop and delete PM2 services
        try:
            subprocess.run(
                ["pm2", "delete", "all"],
                capture_output=True
            )
            subprocess.run(["pm2", "save"], capture_output=True)
            print("[OK] PM2 services deleted")
        except FileNotFoundError:
            pass

        # Remove ecosystem file
        ecosystem_file = self.project_root / "ecosystem.config.cjs"
        if ecosystem_file.exists():
            ecosystem_file.unlink()
            print("[OK] PM2 ecosystem file removed")

        print("\n[OK] MCP servers uninstalled")

    def cleanup_temp_files(self):
        """Clean up temporary files"""
        print("\n[OK] Cleaning up temporary files...")

        temp_patterns = [
            "*.tmp",
            "*.temp",
            "*.pyc",
            "__pycache__",
            ".pytest_cache",
            "*.bak",
            "*.backup"
        ]

        removed_count = 0

        for pattern in temp_patterns:
            if pattern == "__pycache__" or pattern == ".pytest_cache":
                # Remove directories
                for dir_path in self.project_root.rglob(pattern):
                    if dir_path.is_dir():
                        shutil.rmtree(dir_path, ignore_errors=True)
                        removed_count += 1
                        print(f"[OK] Removed directory: {dir_path.relative_to(self.project_root)}")
            else:
                # Remove files
                for file_path in self.project_root.rglob(pattern):
                    if file_path.is_file():
                        file_path.unlink()
                        removed_count += 1
                        print(f"[OK] Removed file: {file_path.relative_to(self.project_root)}")

        print(f"\n[OK] Cleanup complete! Removed {removed_count} temporary file(s)")

    def run(self):
        """Run the installer CLI"""
        while True:
            self.print_header()
            self.print_menu()

            choice = input("\nEnter choice: ").strip()

            if choice == "0":
                print("\n[OK] Goodbye!")
                break
            elif choice == "1":
                # Install MCP Servers
                selected = self.select_servers()
                if selected:
                    if self.install_servers(selected):
                        configure = input("\nConfigure Claude Desktop now? (yes/no): ").strip().lower()
                        if configure == "yes":
                            self.configure_claude_desktop(selected)

                        setup_pm2 = input("\nSetup PM2 background services? (yes/no): ").strip().lower()
                        if setup_pm2 == "yes":
                            self.setup_pm2(selected)
            elif choice == "2":
                self.list_available_servers()
            elif choice == "3":
                selected = self.select_servers()
                if selected:
                    self.configure_claude_desktop(selected)
            elif choice == "4":
                self.manage_pm2_services()
            elif choice == "5":
                self.view_installed_servers()
            elif choice == "6":
                self.uninstall_servers()
            elif choice == "7":
                self.cleanup_temp_files()
            else:
                print("[FAIL] Invalid choice")

            input("\nPress Enter to continue...")


def main():
    """Main entry point"""
    installer = MCPInstaller()

    try:
        installer.run()
    except KeyboardInterrupt:
        print("\n\n[OK] Installation cancelled by user")
        sys.exit(0)
    except Exception as e:
        print(f"\n[FAIL] An error occurred: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
