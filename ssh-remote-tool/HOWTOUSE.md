# SSH Tools - Quick Guide

## You Have 3 Different SSH Tools:

### 1. **Quick Commands** (ssh.py) - For one-liner commands
```bash
py ssh.py alaskarian "nvidia-smi"
py ssh.py alaskarian "ls -la"
```
**Best for:** Quick tasks, running single commands

---

### 2. **Interactive Shell** (shell.py) - For continuous commands
```bash
py shell.py alaskarian
```
Then you can type commands continuously:
```bash
alaskarian@192.168.0.199:~$ ls -la
alaskarian@192.168.0.199:~$ cd projects
alaskarian@192.168.0.199:~/projects$ pwd
alaskarian@192.168.0.199:~/projects$ exit
```
**Best for:** Multiple commands in one session

---

### 3. **Persistent Connection** (keep.py) - ⭐ **RECOMMENDED**
```bash
py keep.py alaskarian
```
**Features:**
- ✅ Keeps connection alive
- ✅ Auto-reconnects if connection drops
- ✅ You can disconnect and reconnect later
- ✅ Perfect for long-running tasks

**Special Commands:**
- `exit` - Close everything
- `disconnect` - Disconnect (but can reconnect)
- `help` - Show help

**Best for:** Long sessions, reliable connection

---

## 🎯 Which One Should You Use?

| Task | Use This Tool |
|------|--------------|
| Quick GPU check | `py ssh.py alaskarian "nvidia-smi"` |
| Install software | `py keep.py alaskarian` (then run commands) |
| Run training script | `py keep.py alaskarian` (won't break if network drops) |
| File operations | `py keep.py alaskarian` |
| Development work | `py keep.py alaskarian` |

---

## 🚀 Recommended: Always Use `keep.py`

```bash
py keep.py alaskarian
```

Then you can:
```bash
alaskarian@192.168.0.199:~$ cd projects
alaskarian@192.168.0.199:~/projects$ mkdir myproject
alaskarian@192.168.0.199:~/projects$ cd myproject
alaskarian@192.168.0.199:~/projects/myproject$ ls -la
alaskarian@192.168.0.199:~/projects/myproject$ disconnect  # Disconnect safely
```

**Next time:**
```bash
py keep.py alaskarian  # Reconnects to same session
```

---

## 💡 Pro Tips

1. **Use `keep.py` for everything** - Most reliable
2. **Type `disconnect`** instead of Ctrl+C - Safer
3. **Connection drops?** Don't worry, it auto-reconnects!
4. **Want to check GPU?** Just type `nvidia-smi` in the session

---

## 🔧 Your Saved Configuration

Already saved:
- **Name**: popos
- **Host**: 192.168.0.199
- **User**: alaskarian
- **Password**: devloper2001

---

**Start using it now:**
```bash
py keep.py alaskarian
```

Enjoy your RTX 4060! 🎮
