# SSH MCP Server - Configuration Guide

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [Initial Setup](#initial-setup)
3. [SSH Connection Configuration](#ssh-connection-configuration)
4. [Credential Management](#credential-management)
5. [MCP Server Configuration](#mcp-server-configuration)
6. [Advanced Configuration](#advanced-configuration)
7. [Configuration Examples](#configuration-examples)
8. [Troubleshooting Configuration](#troubleshooting-configuration)

---

## Overview

The SSH MCP Server uses a YAML-based configuration system stored in `~/.ssh-remote/config.yaml`. This configuration stores host credentials, connection parameters, and saved scripts for reuse across all interfaces (CLI tools, MCP server, programmatic API).

### Configuration File Location

**Default Location:** `~/.ssh-remote/config.yaml`

**Platform-specific paths:**
- **Linux/macOS:** `/home/username/.ssh-remote/config.yaml` or `/Users/username/.ssh-remote/config.yaml`
- **Windows:** `C:\Users\Username\.ssh-remote\config.yaml`

The configuration directory and file are automatically created on first use.

---

## Initial Setup

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Create Configuration (Automatic)

Configuration is automatically created when you:
1. Add your first host using the CLI
2. Run any SSH tool that requires credentials

### Step 3: Verify Configuration

```bash
# List all configured hosts
python ssh_cli.py config list-hosts
```

---

## SSH Connection Configuration

### Adding Hosts

#### Using CLI (Recommended)

```bash
# Basic host addition (will prompt for password)
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u myuser

# With password (not recommended - see Security section)
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u myuser -p mypassword

# With custom port
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u myuser --port 2222

# With all parameters
python ssh_cli.py config add-host production \
  -h prod.example.com \
  -u deploy \
  -p secret \
  --port 2222
```

#### Manual Configuration

Edit `~/.ssh-remote/config.yaml`:

```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    password: mypassword  # Optional
    port: 22              # Optional, defaults to 22
```

### Host Configuration Parameters

| Parameter | Type | Required | Description | Default |
|-----------|------|----------|-------------|---------|
| `host` | string | Yes | IP address or hostname of remote server | - |
| `username` | string | Yes | SSH username for authentication | - |
| `password` | string | No | SSH password (will prompt if omitted) | Prompted |
| `port` | integer | No | SSH port number | 22 |

### Listing Hosts

```bash
# List all configured hosts
python ssh_cli.py config list-hosts

# Output example:
# Configured hosts:
#   myserver: 192.168.1.100:22 (myuser)
#   production: prod.example.com:2222 (deploy)
```

### Removing Hosts

```bash
# Remove a host configuration
python ssh_cli.py config remove-host myserver

# Confirm removal when prompted
```

### Updating Host Configuration

Currently, there's no direct update command. To modify a host:

1. Remove the existing host:
   ```bash
   python ssh_cli.py config remove-host myserver
   ```

2. Add it again with updated parameters:
   ```bash
   python ssh_cli.py config add-host myserver -h new-ip -u newuser
   ```

Or edit `~/.ssh-remote/config.yaml` manually.

---

## Credential Management

### Current Method: Plain Text Storage

**How it works:**
- Passwords are stored in plain text in `~/.ssh-remote/config.yaml`
- The file is readable by the user only (if permissions are set correctly)
- Convenient for development and testing

**Security implications:**
- **Risk:** Anyone with access to your home directory can read passwords
- **Mitigation:** Set restrictive file permissions (see below)
- **Recommendation:** Use this method only for development/non-production servers

### Setting File Permissions

**Linux/macOS:**
```bash
# Restrict config directory to owner only
chmod 700 ~/.ssh-remote/

# Restrict config file to owner only
chmod 600 ~/.ssh-remote/config.yaml
```

**Windows:**
```bash
# Using icacls to restrict access
icacls "%USERPROFILE%\.ssh-remote\config.yaml" /inheritance:r
icacls "%USERPROFILE%\.ssh-remote\config.yaml" /grant:r "%USERNAME%:F"
```

### Environment Variables (Alternative)

Instead of storing passwords in the config file, use environment variables:

1. **Set environment variable:**
   ```bash
   # Linux/macOS
   export SSH_REMOTE_PASSWORD="your_password"

   # Windows (Command Prompt)
   set SSH_REMOTE_PASSWORD=your_password

   # Windows (PowerShell)
   $env:SSH_REMOTE_PASSWORD="your_password"
   ```

2. **Use in configuration:**
   ```yaml
   hosts:
     myserver:
       host: 192.168.1.100
       username: myuser
       password: ${SSH_REMOTE_PASSWORD}
       port: 22
   ```

3. **Load in application:**
   The application will need to expand environment variables (future enhancement).

### Prompt for Password (Recommended)

For better security, omit the password from configuration:

```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    port: 22
  # No password field - will prompt when needed
```

The tool will prompt for password when connecting:
```
Password for myuser@192.168.1.100: ********
```

### Future: SSH Key Authentication

SSH key authentication is planned for a future release. This will provide:
- **Better security:** No password storage required
- **Convenience:** Automatic authentication without password prompts
- **Industry standard:** Most secure SSH authentication method

---

## MCP Server Configuration

### Claude Desktop Configuration

**Configuration File Location:**
- **Windows:** `%APPDATA%\Claude\claude_desktop_config.json`
- **macOS:** `~/Library/Application Support/Claude/claude_desktop_config.json`

**Configuration Format:**
```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python",
      "args": [
        "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool\\ssh_mcp_server.py"
      ]
    }
  }
}
```

### Automatic Setup

**Use the setup script:**
```bash
python setup_claude.py
```

This script:
1. Detects the correct configuration file location
2. Backs up existing configuration
3. Adds the SSH MCP server configuration
4. Validates the configuration

**Restart Claude Desktop after running the setup script.**

### Manual Setup

1. **Open Claude Desktop configuration file:**
   - Windows: `%APPDATA%\Claude\claude_desktop_config.json`
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

2. **Add SSH MCP server configuration:**
   ```json
   {
     "mcpServers": {
       "ssh-remote": {
         "command": "python",
         "args": [
           "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool\\ssh_mcp_server.py"
         ]
       }
     }
   }
   ```

3. **Save the file**

4. **Restart Claude Desktop**

### Claude CLI Configuration

The Claude CLI uses the same configuration file as Claude Desktop. No additional configuration is required beyond the Desktop setup.

### Verifying MCP Configuration

**Test the MCP server:**
```bash
python test_mcp_stdio.py
```

**List available tools:**
```bash
python test_mcp_list_tools.py
```

**Expected output:**
```
Available tools:
- ssh_execute: Execute commands on remote server
- ssh_gpu_status: Get GPU information
- ssh_system_info: Get system information
- ssh_mkdir: Create directories
- ssh_list_files: List files
- ssh_upload_file: Upload file from local to remote
- ssh_download_file: Download file from remote to local
- ssh_rsync_sync: Sync directories using rsync
```

---

## Advanced Configuration

### Script Storage

Save command sequences for reuse:

#### Using CLI

```bash
# Add a script
python ssh_cli.py config add-script deploy \
  "git pull origin main" \
  "npm install" \
  "npm run build" \
  "systemctl restart myapp"

# List scripts
python ssh_cli.py config list-scripts

# Remove a script
python ssh_cli.py config remove-script deploy
```

#### Manual Configuration

Edit `~/.ssh-remote/config.yaml`:

```yaml
scripts:
  deploy:
    - git pull origin main
    - npm install
    - npm run build
    - systemctl restart myapp

  setup:
    - apt update
    - apt install -y python3 python3-pip
    - mkdir -p /opt/myapp
```

#### Using Scripts

```bash
# Execute a script
python ssh_cli.py script -h myserver -u myuser deploy

# Execute with stop-on-error
python ssh_cli.py script -h myserver -u myuser deploy --stop-on-error
```

### Multiple Environments

Configure different environments (dev, staging, production):

```yaml
hosts:
  dev:
    host: 192.168.1.100
    username: developer
    port: 22

  staging:
    host: staging.example.com
    username: deploy
    port: 2222

  production:
    host: prod.example.com
    username: deploy
    port: 2222

scripts:
  deploy-staging:
    - cd /var/www/myapp
    - git pull origin staging
    - npm install
    - npm run build
    - systemctl restart myapp-staging

  deploy-production:
    - cd /var/www/myapp
    - git pull origin main
    - npm install
    - npm run build
    - systemctl restart myapp
```

### Custom SSH Options

While the current configuration is basic, future versions may support custom SSH options:

**Planned options:**
- SSH key path
- Connection timeout
- Keep-alive intervals
- Custom SSH config file
- Proxy/jump host configuration

---

## Configuration Examples

### Example 1: Development Server

```yaml
hosts:
  devbox:
    host: 192.168.1.100
    username: devuser
    password: devpass123
    port: 22

scripts:
  test:
    - cd /project
    - pytest tests/
    - coverage report
```

### Example 2: Production Deployment

```yaml
hosts:
  prod-web:
    host: prod-web.example.com
    username: deploy
    port: 2222

  prod-db:
    host: prod-db.example.com
    username: dbadmin
    port: 22

scripts:
  deploy-web:
    - cd /var/www/myapp
    - git pull origin main
    - npm install --production
    - npm run build
    - systemctl reload apache2

  backup-db:
    - pg_dump mydb > /backups/mydb-$(date +%Y%m%d).sql
    - find /backups -name "*.sql" -mtime +7 -delete
```

### Example 3: GPU Training Server

```yaml
hosts:
  gpu-server:
    host: gpu-training.local
    username: researcher
    port: 22

scripts:
  start-training:
    - cd /projects/training
    - conda activate training-env
    - python train.py --epochs 100 --batch-size 32
    - conda deactivate

  check-gpu:
    - nvidia-smi
    - gpustat -cp
```

### Example 4: Multi-Server Monitoring

```yaml
hosts:
  server1:
    host: 192.168.1.101
    username: admin
    port: 22

  server2:
    host: 192.168.1.102
    username: admin
    port: 22

  server3:
    host: 192.168.1.103
    username: admin
    port: 22

scripts:
  health-check:
    - free -h
    - df -h
    - uptime
    - systemctl status nginx
```

---

## Troubleshooting Configuration

### Configuration File Not Found

**Symptom:**
```
Error: Configuration file not found at ~/.ssh-remote/config.yaml
```

**Solution:**
```bash
# Create configuration directory
mkdir -p ~/.ssh-remote

# Create empty configuration file
touch ~/.ssh-remote/config.yaml

# Add a host to populate it
python ssh_cli.py config add-host test -h localhost -u $USER
```

### Permission Denied

**Symptom:**
```
Error: Permission denied when reading configuration file
```

**Solution:**
```bash
# Fix file permissions
chmod 600 ~/.ssh-remote/config.yaml
chmod 700 ~/.ssh-remote/
```

### Invalid YAML Syntax

**Symptom:**
```
Error: Invalid YAML in configuration file
```

**Solution:**
1. Validate YAML syntax:
   ```bash
   python -c "import yaml; yaml.safe_load(open('~/.ssh-remote/config.yaml'))"
   ```

2. Common YAML errors:
   - Incorrect indentation (use spaces, not tabs)
   - Missing colons after keys
   - Unquoted special characters
   - Mismatched brackets/quotes

### Host Not Found

**Symptom:**
```
Error: No host found for username 'myuser'
```

**Solution:**
```bash
# List configured hosts
python ssh_cli.py config list-hosts

# If missing, add the host
python ssh_cli.py config add-host myserver -h 192.168.1.100 -u myuser

# Or provide host and password explicitly in tool calls
```

### MCP Server Not Detected

**Symptom:**
SSH tools don't appear in Claude Desktop

**Solution:**
1. **Verify configuration:**
   ```bash
   python test_mcp_stdio.py
   ```

2. **Check Claude Desktop config:**
   - Windows: `%APPDATA%\Claude\claude_desktop_config.json`
   - macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`

3. **Restart Claude Desktop:**
   - Fully quit and restart the application

4. **Check MCP server path:**
   Ensure the path to `ssh_mcp_server.py` is correct and absolute

5. **Check Python installation:**
   ```bash
   python --version
   which python  # Linux/macOS
   where python  # Windows
   ```

### Password Authentication Fails

**Symptom:**
```
Error: Authentication failed for user@host
```

**Solution:**
1. **Verify credentials:**
   ```bash
   # Test manual SSH connection
   ssh user@host
   ```

2. **Check password in config:**
   ```bash
   # Update password for host
   python ssh_cli.py config remove-host myhost
   python ssh_cli.py config add-host myhost -h host -u user -p password
   ```

3. **Check server SSH config:**
   ```bash
   # On remote server, ensure password auth is enabled
   sudo grep PasswordAuthentication /etc/ssh/sshd_config
   # Should output: PasswordAuthentication yes
   ```

---

## Best Practices

### Security

1. **Restrict file permissions:**
   ```bash
   chmod 700 ~/.ssh-remote/
   chmod 600 ~/.ssh-remote/config.yaml
   ```

2. **Don't commit to version control:**
   Add to `.gitignore`:
   ```
   .ssh-remote/
   ```

3. **Use environment variables for sensitive data:**
   ```yaml
   hosts:
     production:
       host: prod.example.com
       username: deploy
       password: ${PROD_SSH_PASSWORD}
   ```

4. **Use SSH keys when possible** (future feature)

### Organization

1. **Group related hosts:**
   Use naming conventions like `prod-web`, `prod-db`, `dev-api`

2. **Document host purposes:**
   Add comments in YAML (future enhancement)

3. **Use scripts for common operations:**
   Save frequently used command sequences

### Maintenance

1. **Regularly review hosts:**
   ```bash
   python ssh_cli.py config list-hosts
   ```

2. **Remove unused hosts:**
   ```bash
   python ssh_cli.py config remove-host old-server
   ```

3. **Update passwords regularly:**
   Rotate credentials and update configuration

4. **Backup configuration:**
   ```bash
   cp ~/.ssh-remote/config.yaml ~/.ssh-remote/config.yaml.backup
   ```

---

## Conclusion

Proper configuration is essential for secure and efficient use of the SSH MCP Server. Follow the guidelines in this document to:

- Set up initial configuration
- Manage credentials securely
- Configure Claude Desktop/CLI integration
- Troubleshoot common issues

For more information, see:
- [Main README](README.md)
- [Architecture Overview](ARCHITECTURE.md)
- [API Reference](README.md#api-reference)

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
