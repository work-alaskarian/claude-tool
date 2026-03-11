# SSH MCP Server - Troubleshooting Guide

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Quick Diagnosis](#quick-diagnosis)
2. [Common Issues](#common-issues)
3. [Connection Issues](#connection-issues)
4. [Authentication Issues](#authentication-issues)
5. [Command Execution Issues](#command-execution-issues)
6. [File Transfer Issues](#file-transfer-issues)
7. [MCP Server Issues](#mcp-server-issues)
8. [Configuration Issues](#configuration-issues)
9. [Performance Issues](#performance-issues)
10. [Getting Help](#getting-help)

---

## Quick Diagnosis

### Health Check Script

Run this quick diagnostic to identify issues:

```bash
#!/bin/bash
echo "=== SSH MCP Server Health Check ==="
echo ""

echo "1. Python Version:"
python --version
echo ""

echo "2. Dependencies Check:"
python -c "import paramiko; print('✓ paramiko:', paramiko.__version__)"
python -c "import yaml; print('✓ pyyaml')"
python -c "import mcp; print('✓ mcp')"
python -c "import pydantic; print('✓ pydantic')"
echo ""

echo "3. Configuration File:"
if [ -f ~/.ssh-remote/config.yaml ]; then
    echo "✓ Configuration exists: ~/.ssh-remote/config.yaml"
    ls -la ~/.ssh-remote/config.yaml
else
    echo "✗ Configuration not found"
fi
echo ""

echo "4. MCP Server Test:"
python test_mcp_stdio.py
echo ""

echo "5. Test Connection:"
echo "Attempt to connect to first configured host..."
python test_mcp_server.py 2>&1 | head -20
```

Save as `health_check.sh` and run:
```bash
bash health_check.sh
```

### Issue Categories

| Category | Symptoms | Quick Fix |
|----------|----------|-----------|
| **Connection** | Timeout, refused | Check network, firewall |
| **Authentication** | Password failed | Verify credentials |
| **Command** | Command not found | Check path, permissions |
| **File Transfer** | Permission denied | Check write permissions |
| **MCP Server** | Tools not available | Check Claude config |
| **Configuration** | Host not found | Add host to config |

---

## Common Issues

### Issue 1: "Connection Timeout"

**Symptoms:**
```
Error: Connection timeout to 192.168.1.100:22
```

**Diagnosis:**
```bash
# 1. Check if host is reachable
ping 192.168.1.100

# 2. Check if SSH port is open
telnet 192.168.1.100 22

# 3. Check firewall
sudo ufw status  # Linux
netsh advfirewall show allprofiles  # Windows
```

**Solutions:**

1. **Network connectivity:**
   ```bash
   # Check routing
   traceroute 192.168.1.100

   # Check DNS
   nslookup hostname

   # Try IP instead of hostname
   python ssh_cli.py exec -h 192.168.1.100 -u user "whoami"
   ```

2. **Firewall issues:**
   ```bash
   # Allow SSH on Linux
   sudo ufw allow ssh

   # Allow SSH on Windows
   netsh advfirewall firewall add rule name="SSH" dir=in action=allow protocol=TCP localport=22
   ```

3. **Increase timeout:**
   ```python
   # Modify ssh_manager.py
   ssh.connect(timeout=30)  # Increase from 10 to 30 seconds
   ```

### Issue 2: "Authentication Failed"

**Symptoms:**
```
Error: Authentication failed for user@192.168.1.100
```

**Diagnosis:**
```bash
# Test manual SSH connection
ssh user@192.168.1.100

# Check if password authentication is enabled
ssh -o PreferredAuthentications=password user@192.168.1.100
```

**Solutions:**

1. **Verify credentials:**
   ```bash
   # Check stored credentials
   python ssh_cli.py config list-hosts

   # Update password
   python ssh_cli.py config remove-host myhost
   python ssh_cli.py config add-host myhost -h host -u user -p password
   ```

2. **Check server SSH config:**
   ```bash
   # On remote server
   sudo grep PasswordAuthentication /etc/ssh/sshd_config
   # Should output: PasswordAuthentication yes
   ```

3. **Enable password auth on server:**
   ```bash
   # Edit /etc/ssh/sshd_config
   PasswordAuthentication yes

   # Restart SSH daemon
   sudo systemctl restart sshd
   ```

### Issue 3: "Command Not Found"

**Symptoms:**
```
Error: nvidia-smi: command not found
```

**Diagnosis:**
```bash
# Check if command exists
ssh user@host "which nvidia-smi"

# Check PATH
ssh user@host "echo \$PATH"

# Try full path
ssh user@host "/usr/bin/nvidia-smi"
```

**Solutions:**

1. **Install missing software:**
   ```bash
   # On remote server
   sudo apt install nvidia-driver-535  # Ubuntu/Debian
   sudo yum install nvidia-driver  # CentOS/RHEL
   ```

2. **Use full path:**
   ```python
   # In ssh_mcp_server.py
   exit_code, stdout, _ = ssh.execute_command("/usr/bin/nvidia-smi --query-gpu=...")
   ```

3. **Add to PATH:**
   ```bash
   # On remote server, edit ~/.bashrc
   export PATH="/usr/local/bin:$PATH"
   ```

### Issue 4: "Permission Denied"

**Symptoms:**
```
Error: Permission denied when uploading file
```

**Diagnosis:**
```bash
# Check remote directory permissions
ssh user@host "ls -la /remote/path"

# Check disk space
ssh user@host "df -h"

# Check write permission
ssh user@host "touch /remote/path/test.txt"
```

**Solutions:**

1. **Fix permissions:**
   ```bash
   # On remote server
   sudo chown user:group /remote/path
   sudo chmod 755 /remote/path
   ```

2. **Check disk space:**
   ```bash
   # On remote server
   df -h
   # Clean up if needed
   sudo apt clean
   ```

3. **Use different directory:**
   ```python
   # Upload to home directory instead
   result = ssh_upload_file(
       username="user",
       local_path="/local/file.txt",
       remote_path="~/file.txt"  # Use ~ for home directory
   )
   ```

---

## Connection Issues

### Problem: Intermittent Connection Drops

**Symptoms:**
- Connection works sometimes, fails other times
- Random timeouts during long operations

**Diagnosis:**
```bash
# Check network stability
ping -c 100 host

# Check SSH keepalive
ssh -o ServerAliveInterval=60 user@host "echo 'Connection stable'"
```

**Solutions:**

1. **Enable keepalive:**
   ```python
   # In ssh_manager.py
   ssh = paramiko.SSHClient()
   ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
   ssh.connect(
       hostname,
       username=username,
       password=password,
       port=port,
       timeout=timeout,
       keepalive_interval=30  # Add this
   )
   ```

2. **Use persistent connection:**
   ```bash
   # Use keep.py for long-running tasks
   python keep.py username
   ```

3. **Check network hardware:**
   - Replace network cable
   - Check router/switch logs
   - Update network drivers

### Problem: Slow Connection

**Symptoms:**
- Connection takes 10+ seconds
- Commands execute slowly

**Diagnosis:**
```bash
# Test connection speed
ping -c 10 host
traceroute host

# Check DNS resolution
time ssh user@host "echo 'test'"
```

**Solutions:**

1. **Use IP instead of hostname:**
   ```yaml
   hosts:
     myserver:
       host: 192.168.1.100  # Use IP, not hostname
       username: user
   ```

2. **Disable DNS lookup on server:**
   ```bash
   # On remote server, edit /etc/ssh/sshd_config
   UseDNS no

   # Restart SSH daemon
   sudo systemctl restart sshd
   ```

3. **Optimize ciphers:**
   ```bash
   # On remote server, edit /etc/ssh/sshd_config
   Ciphers aes256-gcm@openssh.com,chacha20-poly1305@openssh.com

   # Restart SSH daemon
   sudo systemctl restart sshd
   ```

---

## Authentication Issues

### Problem: Password Prompt Not Working

**Symptoms:**
- Tool doesn't prompt for password
- Gets "No password saved" error

**Diagnosis:**
```bash
# Check if password in config
cat ~/.ssh-remote/config.yaml | grep password
```

**Solutions:**

1. **Provide password explicitly:**
   ```python
   result = ssh_execute(
       username="user",
       command="whoami",
       host="192.168.1.100",
       password="your_password"  # Provide password
   )
   ```

2. **Add password to config:**
   ```bash
   python ssh_cli.py config remove-host myhost
   python ssh_cli.py config add-host myhost -h host -u user -p password
   ```

3. **Use SSH keys (future feature):**
   - Planned for future release
   - More secure than passwords

### Problem: Account Locked

**Symptoms:**
```
Error: Account locked for user@host
```

**Diagnosis:**
```bash
# On remote server
sudo passwd -S user
```

**Solutions:**

1. **Unlock account:**
   ```bash
   # On remote server
   sudo passwd -u user
   ```

2. **Check failed login attempts:**
   ```bash
   # On remote server
   sudo fail2ban-client status sshd
   ```

3. **Unban IP:**
   ```bash
   # On remote server
   sudo fail2ban-client set sshd unbanip YOUR_IP
   ```

---

## Command Execution Issues

### Problem: Command Hangs

**Symptoms:**
- Command never returns
- No output or error

**Diagnosis:**
```bash
# Test command manually
ssh user@host "your_command"

# Check if command needs input
ssh user@host "echo 'test' | your_command"
```

**Solutions:**

1. **Add timeout:**
   ```python
   # In ssh_manager.py
   stdin, stdout, stderr = client.exec_command(command, timeout=30)
   ```

2. **Use nohup for long commands:**
   ```bash
   ssh_execute(
       username="user",
       command="nohup long_command &"
   )
   ```

3. **Check if command requires TTY:**
   ```bash
   ssh user@host "your_command" < /dev/null
   ```

### Problem: Command Output Truncated

**Symptoms:**
- Only partial output returned
- Output cuts off mid-line

**Diagnosis:**
```bash
# Test output size
ssh user@host "your_command | wc -l"
```

**Solutions:**

1. **Increase buffer size:**
   ```python
   # In ssh_manager.py
   stdout = stdout.read().decode('utf-8', errors='ignore')
   ```

2. **Pipe to file:**
   ```bash
   ssh_execute(
       username="user",
       command="your_command > /tmp/output.txt"
   )
   # Then download the file
   ssh_download_file(
       username="user",
       remote_path="/tmp/output.txt",
       local_path="/local/output.txt"
   )
   ```

---

## File Transfer Issues

### Problem: File Upload Fails

**Symptoms:**
```
Error: File transfer failed
```

**Diagnosis:**
```bash
# Check local file exists
ls -la /local/file.txt

# Check remote directory permissions
ssh user@host "ls -la /remote/path"

# Check disk space
ssh user@host "df -h /remote/path"
```

**Solutions:**

1. **Check local file:**
   ```bash
   # Verify file exists and is readable
   cat /local/file.txt
   ```

2. **Fix remote permissions:**
   ```bash
   # On remote server
   sudo chmod 755 /remote/path
   sudo chown user:group /remote/path
   ```

3. **Check disk space:**
   ```bash
   # On remote server
   df -h
   # Clean up if needed
   ```

### Problem: File Download Corrupted

**Symptoms:**
- Downloaded file is corrupted
- File size doesn't match

**Diagnosis:**
```bash
# Check remote file size
ssh user@host "ls -l /remote/file.txt"

# Check local file size
ls -l /local/file.txt
```

**Solutions:**

1. **Verify file integrity:**
   ```bash
   # Generate checksums
   ssh user@host "md5sum /remote/file.txt"
   md5sum /local/file.txt
   ```

2. **Retry download:**
   ```python
   # Download again
   result = ssh_download_file(
       username="user",
       remote_path="/remote/file.txt",
       local_path="/local/file.txt"
   )
   ```

3. **Use rsync instead:**
   ```python
   result = ssh_rsync_sync(
       username="user",
       remote_path="/remote/file.txt",
       local_path="/local/file.txt",
       direction="pull"
   )
   ```

---

## MCP Server Issues

### Problem: Tools Not Available in Claude

**Symptoms:**
- SSH tools don't appear in Claude Desktop
- "Tool not found" errors

**Diagnosis:**
```bash
# Test MCP server
python test_mcp_stdio.py

# List tools
python test_mcp_list_tools.py

# Check Claude config
cat "%APPDATA%\Claude\claude_desktop_config.json"  # Windows
cat ~/Library/Application\ Support/Claude/claude_desktop_config.json  # macOS
```

**Solutions:**

1. **Verify MCP server path:**
   - Path must be absolute
   - Use forward slashes or escaped backslashes
   - Path must exist

2. **Restart Claude Desktop:**
   - Fully quit the application
   - Restart Claude Desktop
   - Check tools appear

3. **Re-run setup:**
   ```bash
   python setup_claude.py
   ```

### Problem: MCP Server Crashes

**Symptoms:**
- Claude Desktop shows "server disconnected"
- Tools stop working

**Diagnosis:**
```bash
# Check MCP server logs
# Windows: %APPDATA%\Claude\logs\
# macOS: ~/Library/Logs/Claude/

# Test server directly
python ssh_mcp_server.py < test_input.json
```

**Solutions:**

1. **Check Python installation:**
   ```bash
   python --version
   # Should be 3.8 or higher
   ```

2. **Reinstall dependencies:**
   ```bash
   pip install --upgrade -r requirements.txt
   ```

3. **Check for errors:**
   ```bash
   python -c "import ssh_mcp_server"
   # Should have no errors
   ```

---

## Configuration Issues

### Problem: Host Not Found

**Symptoms:**
```
Error: No host found for username 'user'
```

**Diagnosis:**
```bash
# List configured hosts
python ssh_cli.py config list-hosts

# Check config file
cat ~/.ssh-remote/config.yaml
```

**Solutions:**

1. **Add host:**
   ```bash
   python ssh_cli.py config add-host myhost -h 192.168.1.100 -u user
   ```

2. **Provide host explicitly:**
   ```python
   result = ssh_execute(
       username="user",
       command="whoami",
       host="192.168.1.100"  # Provide host
   )
   ```

3. **Check YAML syntax:**
   ```bash
   python -c "import yaml; yaml.safe_load(open('~/.ssh-remote/config.yaml'))"
   ```

### Problem: Configuration File Corrupted

**Symptoms:**
```
Error: Invalid YAML in configuration file
```

**Diagnosis:**
```bash
# Validate YAML
python -c "import yaml; yaml.safe_load(open('~/.ssh-remote/config.yaml'))"
```

**Solutions:**

1. **Restore from backup:**
   ```bash
   cp ~/.ssh-remote/config.yaml.backup ~/.ssh-remote/config.yaml
   ```

2. **Recreate configuration:**
   ```bash
   rm ~/.ssh-remote/config.yaml
   python ssh_cli.py config add-host myhost -h host -u user
   ```

3. **Fix YAML syntax:**
   - Use spaces, not tabs
   - Check colons after keys
   - Match brackets and quotes

---

## Performance Issues

### Problem: Slow File Transfers

**Symptoms:**
- Large files take very long
- Transfer speed < 1 MB/s

**Diagnosis:**
```bash
# Test network speed
ping -c 10 host
iperf3 -c host  # if available

# Check disk I/O
ssh user@host "iostat -x 1"
```

**Solutions:**

1. **Use rsync instead of SFTP:**
   ```python
   result = ssh_rsync_sync(
       username="user",
       local_path="/local/large_file",
       remote_path="/remote/large_file",
       direction="push"
   )
   ```

2. **Compress before transfer:**
   ```bash
   ssh_execute(
       username="user",
       command="tar czf - /remote/path | tar xzf - -C /local/path"
   )
   ```

3. **Check network bottleneck:**
   - Switch to wired connection
   - Use 5GHz WiFi instead of 2.4GHz
   - Close other network applications

### Problem: High Memory Usage

**Symptoms:**
- Python process uses lots of memory
- System slows down during transfers

**Diagnosis:**
```bash
# Check memory usage
ps aux | grep python
top -p $(pgrep -f ssh_mcp_server)
```

**Solutions:**

1. **Transfer files in chunks:**
   ```python
   # Future enhancement
   CHUNK_SIZE = 1024 * 1024  # 1 MB chunks
   ```

2. **Close connections when done:**
   ```python
   ssh = get_ssh_connection(username, host, password)
   try:
       result = ssh.execute_command(command)
   finally:
       ssh.close()  # Always close
   ```

3. **Use streaming for large files:**
   ```python
   # Future enhancement
   with open('/local/large_file', 'rb') as f:
       sftp.putfo(f, '/remote/large_file')
   ```

---

## Getting Help

### Diagnostic Information Collection

When reporting issues, collect this information:

```bash
#!/bin/bash
echo "=== SSH MCP Server Diagnostic Information ==="
echo ""

echo "1. System Information:"
uname -a
echo ""

echo "2. Python Version:"
python --version
echo ""

echo "3. Dependencies:"
pip list | grep -E "paramiko|mcp|pydantic|yaml|click|rich"
echo ""

echo "4. Configuration:"
cat ~/.ssh-remote/config.yaml
echo ""

echo "5. Test Results:"
python test_mcp_stdio.py 2>&1
echo ""

echo "6. Connection Test:"
python test_mcp_server.py 2>&1 | head -50
echo ""

echo "7. Logs:"
# Claude Desktop logs location varies by platform
# Windows: %APPDATA%\Claude\logs\
# macOS: ~/Library/Logs/Claude/
```

### Issue Reporting Template

```markdown
## Issue Description
[Brief description of the problem]

## Steps to Reproduce
1. Step 1
2. Step 2
3. Step 3

## Expected Behavior
[What should happen]

## Actual Behavior
[What actually happens]

## Environment
- OS: [e.g., Windows 11, Ubuntu 22.04]
- Python Version: [e.g., 3.11.0]
- SSH MCP Server Version: [e.g., 1.0]

## Error Messages
```
[Paste error messages here]
```

## Diagnostic Information
```
[Paste output of diagnostic script here]
```

## Additional Context
[Any other relevant information]
```

### Resources

1. **Documentation:**
   - [README.md](README.md)
   - [ARCHITECTURE.md](ARCHITECTURE.md)
   - [CONFIGURATION.md](CONFIGURATION.md)
   - [SECURITY.md](SECURITY.md)

2. **Test Suite:**
   ```bash
   python test_mcp_server.py
   python test_mcp_stdio.py
   python test_file_transfer.py
   ```

3. **Community:**
   - GitHub Issues
   - Documentation Wiki
   - Community Forum

---

## Conclusion

Most issues can be resolved by:

1. **Running diagnostics** to identify the problem
2. **Checking configuration** for errors
3. **Testing manually** to isolate the issue
4. **Following solutions** in this guide

If issues persist:
1. Collect diagnostic information
2. Check documentation
3. Search existing issues
4. Create new issue with template

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
