import asyncio
import json
import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import BaseModel, Field

# Add parent directory to path to import local modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from ssh_manager import SSHManager
from config import ConfigManager
from core.connection_pool import get_connection_pool
from core.security_validator import validator, command_validator

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ssh-ws-mcp")

app = FastAPI(title="SSH WebSocket MCP Server")

# Initialize managers
config_manager = ConfigManager()
connection_pool = get_connection_pool(max_connections=10, ttl=300)

class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    method: str
    params: Optional[Dict[str, Any]] = None
    id: Optional[int] = None

class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    result: Optional[Any] = None
    error: Optional[Dict[str, Any]] = None
    id: Optional[int] = None

class SSHWSHandler:
    def __init__(self, websocket: WebSocket):
        self.websocket = websocket
        self.initialized = False
        self.active_shells: Dict[str, Any] = {}

    async def handle(self, data: Dict[str, Any]) -> Dict[str, Any]:
        method = data.get("method")
        params = data.get("params", {})
        request_id = data.get("id")

        logger.info(f"Handling method: {method}")

        if method == "initialize":
            self.initialized = True
            return {
                "protocolVersion": "2024-11-05",
                "capabilities": {
                    "tools": {
                        "listChanged": True
                    }
                },
                "serverInfo": {
                    "name": "ssh-ws-mcp-server",
                    "version": "1.0.0"
                }
            }

        if not self.initialized:
            return {"error": {"code": -32002, "message": "Not initialized"}}

        if method == "tools/list":
            return {
                "tools": [
                    {
                        "name": "ssh_execute",
                        "description": "Execute a command on remote SSH server",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "host": {"type": "string"},
                                "command": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username", "command"]
                        }
                    },
                    {
                        "name": "ssh_gpu_status",
                        "description": "Get GPU status from remote server using nvidia-smi",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username"]
                        }
                    },
                    {
                        "name": "ssh_system_info",
                        "description": "Get system information from remote server",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username"]
                        }
                    },
                    {
                        "name": "ssh_mkdir",
                        "description": "Create directory on remote server",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "path": {"type": "string"},
                                "parents": {"type": "boolean", "default": True},
                                "mode": {"type": "string", "default": "755"},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username", "path"]
                        }
                    },
                    {
                        "name": "ssh_list_files",
                        "description": "List files in directory on remote server",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "path": {"type": "string", "default": "~"},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username"]
                        }
                    },
                    {
                        "name": "ssh_upload_file",
                        "description": "Upload file from local machine to remote server",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "local_path": {"type": "string"},
                                "remote_path": {"type": "string"},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username", "local_path", "remote_path"]
                        }
                    },
                    {
                        "name": "ssh_download_file",
                        "description": "Download file from remote server to local machine",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "remote_path": {"type": "string"},
                                "local_path": {"type": "string"},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username", "remote_path", "local_path"]
                        }
                    },
                    {
                        "name": "ssh_rsync_sync",
                        "description": "Sync directories between local and remote using rsync over SSH",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "local_path": {"type": "string"},
                                "remote_path": {"type": "string"},
                                "direction": {"type": "string", "enum": ["push", "pull"], "default": "push"},
                                "delete": {"type": "boolean", "default": False},
                                "exclude": {"type": "array", "items": {"type": "string"}},
                                "dry_run": {"type": "boolean", "default": False},
                                "host": {"type": "string"},
                                "password": {"type": "string"}
                            },
                            "required": ["username", "local_path", "remote_path"]
                        }
                    },
                    {
                        "name": "ssh_interactive_shell",
                        "description": "Start an interactive shell session",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "username": {"type": "string"},
                                "host": {"type": "string"}
                            },
                            "required": ["username"]
                        }
                    }
                ]
            }

        if method == "tools/call":
            tool_name = params.get("name")
            arguments = params.get("arguments", {})

            if tool_name == "ssh_execute":
                return await self.ssh_execute(arguments)
            elif tool_name == "ssh_gpu_status":
                return await self.ssh_gpu_status(arguments)
            elif tool_name == "ssh_system_info":
                return await self.ssh_system_info(arguments)
            elif tool_name == "ssh_mkdir":
                return await self.ssh_mkdir(arguments)
            elif tool_name == "ssh_list_files":
                return await self.ssh_list_files(arguments)
            elif tool_name == "ssh_upload_file":
                return await self.ssh_upload_file(arguments)
            elif tool_name == "ssh_download_file":
                return await self.ssh_download_file(arguments)
            elif tool_name == "ssh_rsync_sync":
                return await self.ssh_rsync_sync(arguments)
            elif tool_name == "ssh_interactive_shell":
                return await self.ssh_interactive_shell(arguments)
            else:
                return {"error": {"code": -32601, "message": f"Tool not found: {tool_name}"}}

        return {"error": {"code": -32601, "message": f"Method not found: {method}"}}

    def get_ssh_connection(self, username: str, host: Optional[str] = None, password: Optional[str] = None):
        if not host:
            for name, info in config_manager.list_hosts().items():
                if info['username'] == username:
                    host = info['host']
                    if not password:
                        password = info.get('password')
                    break

        if not host:
            raise ValueError(f"No host found for username {username}")
        
        return connection_pool.get_connection(username, host, password)

    async def ssh_execute(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        command = args.get("command")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            exit_code, stdout, stderr = ssh.execute_command(command)
            return {
                "content": [
                    {
                        "type": "text", 
                        "text": json.dumps({
                            "success": exit_code == 0,
                            "exit_code": exit_code,
                            "stdout": stdout,
                            "stderr": stderr
                        }, indent=2)
                    }
                ]
            }
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_gpu_status(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            exit_code, stdout, _ = ssh.execute_command(
                "nvidia-smi --query-gpu=name,memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu "
                "--format=csv,noheader,nounits"
            )

            if exit_code != 0 or not stdout:
                return {"error": {"code": -32000, "message": "nvidia-smi command failed or GPU not available"}}

            parts = stdout.strip().split(', ')
            result = {
                "name": parts[0],
                "memory_total_mb": int(parts[1]),
                "memory_used_mb": int(parts[2]),
                "memory_free_mb": int(parts[3]),
                "utilization_percent": int(parts[4]),
                "temperature_c": int(parts[5])
            }
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_system_info(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            _, hostname, _ = ssh.execute_command("hostname")
            _, os_info, _ = ssh.execute_command("uname -srs")
            _, cpu_cores, _ = ssh.execute_command("nproc")
            _, mem_info, _ = ssh.execute_command("free -g | grep Mem | awk '{print $2}'")
            _, disk_info, _ = ssh.execute_command("df -h / | tail -1 | awk '{print $3, $2}'")
            _, gpu_check, _ = ssh.execute_command("which nvidia-smi")

            gpu_present = gpu_check.strip() != "" and gpu_check.strip() != "/usr/bin/which:"
            disk_parts = disk_info.strip().split() if disk_info.strip() else ["0", "0"]

            result = {
                "hostname": hostname.strip(),
                "os": os_info.strip(),
                "cpu_cores": int(cpu_cores.strip()) if cpu_cores.strip().isdigit() else 1,
                "memory_total_gb": float(mem_info.strip()) if mem_info.strip().replace('.','').isdigit() else 1.0,
                "disk_used_gb": float(disk_parts[0].rstrip('G')) if disk_parts[0].rstrip('G').replace('.','').isdigit() else 0.0,
                "disk_total_gb": float(disk_parts[1].rstrip('G')) if len(disk_parts) > 1 and disk_parts[1].rstrip('G').replace('.','').isdigit() else 0.0,
                "gpu_present": gpu_present
            }
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_mkdir(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        path = args.get("path")
        parents = args.get("parents", True)
        mode = args.get("mode", "755")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            exit_code, stdout, stderr = ssh.mkdir(path, parents=parents, mode=mode)
            result = {
                "success": exit_code == 0,
                "exit_code": exit_code,
                "stdout": stdout,
                "stderr": stderr
            }
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_list_files(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        path = args.get("path", "~")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            exit_code, stdout, _ = ssh.execute_command(f"ls -1 {path}")
            files = [line for line in stdout.strip().split('\n') if line] if exit_code == 0 else []
            return {"content": [{"type": "text", "text": json.dumps(files, indent=2)}]}
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_upload_file(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        local_path = args.get("local_path")
        remote_path = args.get("remote_path")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            success, message = ssh.upload_file(local_path, remote_path)
            result = {
                "success": success,
                "message": message,
                "local_path": local_path,
                "remote_path": remote_path
            }
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_download_file(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        remote_path = args.get("remote_path")
        local_path = args.get("local_path")
        host = args.get("host")
        password = args.get("password")

        try:
            ssh = self.get_ssh_connection(username, host, password)
            success, message = ssh.download_file(remote_path, local_path)
            result = {
                "success": success,
                "message": message,
                "local_path": local_path,
                "remote_path": remote_path
            }
            return {"content": [{"type": "text", "text": json.dumps(result, indent=2)}]}
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_rsync_sync(self, args: Dict[str, Any]) -> Dict[str, Any]:
        import subprocess
        import shutil
        username = args.get("username")
        local_path = args.get("local_path")
        remote_path = args.get("remote_path")
        direction = args.get("direction", "push")
        delete = args.get("delete", False)
        exclude = args.get("exclude", [])
        dry_run = args.get("dry_run", False)
        host = args.get("host")
        password = args.get("password")

        try:
            if not shutil.which("rsync"):
                return {"error": {"code": -32000, "message": "rsync is not installed"}}

            if not host:
                for name, info in config_manager.list_hosts().items():
                    if info['username'] == username:
                        host = info['host']
                        break

            rsync_cmd = ["rsync", "-avz"]
            if delete: rsync_cmd.append("--delete")
            if dry_run: rsync_cmd.append("--dry-run")
            for pattern in exclude: rsync_cmd.extend(["--exclude", pattern])

            if direction == "push":
                source, dest = local_path, f"{username}@{host}:{remote_path}"
            else:
                source, dest = f"{username}@{host}:{remote_path}", local_path

            rsync_cmd.extend([source, dest])
            result = subprocess.run(rsync_cmd, capture_output=True, text=True, timeout=300)
            
            return {
                "content": [
                    {
                        "type": "text", 
                        "text": json.dumps({
                            "success": result.returncode == 0,
                            "output": result.stdout,
                            "stderr": result.stderr
                        }, indent=2)
                    }
                ]
            }
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def ssh_interactive_shell(self, args: Dict[str, Any]) -> Dict[str, Any]:
        username = args.get("username")
        host = args.get("host")
        
        try:
            ssh = self.get_ssh_connection(username, host)
            shell = ssh.get_shell()
            
            # Start a background task to stream output
            shell_id = f"{username}@{host}"
            asyncio.create_task(self.stream_shell_output(shell_id, shell))
            
            return {
                "content": [
                    {"type": "text", "text": f"Interactive shell started for {shell_id}. Use messages to send input."}
                ]
            }
        except Exception as e:
            return {"error": {"code": -32000, "message": str(e)}}

    async def stream_shell_output(self, shell_id: str, shell: Any):
        try:
            while True:
                if shell.recv_ready():
                    data = shell.recv(1024).decode('utf-8', errors='ignore')
                    if data:
                        await self.websocket.send_json({
                            "jsonrpc": "2.0",
                            "method": "notifications/resources/updated",
                            "params": {
                                "uri": f"ssh://{shell_id}/stdout",
                                "data": data
                            }
                        })
                await asyncio.sleep(0.1)
        except Exception as e:
            logger.error(f"Error in shell streaming: {e}")

@app.websocket("/mcp")
async def mcp_websocket(websocket: WebSocket):
    await websocket.accept()
    handler = SSHWSHandler(websocket)
    try:
        while True:
            data = await websocket.receive_json()
            response_data = await handler.handle(data)
            
            response = {
                "jsonrpc": "2.0",
                "id": data.get("id"),
            }
            if "error" in response_data:
                response["error"] = response_data["error"]
            else:
                response["result"] = response_data

            await websocket.send_json(response)
    except WebSocketDisconnect:
        logger.info("Client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8080)
