#!/usr/bin/env python3
"""
Interactive SSH Shell - Persistent session
Usage: py shell.py alaskarian
"""

import sys
import getpass
from ssh_manager import SSHManager
from config import ConfigManager
from rich.console import Console
from rich.prompt import Prompt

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


def print_banner(host, username):
    """Print connection banner"""
    console.print()
    console.print("[green]╔═══════════════════════════════════════════════════════╗[/green]")
    console.print(f"[green]║[/green] [cyan]Connected to:[/cyan] [yellow]{username}@{host}[/yellow]                    [green]║[/green]")
    console.print("[green]║[/green] [dim]Type commands and press Enter[/dim]               [green]║[/green]")
    console.print("[green]║[/green] [dim]Commands: 'exit', 'clear', 'help'[/dim]            [green]║[/green]")
    console.print("[green]╚═══════════════════════════════════════════════════════╝[/green]")
    console.print()


def show_help():
    """Show help information"""
    console.print()
    console.print("[cyan]Available Commands:[/cyan]")
    console.print("  [yellow]exit[/yellow]     - Close connection")
    console.print("  [yellow]clear[/yellow]    - Clear screen")
    console.print("  [yellow]help[/yellow]     - Show this help")
    console.print("  [yellow]gpu[/yellow]      - Check GPU status")
    console.print("  [yellow]sys[/yellow]      - System information")
    console.print("  [yellow]pwd[/yellow]      - Print working directory")
    console.print("  [yellow]ls[/yellow]       - List files")
    console.print("  Any other command will be executed on remote server")
    console.print()


def run_gpu_check(ssh):
    """Check GPU status"""
    console.print("[cyan]Checking GPU status...[/cyan]\n")

    exit_code, stdout, stderr = ssh.execute_command("nvidia-smi --query-gpu=name,memory.total,memory.free,memory.used,utilization.gpu,temperature.gpu --format=csv,noheader,nounits")

    if exit_code == 0 and stdout:
        console.print("[green]GPU Information:[/green]")
        parts = stdout.strip().split(', ')
        if len(parts) >= 6:
            console.print(f"  [cyan]Name:[/cyan] {parts[0]}")
            console.print(f"  [cyan]Memory:[/cyan] {parts[2]} MB free / {parts[1]} MB total ({parts[3]} MB used)")
            console.print(f"  [cyan]Utilization:[/cyan] {parts[4]}%")
            console.print(f"  [cyan]Temperature:[/cyan] {parts[5]}°C")
    else:
        console.print("[red]GPU check failed. Make sure NVIDIA drivers are installed.[/red]")
        if stderr:
            console.print(f"[red]{stderr}[/red]")


def run_sys_info(ssh):
    """Show system information"""
    console.print("[cyan]System Information:[/cyan]\n")

    # OS info
    exit_code, stdout, _ = ssh.execute_command("uname -a")
    if stdout:
        console.print(f"  [yellow]OS:[/yellow] {stdout.strip()}")

    # CPU info
    exit_code, stdout, _ = ssh.execute_command("nproc")
    if stdout:
        console.print(f"  [yellow]CPU Cores:[/yellow] {stdout.strip()}")

    # Memory
    exit_code, stdout, _ = ssh.execute_command("free -h | grep Mem")
    if stdout:
        console.print(f"  [yellow]Memory:[/yellow] {stdout.strip()}")

    # Disk
    exit_code, stdout, _ = ssh.execute_command("df -h / | tail -1")
    if stdout:
        parts = stdout.strip().split()
        if len(parts) >= 4:
            console.print(f"  [yellow]Disk:[/yellow] {parts[2]} used / {parts[1]} total ({parts[4]})")

    # GPU
    exit_code, stdout, _ = ssh.execute_command("nvidia-smi -L")
    if stdout:
        console.print(f"  [yellow]GPU:[/yellow] {stdout.strip()}")


def main():
    if len(sys.argv) < 2:
        console.print("[red]Usage: py shell.py <username>[/red]")
        console.print("\nExample: py shell.py alaskarian")
        sys.exit(1)

    username = sys.argv[1]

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

    # Print banner
    print_banner(host, username)

    # Command loop
    current_dir = ""

    while True:
        try:
            # Get current directory
            exit_code, stdout, _ = ssh.execute_command("pwd")
            if exit_code == 0:
                current_dir = stdout.strip()
                # Shorten home directory
                if current_dir.startswith(f"/home/{username}"):
                    current_dir = current_dir.replace(f"/home/{username}", "~")
                elif current_dir == f"/home/{username}":
                    current_dir = "~"

            # Show prompt
            prompt = f"\n[green]{username}@{host}[/green]:[blue]{current_dir}[/blue]$ "
            console.print(prompt, end='')

            # Get command
            cmd = input().strip()

            if not cmd:
                continue

            # Handle special commands
            if cmd.lower() == 'exit':
                console.print("[yellow]Closing connection...[/yellow]")
                break

            elif cmd.lower() == 'clear':
                console.print("\033c", end='')
                console.print()
                continue

            elif cmd.lower() == 'help':
                show_help()
                continue

            elif cmd.lower() == 'gpu':
                run_gpu_check(ssh)
                continue

            elif cmd.lower() == 'sys':
                run_sys_info(ssh)
                continue

            # Execute command
            console.print(f"[dim]Executing: {cmd}[/dim]\n")

            exit_code, stdout, stderr = ssh.execute_command(cmd)

            if stdout:
                console.print(stdout, end='')

            if stderr:
                console.print(f"[red]{stderr}[/red]", end='')

            if exit_code != 0:
                console.print(f"\n[red][Exit code: {exit_code}][/red]")

        except KeyboardInterrupt:
            console.print("\n\n[yellow]Use 'exit' to close the connection[/yellow]")
            continue

        except EOFError:
            break

        except Exception as e:
            console.print(f"\n[red]Error: {e}[/red]")
            break

    ssh.close()
    console.print("[green]Connection closed[/green]")


if __name__ == '__main__':
    main()
