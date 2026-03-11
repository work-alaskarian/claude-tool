# SSH MCP Server - Security Best Practices

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [Overview](#overview)
2. [Credential Management](#credential-management)
3. [Host Verification](#host-verification)
4. [Network Security](#network-security)
5. [Application Security](#application-security)
6. [Audit and Logging](#audit-and-logging)
7. [Secure Deployment](#secure-deployment)
8. [Security Checklist](#security-checklist)

---

## Overview

The SSH MCP Server provides remote SSH functionality to Claude Desktop and Claude CLI. While convenient, this introduces security considerations that must be addressed to protect your systems and credentials.

### Security Model

```
┌─────────────────────────────────────────────────────────────┐
│                     Security Layers                         │
├─────────────────────────────────────────────────────────────┤
│  1. Client Application Security                            │
│     - Claude Desktop/CLI security                          │
│     - Local file system permissions                        │
├─────────────────────────────────────────────────────────────┤
│  2. MCP Server Security                                    │
│     - Input validation                                     │
│     - Error handling                                       │
│     - Credential storage                                   │
├─────────────────────────────────────────────────────────────┤
│  3. Transport Security                                     │
│     - SSH protocol encryption                              │
│     - Host key verification                                │
│     - Authentication methods                               │
├─────────────────────────────────────────────────────────────┤
│  4. Remote Server Security                                 │
│     - SSH server configuration                             │
│     - User permissions                                     │
│     - System hardening                                     │
└─────────────────────────────────────────────────────────────┘
```

### Threat Model

The SSH MCP Server is designed to protect against:

1. **Credential Exposure:** Unauthorized access to stored passwords
2. **Man-in-the-Middle Attacks:** Interception of SSH connections
3. **Command Injection:** Malicious command execution
4. **Unauthorized Access:** Use of compromised credentials
5. **Data Leakage:** Exposure of sensitive command output

---

## Credential Management

### Current Implementation

**Storage Method:** Plain text in `~/.ssh-remote/config.yaml`

**Risk Level:** Medium

**Risks:**
- Anyone with access to your home directory can read passwords
- Passwords are visible in configuration files
- No encryption at rest

### Recommended Practices

#### 1. File Permissions

**Set restrictive permissions:**

```bash
# Directory permissions
chmod 700 ~/.ssh-remote/

# Configuration file permissions
chmod 600 ~/.ssh-remote/config.yaml
```

**Windows:**
```bash
# Using icacls
icacls "%USERPROFILE%\.ssh-remote\config.yaml" /inheritance:r
icacls "%USERPROFILE%\.ssh-remote\config.yaml" /grant:r "%USERNAME%:F"
```

#### 2. Environment Variables

**Use environment variables instead of storing passwords:**

```bash
# Set environment variable
export SSH_REMOTE_PASSWORD="your_password"

# Reference in configuration (future enhancement)
# hosts:
#   myserver:
#     host: 192.168.1.100
#     username: myuser
#     password: ${SSH_REMOTE_PASSWORD}
```

#### 3. Password Prompt

**Omit password from configuration:**

```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    port: 22
  # No password - will prompt when needed
```

The tool will prompt for password when connecting:
```
Password for myuser@192.168.1.100: ********
```

#### 4. Separate Credentials for Different Environments

**Use different credentials for different environments:**

```yaml
hosts:
  dev:
    host: dev.example.com
    username: dev-user
    password: dev-password  # Less sensitive

  staging:
    host: staging.example.com
    username: staging-user
    # Prompt for password - more secure

  production:
    host: prod.example.com
    username: prod-user
    # Always prompt for production
```

### Future: SSH Key Authentication

**Planned Enhancement:** SSH key authentication support

**Benefits:**
- No password storage required
- Stronger security than passwords
- Industry-standard practice

**Implementation (Future):**
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    key_path: ~/.ssh/myserver_key
    key_passphrase: optional_passphrase
```

### Password Rotation

**Regularly rotate credentials:**

1. **Update password on remote server:**
   ```bash
   ssh user@server "passwd"
   ```

2. **Update configuration:**
   ```bash
   python ssh_cli.py config remove-host myserver
   python ssh_cli.py config add-host myserver -h server -u user -p new-password
   ```

3. **Document rotation schedule:**
   - Production: Every 90 days
   - Development: Every 180 days

---

## Host Verification

### Current Implementation

**Host Key Policy:** `AutoAddPolicy`

**Risk Level:** High

**Risks:**
- Vulnerable to man-in-the-middle attacks
- Automatically accepts unknown host keys
- No verification of server identity

### Recommended Practices

#### 1. Manual Host Key Verification

**Before using the SSH MCP Server:**

1. **Connect manually first:**
   ```bash
   ssh user@host
   ```

2. **Verify host key fingerprint:**
   ```
   The authenticity of host 'host (IP)' can't be established.
   ED25519 key fingerprint is SHA256:abcdef1234567890...
   This key is not known by any other names
   Are you sure you want to continue connecting (yes/no)?
   ```

3. **Verify fingerprint out-of-band:**
   - Check with server administrator
   - Compare with documentation
   - Use secure channel

4. **Accept host key:**
   Type `yes` only after verification

#### 2. Known Hosts File

**Future Enhancement:** Known hosts file support

**Planned Implementation:**
```yaml
hosts:
  myserver:
    host: 192.168.1.100
    username: myuser
    verify_host_key: true
    known_hosts_path: ~/.ssh/known_hosts
```

#### 3. Host Key Pinning

**For high-security environments:**

1. **Extract host key:**
   ```bash
   ssh-keyscan host > known_hosts
   ```

2. **Verify key fingerprint:**
   ```bash
   ssh-keygen -lf known_hosts
   ```

3. **Manually add to known_hosts:**
   ```bash
   cat known_hosts >> ~/.ssh/known_hosts
   ```

---

## Network Security

### SSH Configuration

#### 1. Use Strong Ciphers

**On remote server, configure `/etc/ssh/sshd_config`:**

```bash
# Disable weak ciphers
Ciphers aes256-gcm@openssh.com,chacha20-poly1305@openssh.com

# Disable weak MACs
MACs hmac-sha2-512-etm@openssh.com,hmac-sha2-256-etm@openssh.com

# Disable weak key exchange
KexAlgorithms curve25519-sha256@libssh.org,diffie-hellman-group-exchange-sha256
```

**Restart SSH daemon:**
```bash
sudo systemctl restart sshd
```

#### 2. Limit SSH Access

**Firewall rules:**

```bash
# UFW (Ubuntu/Debian)
sudo ufw allow from 192.168.1.0/24 to any port 22

# firewalld (CentOS/RHEL)
sudo firewall-cmd --permanent --add-rich-rule='rule family="ipv4" source address="192.168.1.0/24" port port=22 protocol=tcp accept'
sudo firewall-cmd --reload

# iptables
sudo iptables -A INPUT -p tcp -s 192.168.1.0/24 --dport 22 -j ACCEPT
sudo iptables -A INPUT -p tcp --dport 22 -j DROP
```

#### 3. Use Non-Standard Port

**Change SSH port on remote server:**

1. **Edit `/etc/ssh/sshd_config`:**
   ```bash
   Port 2222
   ```

2. **Update SSH MCP configuration:**
   ```yaml
   hosts:
     myserver:
       host: 192.168.1.100
       username: myuser
       port: 2222
   ```

3. **Restart SSH daemon:**
   ```bash
   sudo systemctl restart sshd
   ```

#### 4. Disable Password Authentication (Production)

**On remote server, `/etc/ssh/sshd_config`:**

```bash
# Disable password authentication
PasswordAuthentication no
ChallengeResponseAuthentication no

# Enable public key authentication
PubkeyAuthentication yes
```

**Note:** This requires SSH key authentication (future feature).

### VPN Usage

**For remote servers:**

1. **Use VPN for access:**
   - Connect to VPN first
   - Access server through VPN
   - More secure than direct internet access

2. **Configure SSH MCP for VPN:**
   ```yaml
   hosts:
     internal-server:
       host: 10.0.1.100  # Internal IP
       username: myuser
       port: 22
   ```

---

## Application Security

### Input Validation

**The SSH MCP Server validates inputs:**

1. **Parameter validation:**
   - Type checking via Pydantic
   - Required parameter enforcement
   - Optional parameter handling

2. **Command sanitization:**
   - Escape special characters
   - Prevent command injection
   - Validate file paths

### Command Injection Prevention

**Risks:**
- User input containing shell metacharacters
- Unquoted file paths with spaces
- Semicolons and pipes in commands

**Mitigations:**

1. **Use parameterized commands:**
   ```python
   # Bad
   command = f"ls {user_input}"

   # Good
   command = ["ls", user_input]
   ```

2. **Escape special characters:**
   ```python
   import shlex
   escaped_command = shlex.quote(user_input)
   ```

3. **Validate file paths:**
   ```python
   import os
   if not os.path.abspath(path).startswith("/allowed/base/path"):
       raise ValueError("Path not allowed")
   ```

### Error Handling

**Secure error handling:**

1. **Don't expose sensitive data:**
   ```python
   # Bad
   return f"Authentication failed for {username} with {password}"

   # Good
   return "Authentication failed"
   ```

2. **Log security events:**
   ```python
   import logging
   logging.warning(f"Failed login attempt for {username} from {client_ip}")
   ```

3. **Rate limiting (future):**
   ```python
   # Prevent brute force attacks
   if login_attempts(username) > MAX_ATTEMPTS:
       return "Too many attempts"
   ```

### Resource Limits

**Prevent resource exhaustion:**

1. **Connection timeout:**
   ```python
   ssh.connect(timeout=10)  # 10 second timeout
   ```

2. **Command timeout:**
   ```python
   # Set timeout for long-running commands
   stdin, stdout, stderr = client.exec_command(command, timeout=30)
   ```

3. **File size limits:**
   ```python
   MAX_FILE_SIZE = 100 * 1024 * 1024  # 100 MB
   if os.path.getsize(file_path) > MAX_FILE_SIZE:
       raise ValueError("File too large")
   ```

---

## Audit and Logging

### Current Logging

**Server-side logging:**
- SSH connections logged to `/var/log/auth.log`
- Command execution logged per user account
- System logs for SSH daemon

**Client-side logging:**
- No built-in audit logging (current limitation)

### Recommended Practices

#### 1. Monitor Remote Logs

**Check SSH access logs:**

```bash
# Ubuntu/Debian
sudo tail -f /var/log/auth.log

# CentOS/RHEL
sudo tail -f /var/log/secure

# Filter for SSH
sudo grep "sshd" /var/log/auth.log
```

#### 2. Log All SSH MCP Operations

**Future Enhancement:** Client-side audit logging

**Planned Implementation:**
```yaml
logging:
  enabled: true
  file: ~/.ssh-remote/audit.log
  level: INFO
  format: "%(asctime)s - %(username)s@%(host)s - %(action)s - %(status)s"
```

#### 3. Regular Log Review

**Review logs regularly:**

1. **Check for failed login attempts:**
   ```bash
   grep "Failed password" /var/log/auth.log | wc -l
   ```

2. **Check for successful logins:**
   ```bash
   grep "Accepted password" /var/log/auth.log
   ```

3. **Identify unusual activity:**
   - Logins at unusual times
   - Multiple failed attempts
   - Connections from unknown IPs

#### 4. Centralized Logging

**For production environments:**

1. **Send logs to centralized server:**
   ```bash
   # Using rsyslog
   *.* @@logserver:514
   ```

2. **Use SIEM for analysis:**
   - Splunk
   - ELK Stack
   - Graylog

---

## Secure Deployment

### Development vs Production

**Development:**
- Can use less secure practices
- Password authentication acceptable
- Plain text configuration acceptable

**Production:**
- Must use strongest security practices
- SSH key authentication required
- Encrypted configuration required
- Comprehensive audit logging

### Hardening Remote Servers

#### 1. SSH Daemon Configuration

**Edit `/etc/ssh/sshd_config`:**

```bash
# Security settings
Protocol 2
PermitRootLogin no
PasswordAuthentication no  # If using SSH keys
PubkeyAuthentication yes
X11Forwarding no
MaxAuthTries 3
ClientAliveInterval 300
ClientAliveCountMax 2

# Restrict to specific users
AllowUsers user1 user2
```

**Restart SSH daemon:**
```bash
sudo systemctl restart sshd
```

#### 2. System Hardening

**Update system:**
```bash
sudo apt update && sudo apt upgrade -y  # Ubuntu/Debian
sudo yum update -y  # CentOS/RHEL
```

**Install fail2ban:**
```bash
sudo apt install fail2ban -y  # Ubuntu/Debian
sudo yum install fail2ban -y  # CentOS/RHEL
```

**Configure fail2ban:**
```bash
[sshd]
enabled = true
port = ssh
filter = sshd
logpath = /var/log/auth.log
maxretry = 5
bantime = 3600
```

#### 3. User Hardening

**Create dedicated SSH user:**
```bash
sudo useradd -m -s /bin/bash ssh-user
sudo usermod -aG sudo ssh-user
```

**Configure sudo:**
```bash
sudo visudo
# Add: ssh-user ALL=(ALL) NOPASSWD:/usr/bin/systemctl restart myapp
```

### Secure Network Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Internet                             │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│                   Firewall                              │
│  - Allow SSH from trusted IPs only                     │
│  - Rate limit SSH connections                          │
│  - VPN required for remote access                     │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│                 DMZ Network                             │
│  - Bastion host for SSH access                         │
│  - Multi-factor authentication                         │
│  - Session recording                                   │
└────────────────┬────────────────────────────────────────┘
                 │
                 ▼
┌─────────────────────────────────────────────────────────┐
│               Private Network                           │
│  - Application servers                                 │
│  - Database servers                                    │
│  - Internal services                                   │
└─────────────────────────────────────────────────────────┘
```

---

## Security Checklist

### Configuration Security

- [ ] Configuration file permissions set to 600
- [ ] Configuration directory permissions set to 700
- [ ] Configuration file not in version control
- [ ] Passwords omitted from configuration (when possible)
- [ ] Environment variables used for sensitive data
- [ ] Different credentials for different environments

### Network Security

- [ ] SSH access restricted to trusted IPs
- [ ] VPN required for remote access
- [ ] Non-standard SSH port used
- [ ] Firewall rules configured
- [ ] fail2ban installed and configured
- [ ] Strong ciphers and MACs configured

### Server Security

- [ ] System updated with latest security patches
- [ ] Root login disabled
- [ ] Password authentication disabled (if using keys)
- [ ] Public key authentication enabled
- [ ] MaxAuthTries limited
- [ ] Session timeouts configured

### Application Security

- [ ] Input validation enabled
- [ ] Command injection prevention implemented
- [ ] Error messages don't expose sensitive data
- [ ] Resource limits configured
- [ ] Timeout values set appropriately

### Audit and Monitoring

- [ ] SSH logs monitored regularly
- [ ] Failed login attempts reviewed
- [ ] Audit logging enabled (future)
- [ ] Centralized logging configured
- [ ] Security events alerted

### Operational Security

- [ ] Passwords rotated regularly
- [ ] SSH keys rotated regularly
- [ ] Host keys verified
- [ ] Unused accounts disabled
- [ ] Security training completed

---

## Incident Response

### Security Incident Procedures

**If you suspect a security breach:**

1. **Immediately disconnect:**
   ```bash
   # Revoke SSH access
   sudo systemctl stop sshd
   ```

2. **Change credentials:**
   ```bash
   # Change all affected passwords
   passwd username
   ```

3. **Review logs:**
   ```bash
   # Check for suspicious activity
   sudo grep "Accepted\|Failed" /var/log/auth.log | tail -100
   ```

4. **Preserve evidence:**
   ```bash
   # Copy logs to safe location
   sudo cp /var/log/auth.log /tmp/auth.log.bak
   ```

5. **Report incident:**
   - Notify security team
   - Document timeline
   - Preserve evidence

### Recovery Steps

**After a security incident:**

1. **Restore from clean backup**
2. **Change all credentials**
3. **Review and update security policies**
4. **Conduct post-mortem**
5. **Implement preventive measures**

---

## Conclusion

Security is an ongoing process, not a one-time setup. Follow these best practices to:

1. **Protect credentials** from unauthorized access
2. **Verify host identities** to prevent man-in-the-middle attacks
3. **Secure network access** with firewalls and VPNs
4. **Implement application security** measures
5. **Monitor and audit** all SSH access

### Future Security Enhancements

1. **SSH Key Authentication**
2. **Encrypted Configuration Storage**
3. **Multi-Factor Authentication**
4. **Comprehensive Audit Logging**
5. **Session Recording**
6. **Automated Security Scanning**

### Additional Resources

- [OpenSSH Security Guidelines](https://www.openssh.com/security.html)
- [CIS Benchmark for SSH](https://www.cisecurity.org/benchmark/openssh)
- [NIST SSH Guidelines](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-168.pdf)

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
