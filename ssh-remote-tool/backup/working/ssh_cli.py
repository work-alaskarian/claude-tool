#!/usr/bin/env python3
"""
SSH Remote Tool - Main CLI Interface
"""

import click
import sys
import select
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.prompt import Prompt, Confirm
from rich.syntax import Syntax
import getpass

from ssh_manager import SSHManager
from config import ConfigManager

console = Console()
config_manager = ConfigManager()


@click.group()
@click.version_option(version='1.0.0')
def cli():
    """SSH Remote Tool - Manage and execute commands on remote servers"""
    pass


@cli.command()
@click.option('--host', '-h', required=True, help='Remote host IP or hostname')
@click.option('--username', '-u', required=True, help='SSH username')
@click.option('--password', '-p', help='SSH password (will prompt if not provided)')
@click.option('--port', default=22, help='SSH port (default: 22)')
@click.argument('commands', nargs=-1)
def exec(host, username, password, port, commands):
    """Execute commands on remote host

    Examples:
        ssh-remote exec -h 192.168.1.100 -u admin "ls -la" "whoami"
        ssh-remote exec -h example.com -u user -p 2222 "mkdir -p /tmp/test"
    """
    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    console.print(f"[cyan]Connecting to {username}@{host}:{port}...[/cyan]")

    with SSHManager(host, username, password, port) as ssh:
        for cmd in commands:
            console.print(f"\n[yellow]$ {cmd}[/yellow]")
            exit_code, stdout, stderr = ssh.execute_command(cmd)

            if stdout:
                console.print(stdout, end='')
            if stderr:
                console.print(f"[red]{stderr}[/red]", end='')

            status = "[green][OK][/green]" if exit_code == 0 else f"[red][FAIL] (exit: {exit_code})[/red]"
            console.print(status)


@cli.command()
@click.option('--host', '-h', required=True, help='Remote host IP or hostname')
@click.option('--username', '-u', required=True, help='SSH username')
@click.option('--password', '-p', help='SSH password (will prompt if not provided)')
@click.option('--port', default=22, help='SSH port (default: 22)')
def shell(host, username, password, port):
    """Open interactive SSH shell

    Example:
        ssh-remote shell -h 192.168.1.100 -u admin
    """
    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    console.print(f"[cyan]Connecting to {username}@{host}:{port}...[/cyan]")

    ssh = SSHManager(host, username, password, port)
    success, message = ssh.connect()

    if not success:
        console.print(f"[red]{message}[/red]")
        sys.exit(1)

    console.print(f"[green]Connected![/green]")
    console.print("[dim]Type 'exit' or Ctrl+C to close the connection[/dim]\n")

    try:
        shell_channel = ssh.get_shell()

        while True:
            # Receive data from remote
            if shell_channel.recv_ready():
                data = shell_channel.recv(4096).decode('utf-8', errors='ignore')
                console.print(data, end='')

            # Send local input to remote
            if select.select([sys.stdin], [], [], 0.1)[0]:
                cmd = sys.stdin.readline()
                shell_channel.send(cmd)

            if shell_channel.exit_status_ready():
                break

    except KeyboardInterrupt:
        console.print("\n[yellow]Closing connection...[/yellow]")
    finally:
        ssh.close()
        console.print("[green]Connection closed[/green]")


@cli.command()
@click.option('--host', '-h', required=True, help='Remote host IP or hostname')
@click.option('--username', '-u', required=True, help='SSH username')
@click.option('--password', '-p', help='SSH password (will prompt if not provided)')
@click.option('--port', default=22, help='SSH port (default: 22)')
@click.argument('path')
@click.option('--parents', '-p', is_flag=True, help='Create parent directories')
@click.option('--mode', default='755', help='Permission mode (default: 755)')
def mkdir(host, username, password, port, path, parents, mode):
    """Create directory on remote host

    Examples:
        ssh-remote mkdir -h 192.168.1.100 -u admin /tmp/newdir
        ssh-remote mkdir -h example.com -u user /opt/app -p -m 750
    """
    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    console.print(f"[cyan]Connecting to {host}...[/cyan]")

    with SSHManager(host, username, password, port) as ssh:
        exit_code, stdout, stderr = ssh.mkdir(path, parents=parents, mode=mode)

        if exit_code == 0:
            console.print(f"[green][OK] Directory created: {path}[/green]")
        else:
            console.print(f"[red][FAIL] Failed to create directory[/red]")
            if stderr:
                console.print(f"[red]{stderr}[/red]")


@cli.command()
@click.option('--host', '-h', required=True, help='Remote host IP or hostname')
@click.option('--username', '-u', required=True, help='SSH username')
@click.option('--password', '-p', help='SSH password (will prompt if not provided)')
@click.option('--port', default=22, help='SSH port (default: 22)')
@click.argument('script_file', type=click.Path(exists=True))
@click.option('--stop-on-error', is_flag=True, help='Stop execution if a command fails')
def script(host, username, password, port, script_file, stop_on_error):
    """Execute a script file with multiple commands

    The script file should contain one command per line.
    Lines starting with # are comments.

    Example:
        ssh-remote script -h 192.168.1.100 -u admin commands.txt
    """
    if not password:
        password = getpass.getpass(f"Password for {username}@{host}: ")

    # Read commands from file
    with open(script_file, 'r') as f:
        commands = [
            line.strip() for line in f
            if line.strip() and not line.strip().startswith('#')
        ]

    if not commands:
        console.print("[yellow]No commands found in script file[/yellow]")
        return

    console.print(f"[cyan]Executing {len(commands)} commands on {host}...[/cyan]\n")

    with SSHManager(host, username, password, port) as ssh:
        results = ssh.execute_commands(commands, stop_on_error=stop_on_error)

        # Display results
        table = Table(show_header=True, header_style="bold magenta")
        table.add_column("Command", style="cyan")
        table.add_column("Status", style="bold")
        table.add_column("Output")

        for result in results:
            status = "[green][OK][/green]" if result['success'] else "[red][FAIL][/red]"
            output = (result['stdout'] or result['stderr'])[:100]
            if len(output) == 100:
                output += "..."
            table.add_row(result['command'], status, output)

        console.print(table)


# Configuration management commands
@cli.group()
def config():
    """Manage saved SSH configurations"""
    pass


@config.command('add-host')
@click.argument('name')
@click.option('--host', '-h', required=True, help='Remote host IP or hostname')
@click.option('--username', '-u', required=True, help='SSH username')
@click.option('--password', '-p', help='SSH password (optional)')
@click.option('--port', default=22, help='SSH port (default: 22)')
def add_host(name, host, username, password, port):
    """Save a host configuration

    Example:
        ssh-remote config add-host myserver -h 192.168.1.100 -u admin
    """
    if not password:
        password = getpass.getpass("Password (optional, press Enter to skip): ") or None

    config_manager.add_host(name, host, username, password, port)
    console.print(f"[green][OK] Host '{name}' saved[/green]")


@config.command('list-hosts')
def list_hosts():
    """List all saved host configurations"""
    hosts = config_manager.list_hosts()

    if not hosts:
        console.print("[yellow]No saved hosts[/yellow]")
        return

    table = Table(title="Saved Hosts")
    table.add_column("Name", style="cyan")
    table.add_column("Host")
    table.add_column("Username")
    table.add_column("Port")

    for name, info in hosts.items():
        table.add_row(name, info['host'], info['username'], str(info.get('port', 22)))

    console.print(table)


@config.command('use')
@click.argument('name')
@click.argument('commands', nargs=-1)
def use(name, commands):
    """Connect to a saved host and optionally execute commands

    Examples:
        ssh-remote config use myserver
        ssh-remote config use myserver "ls -la" "whoami"
    """
    host_info = config_manager.get_host(name)

    if not host_info:
        console.print(f"[red]Host '{name}' not found[/red]")
        console.print("Use 'ssh-remote config list-hosts' to see saved hosts")
        sys.exit(1)

    password = host_info.get('password')
    if not password:
        password = getpass.getpass(f"Password for {host_info['username']}@{host_info['host']}: ")

    console.print(f"[cyan]Connecting to {name} ({host_info['host']})...[/cyan]")

    with SSHManager(
        host_info['host'],
        host_info['username'],
        password,
        host_info.get('port', 22)
    ) as ssh:
        if commands:
            for cmd in commands:
                console.print(f"\n[yellow]$ {cmd}[/yellow]")
                exit_code, stdout, stderr = ssh.execute_command(cmd)

                if stdout:
                    console.print(stdout, end='')
                if stderr:
                    console.print(f"[red]{stderr}[/red]", end='')

                status = "[green][OK][/green]" if exit_code == 0 else f"[red][FAIL] (exit: {exit_code})[/red]"
                console.print(status)
        else:
            # Open interactive shell
            console.print("[green]Connected![/green]")
            console.print("[dim]Type 'exit' or Ctrl+C to close[/dim]\n")

            try:
                shell_channel = ssh.get_shell()
                while True:
                    if shell_channel.recv_ready():
                        data = shell_channel.recv(4096).decode('utf-8', errors='ignore')
                        console.print(data, end='')

                    if select.select([sys.stdin], [], [], 0.1)[0]:
                        cmd = sys.stdin.readline()
                        shell_channel.send(cmd)

                    if shell_channel.exit_status_ready():
                        break
            except KeyboardInterrupt:
                console.print("\n[yellow]Closing connection...[/yellow]")


if __name__ == '__main__':
    cli()
