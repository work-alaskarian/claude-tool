# Deployment Guide for SSH MCP Server

This guide covers deployment options for the SSH MCP Server.

## Table of Contents

1. [Local Development Setup](#local-development-setup)
2. [PyPI Package Installation](#pypi-package-installation)
3. [Docker Deployment](#docker-deployment)
4. [Production Considerations](#production-considerations)
5. [Security Best Practices](#security-best-practices)

## Local Development Setup

### Prerequisites

- Python 3.10 or higher
- Git
- Virtual environment tool (venv or conda)

### Installation Steps

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/claude-tool.git
   cd claude-tool
   ```

2. **Run the setup script:**

   On Linux/Mac:
   ```bash
   chmod +x setup.sh
   ./setup.sh
   ```

   On Windows:
   ```cmd
   setup.bat
   ```

3. **Activate the virtual environment:**

   On Linux/Mac:
   ```bash
   source venv/bin/activate
   ```

   On Windows:
   ```cmd
   venv\Scripts\activate.bat
   ```

4. **Verify installation:**
   ```bash
   python ssh-remote-tool/test_mcp_server.py
   ```

## PyPI Package Installation

Once the package is published to PyPI:

### Installation

```bash
pip install ssh-mcp-server
```

### Usage

The package will install two console commands:

1. **ssh-mcp-server** - Run the MCP server directly
2. **ssh-remote** - Run the CLI tool

### MCP Server Configuration

Add to your Claude Desktop config (`%APPDATA%\Claude\claude_desktop_config.json` on Windows, `~/Library/Application Support/Claude/claude_desktop_config.json` on Mac):

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "ssh-mcp-server"
    }
  }
}
```

Or for Claude CLI, add to your claude config file:

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "ssh-mcp-server"
    }
  }
}
```

### CLI Usage

```bash
# Execute command on remote server
ssh-remote exec -h 192.168.1.100 -u username "ls -la"

# Open interactive shell
ssh-remote shell -h 192.168.1.100 -u username

# Create directory
ssh-remote mkdir -h 192.168.1.100 -u username /path/to/dir
```

## Docker Deployment

### Dockerfile

Create a `Dockerfile` in the project root:

```dockerfile
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    openssh-client \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY ssh-remote-tool/ /app/
COPY requirements.txt /app/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Create config directory
RUN mkdir -p /root/.ssh-remote

# Set entrypoint
ENTRYPOINT ["python", "ssh_mcp_server.py"]
```

### Building the Docker Image

```bash
docker build -t ssh-mcp-server:latest .
```

### Running the Docker Container

```bash
docker run -it \
  -v ~/.ssh-remote:/root/.ssh-remote \
  ssh-mcp-server:latest
```

### Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  ssh-mcp-server:
    build: .
    volumes:
      - ~/.ssh-remote:/root/.ssh-remote
    restart: unless-stopped
    environment:
      - PYTHONUNBUFFERED=1
```

Run with:
```bash
docker-compose up -d
```

## Production Considerations

### Environment Variables

Create a `.env` file in the project root:

```env
# SSH Configuration
SSH_CONFIG_PATH=/root/.ssh-remote/config.yaml
SSH_TIMEOUT=30

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/ssh-mcp-server.log

# Security
ENABLE_KEY_AUTH=false
CONFIG_ENCRYPTION=false
```

### Logging

Configure logging in your MCP server integration:

```python
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('/var/log/ssh-mcp-server.log'),
        logging.StreamHandler()
    ]
)
```

### Systemd Service (Linux)

Create `/etc/systemd/system/ssh-mcp-server.service`:

```ini
[Unit]
Description=SSH MCP Server
After=network.target

[Service]
Type=simple
User=youruser
WorkingDirectory=/opt/ssh-mcp-server
Environment="PATH=/opt/ssh-mcp-server/venv/bin"
ExecStart=/opt/ssh-mcp-server/venv/bin/python ssh_mcp_server.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable ssh-mcp-server
sudo systemctl start ssh-mcp-server
sudo systemctl status ssh-mcp-server
```

### Windows Service

Use NSSM (Non-Sucking Service Manager):

```cmd
nssm install SSHMcpServer "C:\path\to\venv\python.exe" "C:\path\to\ssh_mcp_server.py"
nssm set SSHMcpServer AppDirectory "C:\path\to\project"
nssm set SSHMcpServer DisplayName "SSH MCP Server"
nssm set SSHMcpServer Description "MCP Server for SSH operations"
nssm start SSHMcpServer
```

## Security Best Practices

### 1. SSH Key Authentication

Prefer SSH keys over passwords:

```yaml
hosts:
  myserver:
    host: 192.168.0.199
    username: user
    ssh_key_path: ~/.ssh/id_rsa
    port: 22
```

### 2. Configuration Encryption

For production, consider encrypting the config file:

```python
from cryptography.fernet import Fernet

# Encrypt config
key = Fernet.generate_key()
cipher = Fernet(key)
encrypted_config = cipher.encrypt(config_data.encode())

# Decrypt config
decrypted_config = cipher.decrypt(encrypted_config).decode()
```

### 3. Access Control

Limit who can access the MCP server:

- Use firewall rules to restrict access
- Implement authentication tokens
- Log all access attempts
- Regular security audits

### 4. Secrets Management

Use a proper secrets manager:

- HashiCorp Vault
- AWS Secrets Manager
- Azure Key Vault
- Environment variables with proper permissions

### 5. Regular Updates

Keep dependencies updated:

```bash
pip list --outdated
pip install --upgrade package-name
```

### 6. Backup Configuration

Regular backups of `~/.ssh-remote/config.yaml`:

```bash
# Linux/Mac
crontab -e
# Add: 0 2 * * * cp ~/.ssh-remote/config.yaml ~/.ssh-remote/config.yaml.backup

# Windows (Task Scheduler)
schtasks /create /sc daily /tn "SSH Config Backup" /tr "copy %USERPROFILE%\.ssh-remote\config.yaml %USERPROFILE%\.ssh-remote\config.yaml.backup" /st 02:00
```

## Monitoring and Maintenance

### Health Checks

```bash
# Check if MCP server is running
pgrep -f ssh_mcp_server.py

# Test connection
python -c "from ssh_manager import SSHManager; print('SSH manager OK')"
```

### Log Rotation

Configure logrotate for Linux:

```bash
# /etc/logrotate.d/ssh-mcp-server
/var/log/ssh-mcp-server.log {
    daily
    rotate 7
    compress
    missingok
    notifempty
    create 644 root root
}
```

### Performance Monitoring

Monitor:
- Connection times
- Command execution duration
- Error rates
- Resource usage

## Troubleshooting

### Connection Issues

```bash
# Test SSH connection manually
ssh -v user@host

# Check firewall
sudo ufw status
```

### Permission Issues

```bash
# Fix config file permissions
chmod 600 ~/.ssh-remote/config.yaml
```

### MCP Server Not Starting

```bash
# Check logs
tail -f /var/log/ssh-mcp-server.log

# Test import
python -c "import ssh_mcp_server; print('OK')"
```

## Support

For issues and questions:
- GitHub Issues: https://github.com/yourusername/claude-tool/issues
- Documentation: https://github.com/yourusername/claude-tool/wiki
