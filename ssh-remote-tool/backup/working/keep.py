#!/usr/bin/env python3
"""
Simple Persistent SSH - Keep connection alive with auto-reconnect
Usage: py keep.py alaskarian
"""

import sys
import getpass
import time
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
    save = input(f"Save this configuration? (y/n): ").strip().lower()

    if save == 'y':
        save_name = input("Save as (press Enter for username): ").strip()
        if not save_name:
            save_name = username

        save_password = input("Save password? (y/n): ").strip().lower() == 'y'
        config.add_host(save_name, host, username, password if save_password else None, port)
        console.print(f"[green]Saved as '{save_name}'[/green]")

    return host, username, password, port


def print_banner():
    """Print connection banner"""
    console.print()
    console.print("[green]=============================================================[/green]")
    console.print("[cyan]     PERSISTENT SSH SESSION - Connection Manager[/cyan]")
    console.print("[green]=============================================================[/green]")
    console.print("[dim] Connection keeps running until you type 'exit'[/dim]")
    console.print("[dim] Auto-reconnects if connection drops[/dim]")
    console.print("[dim] Press Ctrl+C to disconnect (safe - won't close remote)[/dim]")
    console.print("[green]=============================================================[/green]")
    console.print()


def main():
    if len(sys.argv) < 2:
        console.print("[red]Usage: py keep.py <username>[/red]")
        console.print("\nExample: py keep.py alaskarian")
        sys.exit(1)

    username = sys.argv[1]

    # Get host info
    host, username, password, port = get_host_info(username)

    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    print_banner()

    # Command loop with persistent connection
    ssh = None
    current_dir = ""
    reconnect_attempts = 0
    max_reconnects = 5

    try:
        while True:
            # Connect if not connected
            if ssh is None:
                console.print(f"[cyan]Connecting to {username}@{host}...[/cyan]")

                ssh = SSHManager(host, username, password, port)
                success, message = ssh.connect()

                if not success:
                    console.print(f"[red]{message}[/red]")

                    if reconnect_attempts < max_reconnects:
                        reconnect_attempts += 1
                        console.print(f"[yellow]Reconnecting... ({reconnect_attempts}/{max_reconnects})[/yellow]")
                        time.sleep(2)
                        continue
                    else:
                        console.print("[red]Max reconnection attempts reached.[/red]")
                        break

                console.print(f"[green]Connected![/green]")
                reconnect_attempts = 0  # Reset on successful connect

            # Get current directory
            exit_code, stdout, _ = ssh.execute_command("pwd")
            if exit_code == 0:
                current_dir = stdout.strip()
                if current_dir.startswith(f"/home/{username}"):
                    current_dir = current_dir.replace(f"/home/{username}", "~")
                elif current_dir == f"/home/{username}":
                    current_dir = "~"

            # Show prompt
            prompt = f"\n[green]{username}@{host}[/green]:[blue]{current_dir}[/blue]$ "
            console.print(prompt, end='')

            # Get command
            try:
                cmd = input().strip()
            except EOFError:
                break

            if not cmd:
                continue

            # Handle special commands
            if cmd.lower() == 'exit':
                console.print("[yellow]Closing connection...[/yellow]")
                break

            elif cmd.lower() == 'clear':
                console.print("\033c", end='')
                continue

            elif cmd.lower() == 'disconnect':
                console.print("[yellow]Disconnecting... (session still saved)[/yellow]")
                ssh.close()
                ssh = None
                continue

            elif cmd.lower() == 'help':
                console.print()
                console.print("[cyan]Available Commands:[/cyan]")
                console.print("  [yellow]exit[/yellow]       - Close connection and exit")
                console.print("  [yellow]disconnect[/yellow] - Disconnect (can reconnect)")
                console.print("  [yellow]clear[/yellow]      - Clear screen")
                console.print("  [yellow]help[/yellow]       - Show this help")
                console.print()
                continue

            # Execute command
            try:
                exit_code, stdout, stderr = ssh.execute_command(cmd)

                if stdout:
                    console.print(stdout, end='')

                if stderr:
                    console.print(f"[red]{stderr}[/red]", end='')

                if exit_code != 0:
                    console.print(f"\n[red][Exit code: {exit_code}][/red]")

            except Exception as e:
                console.print(f"\n[red]Connection lost: {e}[/red]")
                console.print("[yellow]Attempting to reconnect...[/yellow]")
                ssh.close()
                ssh = None
                time.sleep(1)

    except KeyboardInterrupt:
        console.print("\n\n[yellow]Session interrupted[/yellow]")
        console.print("[dim]Remote processes may still be running[/dim]")

    finally:
        if ssh:
            ssh.close()
            console.print("[green]Connection closed[/green]")


if __name__ == '__main__':
    main()
