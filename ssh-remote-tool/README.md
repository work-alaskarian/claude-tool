# SSH Remote Tool

A powerful Python CLI tool for managing remote SSH connections and executing commands on multiple servers.

## 🎉 MCP Tools for Claude CLI - Ready to Test!

**The SSH MCP server is now configured for Claude CLI!**

**IMPORTANT:** You must test in a **NEW Claude CLI session** (not this one).

📖 **See:** [`TEST_IN_NEW_SESSION.md`](TEST_IN_NEW_SESSION.md) for step-by-step verification instructions.

**Quick Test:**
1. Open a NEW terminal
2. Run: `cd "C:\Users\ASK 1\Documents\yousef\claude-tool" && claude`
3. Ask: "What tools do you have available?"
4. You should see: `ssh_execute`, `ssh_gpu_status`, `ssh_system_info`, `ssh_mkdir`, `ssh_list_files`, `ssh_upload_file`, `ssh_download_file`

## Features

- 🚀 **Interactive SSH Sessions** - Open full interactive shells on remote hosts
- 📦 **Batch Command Execution** - Run multiple commands in sequence
- 📁 **Remote File Operations** - Create directories, check file existence, upload/download files
- 💾 **Save Configurations** - Store host credentials for quick access
- 📜 **Script Files** - Execute commands from text files
- 🎨 **Beautiful CLI** - Rich terminal output with colors and tables
- 🔄 **File Transfer** - Upload files from local PC to remote server and download files back

## Installation

1. Navigate to the project directory:
```bash
cd ssh-remote-tool
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Make the CLI executable (Linux/Mac):
```bash
chmod +x ssh_cli.py
```

## Quick Start

### 1. Execute Commands on Remote Host

```bash
# Single command
python ssh_cli.py exec -h 192.168.1.100 -u admin "ls -la"

# Multiple commands
python ssh_cli.py exec -h 192.168.1.100 -u admin "whoami" "pwd" "df -h"

# With custom port
python ssh_cli.py exec -h example.com -u user -p 2222 "uname -a"

# Password will be prompted if not provided with -p
```

### 2. Open Interactive Shell

```bash
python ssh_cli.py shell -h 192.168.1.100 -u admin
```

This opens a full interactive shell where you can type commands directly.

### 3. Create Remote Directory

```bash
# Basic directory creation
python ssh_cli.py mkdir -h 192.168.1.100 -u admin /tmp/newdir

# Create with parent directories
python ssh_cli.py mkdir -h 192.168.1.100 -u admin /opt/app/data -p

# With custom permissions
python ssh_cli.py mkdir -h 192.168.1.100 -u admin /opt/app -m 750
```

### 4. Execute Script Files

Create a file `commands.txt`:
```bash
# Update system
sudo apt update

# Install packages
sudo apt install -y python3 python3-pip

# Create working directory
mkdir -p /opt/myapp

# Clone repository
git clone https://github.com/user/repo.git /opt/myapp

# Install requirements
pip3 install -r /opt/myapp/requirements.txt
```

Run the script:
```bash
python ssh_cli.py script -h 192.168.1.100 -u admin commands.txt
```

Stop on first error:
```bash
python ssh_cli.py script -h 192.168.1.100 -u admin commands.txt --stop-on-error
```

### 5. Save Host Configurations

Save a host for quick access:
```bash
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u admin
```

List saved hosts:
```bash
python ssh_cli.py config list-hosts
```

Connect to saved host:
```bash
# Interactive shell
python ssh_cli.py config use myserver

# Execute commands
python ssh_cli.py config use myserver "ls -la" "whoami"
```

## Configuration Files

Host configurations are saved in: `~/.ssh-remote/config.yaml`

Example structure:
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: admin
    password: secret  # Optional
    port: 22
  production:
    host: prod.example.com
    username: deploy
    port: 2222
scripts:
  setup:
    - apt update
    - apt install -y python3
```

## Use Cases

### 1. Server Initial Setup

```bash
# Create setup script
cat > setup.sh << 'EOF'
#!/bin/bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install essentials
sudo apt install -y curl git vim htop

# Setup firewall
sudo ufw allow OpenSSH
sudo ufw enable

# Create user
sudo useradd -m -s /bin/bash deploy
EOF

# Execute on remote server
python ssh_cli.py script -h new-server.com -u root setup.txt
```

### 2. Deploy Applications

```bash
# deploy.txt
cd /var/www/myapp
git pull origin main
npm install
npm run build
sudo systemctl restart myapp

python ssh_cli.py script -h production.com -u deploy deploy.txt
```

### 3. System Monitoring

```bash
python ssh_cli.py exec -h server1.example.com -u admin \
  "free -h" \
  "df -h" \
  "uptime" \
  "ps aux | grep python"
```

### 4. Bulk Operations on Multiple Servers

```bash
# Create a wrapper script
for server in server1 server2 server3; do
  python ssh_cli.py exec -h $server.example.com -u admin \
    "sudo apt update && sudo apt upgrade -y"
done
```

### 5. Configuration Management

```bash
# Configure web server
cat > nginx-setup.txt << 'EOF'
# Install Nginx
sudo apt install -y nginx

# Create config directory
sudo mkdir -p /etc/nginx/sites-available

# Copy custom config
sudo cp ~/myapp.conf /etc/nginx/sites-available/

# Enable site
sudo ln -s /etc/nginx/sites-available/myapp.conf /etc/nginx/sites-enabled/

# Test and restart
sudo nginx -t
sudo systemctl restart nginx
EOF

python ssh_cli.py script -h web.example.com -u admin nginx-setup.txt
```

## Security Best Practices

1. **Use SSH Keys Instead of Passwords** (future enhancement)
2. **Don't Save Passwords** - Let the tool prompt you
3. **Use Separate User Accounts** - Don't use root for daily operations
4. **Limit Sudo Access** - Only allow specific commands
5. **Monitor Logs** - Check `/var/log/auth.log` for SSH access

## Troubleshooting

### Connection Timeout
```
Error: Connection timeout to 192.168.1.100:22
```
- Check if the host is reachable: `ping 192.168.1.100`
- Verify SSH port is open: `telnet 192.168.1.100 22`
- Check firewall settings

### Authentication Failed
```
Error: Authentication failed for admin@192.168.1.100
```
- Verify username and password
- Check if account is locked
- Ensure password authentication is enabled on server

### Command Timeout
```
Error: Command timeout after 30 seconds
```
- Some commands take longer to complete
- Consider breaking long-running commands into smaller steps

## Advanced Usage

### Programmatic Use

```python
from ssh_manager import SSHManager

# Using context manager (auto-connect and disconnect)
with SSHManager('192.168.1.100', 'admin', 'password') as ssh:
    # Create directory
    ssh.mkdir('/opt/myapp')

    # Execute commands
    exit_code, stdout, stderr = ssh.execute_command('ls -la')
    print(stdout)

    # Execute multiple commands
    results = ssh.execute_commands([
        'cd /opt/myapp',
        'git pull',
        'npm install',
        'systemctl restart myapp'
    ])
```

## Future Enhancements

- [ ] SSH key authentication
- [ ] SFTP file upload/download
- [ ] Multi-host parallel execution
- [ ] Command output logging
- [ ] Configuration file encryption
- [ ] Interactive file editor
- [ ] Port forwarding/tunneling

## License

MIT License - Feel free to use and modify as needed.

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.
