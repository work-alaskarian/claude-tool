# SSH MCP Server - Setup Guide

## 🎯 What is This?

This creates **REAL-TIME SSH tools for Claude** that work directly in Claude Desktop!

Instead of running commands manually, Claude can now:
- Execute commands on your remote server
- Check GPU status
- Get system information
- Create directories
- List files

**All in real-time, within Claude!**

---

## 📦 Installation

### Step 1: Install MCP Python SDK

```bash
pip install mcp
```

### Step 2: Install Dependencies

```bash
cd ssh-remote-tool
pip install -r requirements.txt
```

---

## ⚙️ Configuration

### For Claude Desktop (Windows)

1. **Open Claude Desktop settings**

2. **Find the config file:**
   - Press `Win + R`
   - Type: `%APPDATA%\Claude`
   - Open `claude_desktop_config.json`

3. **Add this configuration:**

```json
{
  "mcpServers": {
    "ssh-remote": {
      "command": "python",
      "args": [
        "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool\\ssh_mcp_server.py"
      ],
      "env": {
        "PYTHONPATH": "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool"
      }
    }
  }
}
```

**Important:** Change the paths to match your actual path!

4. **Restart Claude Desktop**

---

## 🚀 Usage

Once configured, you can use these tools in Claude:

### Examples:

**Check GPU status:**
```
Can you check the GPU status on my remote server for user alaskarian?
```

**Execute commands:**
```
Run `ls -la` on my remote server for user alaskarian
```

**Get system info:**
```
Get system information from alaskarian's server
```

**Create directory:**
```
Create a directory called 'projects' in alaskarian's home folder
```

**List files:**
```
List files in alaskarian's downloads folder
```

---

## 🔧 How It Works

The MCP server provides these tools to Claude:

1. **ssh_execute** - Execute any command on remote server
2. **ssh_gpu_status** - Get GPU info (name, memory, temperature)
3. **ssh_system_info** - Get system info (hostname, CPU, RAM, disk)
4. **ssh_mkdir** - Create directories
5. **ssh_list_files** - List files in directory

---

## 📋 Configuration for Multiple Servers

You can save multiple servers in the config:

```bash
# Add more servers
py ssh_cli.py config add-host server1 -h 192.168.0.199 -u alaskarian
py ssh_cli.py config add-host server2 -h 192.168.0.200 -u admin
```

Then Claude can access any of them by username!

---

## 🎮 Example Conversations

### Check GPU:
```
You: Check the GPU on alaskarian's server
Claude: [Uses ssh_gpu_status tool]
     Your RTX 4060 has 8GB VRAM, 0% utilization, temperature is 32°C
```

### Run Commands:
```
You: Update the system on alaskarian's server
Claude: [Uses ssh_execute tool]
     Running sudo apt update...
     [Shows output]
```

### Create Project:
```
You: Create a new ML project directory for alaskarian
Claude: [Uses ssh_mkdir tool]
     Created /home/alaskarian/projects/ml-project
```

---

## 🔍 Troubleshooting

### Claude doesn't see the tools:
- Check the config file path is correct
- Restart Claude Desktop
- Check Claude Desktop logs (View > Developer > Show Logs)

### Connection errors:
- Make sure your SSH credentials are saved: `py ssh_cli.py config list-hosts`
- Test connection: `py ssh.py alaskarian "whoami"`

### Path issues:
- Use forward slashes in paths: `C:/Users/...` or escaped backslashes: `C:\\Users\\...`

---

## 🎉 Benefits

1. **Real-time access** - Claude can execute commands directly
2. **No manual work** - Just ask Claude to do things
3. **Persistent tools** - Available in every conversation
4. **Type-safe** - Structured data with validation
5. **Secure** - Uses saved credentials from config

---

## 📝 Next Steps

1. Install the MCP server
2. Configure Claude Desktop
3. Start using it!

**Try this in Claude:**
```
Check the GPU status and system info for alaskarian's server
```

Claude will use the MCP tools to get the information!

---

**Need help? Check:**
- [MCP Documentation](https://modelcontextprotocol.io)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- Your saved config: `~/.ssh-remote/config.yaml`
