#!/usr/bin/env python3
"""
SSH - Simple SSH Remote Login Tool
Usage: py ssh.py <username> [commands...]

Examples:
    py ssh.py alaskarian                    # Interactive shell
    py ssh.py alaskarian ls -la             # Run command
    py ssh.py alaskarian "whoami; pwd"      # Multiple commands
"""

import sys
import os
import getpass
import subprocess
from ssh_manager import SSHManager
from config import ConfigManager
from rich.console import Console

console = Console()
config = ConfigManager()


def get_host_info(username):
    """Check if user exists in config, otherwise prompt for info"""

    # Check if already configured
    for name, info in config.list_hosts().items():
        if info['username'] == username:
            # Found matching username
            if 'password' in info and info['password']:
                return info['host'], username, info['password'], info.get('port', 22)
            else:
                return info['host'], username, None, info.get('port', 22)

    # Not configured, prompt for details
    console.print(f"[cyan]First time connecting as {username}[/cyan]")
    host = input("Enter IP or hostname: ").strip()

    port_input = input("Enter port (default 22): ").strip()
    port = int(port_input) if port_input else 22

    password = getpass.getpass(f"Password for {username}@{host}: ")

    # Ask if they want to save
    save = input(f"Save this configuration for {username}? (y/n): ").strip().lower()

    if save == 'y':
        save_name = input("Save as (profile name, press Enter to use username): ").strip()
        if not save_name:
            save_name = username

        save_password = input("Save password? (y/n): ").strip().lower() == 'y'
        config.add_host(save_name, host, username, password if save_password else None, port)
        console.print(f"[green]Saved as '{save_name}'[/green]")

    return host, username, password, port


def run_interactive_ssh(host, username, password, port):
    """Use native Windows SSH for interactive session"""
    console.print(f"[cyan]Opening interactive shell to {username}@{host}...[/cyan]")
    console.print("[dim]Type 'exit' to close[/dim]\n")

    # Use native Windows SSH if available
    try:
        # Use plink or native ssh
        result = subprocess.run(
            ['ssh', f'{username}@{host}', '-p', str(port)],
            input=password + '\n',
            text=True,
            capture_output=False
        )
    except FileNotFoundError:
        # Fallback: Use paramiko simple shell
        ssh = SSHManager(host, username, password, port)
        success, message = ssh.connect()

        if not success:
            console.print(f"[red]{message}[/red]")
            return False

        console.print("[green]Connected![/green]")
        console.print("[dim]Note: For full interactive shell, install Windows OpenSSH client[/dim]")
        console.print("[dim]Or use: py ssh_cli.py shell -h {host} -u {username}[/dim]\n")

        # Run a simple command loop
        try:
            while True:
                try:
                    cmd = input(f"{username}@{host}$ ")
                    if cmd.lower() in ['exit', 'quit']:
                        break

                    if cmd.strip():
                        exit_code, stdout, stderr = ssh.execute_command(cmd)
                        if stdout:
                            console.print(stdout, end='')
                        if stderr:
                            console.print(f"[red]{stderr}[/red]", end='')
                except EOFError:
                    break
        except KeyboardInterrupt:
            console.print("\n[yellow]Closing connection...[/yellow]")
        finally:
            ssh.close()

    return True


def main():
    if len(sys.argv) < 2:
        console.print("[red]Usage: py ssh.py <username> [commands...][/red]")
        console.print("\nExamples:")
        console.print("  py ssh.py alaskarian                  # Interactive shell")
        console.print("  py ssh.py alaskarian ls -la           # Run command")
        console.print("  py ssh.py alaskarian \"whoami; pwd\"    # Multiple commands")
        sys.exit(1)

    username = sys.argv[1]

    # Get host info (from config or prompt user)
    host, username, password, port = get_host_info(username)

    # Prompt for password if not saved
    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    # If commands provided, execute them
    if len(sys.argv) > 2:
        console.print(f"[cyan]Connecting to {username}@{host}...[/cyan]")

        with SSHManager(host, username, password, port) as ssh:
            commands = ' '.join(sys.argv[2:])
            console.print(f"\n[yellow]$ {commands}[/yellow]")
            exit_code, stdout, stderr = ssh.execute_command(commands)

            if stdout:
                console.print(stdout, end='')
            if stderr:
                console.print(f"[red]{stderr}[/red]", end='')

            if exit_code == 0:
                console.print("[green][OK][/green]")
            else:
                console.print(f"[red][FAIL] Exit code: {exit_code}[/red]")
        return

    # No commands - open interactive shell
    run_interactive_ssh(host, username, password, port)


if __name__ == '__main__':
    main()
