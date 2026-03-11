#!/usr/bin/env python3
"""
Persistent SSH Session Manager
Keeps your session alive even after disconnect!
Usage: py session.py alaskarian
"""

import sys
import getpass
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


def setup_tmux(ssh, session_name="persistent"):
    """Setup tmux on remote server"""

    console.print(f"[cyan]Setting up persistent session '{session_name}'...[/cyan]")

    # Check if tmux is installed
    exit_code, _, _ = ssh.execute_command("which tmux")

    if exit_code != 0:
        console.print("[yellow]tmux not found. Installing...[/yellow]")
        ssh.execute_command("sudo apt update && sudo apt install -y tmux")
        console.print("[green]tmux installed![/green]")

    # Create or attach to tmux session
    exit_code, stdout, _ = ssh.execute_command(f"tmux has-session -t {session_name} 2>/dev/null && echo 'exists' || echo 'new'")

    if 'exists' in stdout:
        console.print(f"[green]Attaching to existing session '{session_name}'[/green]")
        console.print("[dim]Your previous session is still running![/dim]\n")
        return True
    else:
        console.print(f"[green]Creating new persistent session '{session_name}'[/green]\n")
        return False


def print_help():
    """Print tmux help"""
    console.print()
    console.print("[cyan]======================================================[/cyan]")
    console.print("[yellow]         PERSISTENT SESSION - TMUX CONTROLS      [/yellow]")
    console.print("[cyan]======================================================[/cyan]")
    console.print()
    console.print("[green]Basic Commands:[/green]")
    console.print("  [yellow]Ctrl+B then D[/yellow]     - Detach (keep session running)")
    console.print("  [yellow]Ctrl+B then C[/yellow]     - Create new window")
    console.print("  [yellow]Ctrl+B then N[/yellow]     - Next window")
    console.print("  [yellow]Ctrl+B then P[/yellow]     - Previous window")
    console.print("  [yellow]Ctrl+B then 0-9[/yellow]   - Switch to window")
    console.print("  [yellow]Ctrl+B then ,[yellow]      - Rename window")
    console.print()
    console.print("[green]Advanced:[/green]")
    console.print("  [yellow]Ctrl+B then %[yellow]      - Split horizontal")
    console.print("  [yellow]Ctrl+B then \"[/yellow]      - Split vertical")
    console.print("  [yellow]Ctrl+B then Arrow[/yellow] - Move between panes")
    console.print("  [yellow]Ctrl+B then :[/yellow]     - Command mode")
    console.print()
    console.print("[green]Session Management:[/green]")
    console.print("  Type [yellow]'exit'[/yellow] in shell to close current window")
    console.print("  Close all windows to end session")
    console.print("  Run this script again to reattach!")
    console.print()
    console.print("[cyan]======================================================[/cyan]")
    console.print()


def main():
    if len(sys.argv) < 2:
        console.print("[red]Usage: py session.py <username>[/red]")
        console.print("\nExample: py session.py alaskarian")
        sys.exit(1)

    username = sys.argv[1]
    session_name = f"{username}-persistent"

    # Get host info
    host, username, password, port = get_host_info(username)

    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    # Connect
    console.print(f"[cyan]Connecting to {username}@{host}...[/cyan]")

    ssh = SSHManager(host, username, password, port)
    success, message = ssh.connect()

    if not success:
        console.print(f"[red]{message}[/red]")
        sys.exit(1)

    console.print(f"[green]Connected![/green]\n")

    # Setup tmux
    session_exists = setup_tmux(ssh, session_name)

    # Print help
    print_help()

    if session_exists:
        # Attach to existing session
        console.print("[dim]Attaching to your previous session...[/dim]\n")
    else:
        # Create new session
        console.print("[dim]Starting new persistent session...[/dim]\n")

    # Import necessary modules for interactive shell
    import subprocess

    try:
        # Use native SSH with tmux for proper terminal support
        ssh_cmd = [
            'ssh',
            '-t',  # Force pseudo-terminal
            f'{username}@{host}',
            '-p', str(port),
            f'tmux attach-session -t {session_name} || tmux new-session -s {session_name}'
        ]

        console.print("[dim]Press Ctrl+B then D to detach (keep session running)[/dim]\n")

        # Run SSH with tmux
        result = subprocess.run(ssh_cmd, stdin=sys.stdin, stdout=sys.stdout, stderr=sys.stderr)

        console.print("\n[cyan]Session detached.[/cyan]")
        console.print("[green]Your session is still running![/green]")
        console.print(f"[dim]Run 'py session.py {username.split("@")[0]}' again to reattach[/dim]")

    except Exception as e:
        console.print(f"\n[red]Error: {e}[/red]")
        console.print("[yellow]Falling back to basic SSH connection...[/yellow]")

        # Fallback to basic connection
        console.print("\n[green]Connected! Type 'exit' to close.[/green]\n")

        while True:
            try:
                cmd = input(f"{username}@{host}$ ").strip()

                if not cmd:
                    continue

                if cmd.lower() == 'exit':
                    console.print("[yellow]Closing session...[/yellow]")
                    break

                exit_code, stdout, stderr = ssh.execute_command(cmd)

                if stdout:
                    console.print(stdout, end='')
                if stderr:
                    console.print(f"[red]{stderr}[/red]", end='')

            except KeyboardInterrupt:
                console.print("\n[yellow]Use 'exit' to close[/yellow]")
            except EOFError:
                break

    ssh.close()
    console.print("[green]Connection closed[/green]")


if __name__ == '__main__':
    main()
