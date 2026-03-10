# SSH Remote Tool - Quick Guide

## 🚀 Your GPU Info
- **GPU**: NVIDIA GeForce RTX 4060
- **VRAM**: 8188 MB (8 GB)
- **Temperature**: 32°C
- **Utilization**: 0% (idle)
- **Driver**: 580.119.02
- **CUDA**: Version 13.0

---

## 📟 Interactive Shell (Persistent Session)

### Start Interactive Shell:
```bash
py shell.py alaskarian
```

Or use batch file:
```bash
shell alaskarian
```

### Special Commands in Shell:
| Command | Description |
|---------|-------------|
| `gpu` | Check GPU status |
| `sys` | Show system information |
| `help` | Show help |
| `clear` | Clear screen |
| `exit` | Close connection |

### Example Session:
```bash
py shell.py alaskarian

# You'll see:
╔═══════════════════════════════════════════════════════╗
║ Connected to: alaskarian@192.168.0.199                 ║
║ Type commands and press Enter                         ║
║ Commands: 'exit', 'clear', 'help'                     ║
╚═══════════════════════════════════════════════════════╝

alaskarian@192.168.0.199:~$ gpu
# Shows GPU info

alaskarian@192.168.0.199:~$ ls -la
# Lists files

alaskarian@192.168.0.199:~$ cd projects
# Change directory

alaskarian@192.168.0.199:~/projects$ pwd
# Show current directory

alaskarian@192.168.0.199:~/projects$ exit
# Close connection
```

---

## ⚡ Quick Commands (One-liner)

### System Commands:
```bash
# GPU status
py ssh.py alaskarian "nvidia-smi"

# System info
py ssh.py alaskarian "uname -a"

# Disk space
py ssh.py alaskarian "df -h"

# Memory
py ssh.py alaskarian "free -h"

# CPU info
py ssh.py alaskarian "lscpu | grep '^Model name'"
```

### File Operations:
```bash
# List files
py ssh.py alaskarian "ls -la /home/alaskarian"

# Create directory
py ssh.py alaskarian "mkdir -p /home/alaskarian/projects"

# Remove directory
py ssh.py alaskarian "rm -rf /home/alaskarian/old_dir"

# Copy file
py ssh.py alaskarian "cp file.txt backup.txt"
```

### Software Installation:
```bash
# Update system
py ssh.py alaskarian "sudo apt update"

# Install package
py ssh.py alaskarian "sudo apt install -y htop"

# Install Python packages
py ssh.py alaskarian "pip3 install numpy pandas"
```

### Development Commands:
```bash
# Git clone
py ssh.py alaskarian "git clone https://github.com/user/repo.git"

# Python script
py ssh.py alaskarian "python3 script.py"

# Run in background
py ssh.py alaskarian "nohup python3 train.py > log.txt 2>&1 &"

# Check running processes
py ssh.py alaskarian "ps aux | grep python"
```

### GPU/AI Commands:
```bash
# Check GPU
py ssh.py alaskarian "nvidia-smi"

# List Python packages
py ssh.py alaskarian "pip3 list | grep torch"

# Run with GPU
py ssh.py alaskarian "CUDA_VISIBLE_DEVICES=0 python3 train.py"

# GPU memory usage
py ssh.py alaskarian "nvidia-smi --query-gpu=memory.used,memory.free --format=csv"
```

---

## 🎯 Common Workflows

### 1. Setup ML Project:
```bash
# Create project directory
py ssh.py alaskarian "mkdir -p ~/projects/ml-project"

# Navigate and create virtual environment
py ssh.py alaskarian "cd ~/projects/ml-project && python3 -m venv venv"

# Activate and install packages (use interactive shell for this)
py shell.py alaskarian
# Then in shell:
cd ~/projects/ml-project
source venv/bin/activate
pip install torch torchvision numpy pandas
```

### 2. Run Training Script:
```bash
# Start interactive shell
py shell.py alaskarian

# In shell:
cd ~/projects/my-ml-project
nvidia-smi  # Check GPU
python3 train.py  # Run training
```

### 3. Monitor GPU While Training:
```bash
# Watch GPU usage in loop
py shell.py alaskarian

# In shell:
watch -n 1 nvidia-smi
# Press Ctrl+C to stop watching
```

### 4. Transfer Files (using scp):
```bash
# From your local Windows machine to remote:
scp file.txt alaskarian@192.168.0.199:/home/alaskarian/

# From remote to local:
scp alaskarian@192.168.0.199:/home/alaskarian/file.txt .
```

---

## 🔧 Configuration

### Your saved configuration:
- **Name**: popos
- **Host**: 192.168.0.199
- **User**: alaskarian
- **Port**: 22

### Add more servers:
```bash
py ssh_cli.py config add-host myserver -h 192.168.1.100 -u admin
```

### List saved hosts:
```bash
py ssh_cli.py config list-hosts
```

---

## 📝 Tips

1. **Use `py shell.py alaskarian`** for interactive sessions
2. **Use `py ssh.py alaskarian "command"`** for quick commands
3. **Type `gpu`** in shell to check GPU anytime
4. **Type `sys`** in shell to see system info
5. **Use Tab completion** in interactive shell
6. **Press Ctrl+C** if something hangs (doesn't close connection)
7. **Type `exit`** to close the connection properly

---

## 🆘 Troubleshooting

### Connection fails:
- Check IP: `ping 192.168.0.199`
- Check SSH port: `telnet 192.168.0.199 22`
- Verify password

### GPU not accessible:
```bash
py ssh.py alaskarian "nvidia-smi"
# If fails, check drivers:
py ssh.py alaskarian "sudo apt install nvidia-driver-580"
```

### Permission denied:
```bash
# Use sudo for system commands
py ssh.py alaskarian "sudo command"
```

---

**Happy hacking with your RTX 4060! 🚀**
