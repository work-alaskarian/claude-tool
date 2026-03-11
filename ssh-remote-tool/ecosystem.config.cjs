module.exports = {
  apps : [{
    name   : "mcp-ssh-remote",
    script: "C:\\Users\\ASK 1\\AppData\\Local\\Programs\\Python\\Python311\\python.exe",
    args: ["C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool\\working\\ssh_mcp_server.py"],
    cwd: "C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\ssh-remote-tool",
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '1G',
    env: {
      PYTHONUNBUFFERED: "1",
      LOG_LEVEL: "INFO"
    }
  }]
};
