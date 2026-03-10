# SSH MCP Server - Architecture Overview

**Version:** 1.0
**Last Updated:** 2025-03-10

## Table of Contents

1. [System Overview](#system-overview)
2. [Component Architecture](#component-architecture)
3. [Data Flow](#data-flow)
4. [Technology Stack](#technology-stack)
5. [Design Patterns](#design-patterns)
6. [Security Architecture](#security-architecture)
7. [Performance Considerations](#performance-considerations)
8. [Scalability](#scalability)

---

## System Overview

The SSH MCP Server is a three-tier architecture that provides SSH functionality to Claude Desktop and Claude CLI through the Model Context Protocol (MCP).

### High-Level Architecture

```
┌───────────────────────────────────────────────────────────────────┐
│                         Client Layer                              │
│                    Claude Desktop / CLI                          │
└────────────────────────────┬──────────────────────────────────────┘
                             │ MCP Protocol
                             │ (stdio transport)
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│                         MCP Layer                                 │
│                      (ssh_mcp_server.py)                          │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    FastMCP Server                           │ │
│  │  - Tool Registration (@mcp.tool())                          │ │
│  │  - Request/Response Handling                                │ │
│  │  - Parameter Validation                                     │ │
│  │  - Structured Output (Pydantic)                             │ │
│  └─────────────────────────────────────────────────────────────┘ │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                  MCP Tools (8 tools)                        │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │ │
│  │  │ssh_execute   │  │ssh_gpu_status│  │ssh_system    │      │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘      │ │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐      │ │
│  │  │ssh_mkdir     │  │ssh_list_files│  │ssh_upload    │      │ │
│  │  └──────────────┘  └──────────────┘  └──────────────┘      │ │
│  │  ┌──────────────┐  ┌──────────────┐                       │ │
│  │  │ssh_download  │  │ssh_rsync     │                       │ │
│  │  └──────────────┘  └──────────────┘                       │ │
│  └─────────────────────────────────────────────────────────────┘ │
└────────────────────────────┬──────────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│                      Business Logic Layer                         │
│                      (ssh_manager.py)                             │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                    SSHManager Class                         │ │
│  │  - Connection Management                                    │ │
│  │  - Command Execution                                        │ │
│  │  - File Operations (SFTP)                                   │ │
│  │  - Resource Cleanup                                         │ │
│  └─────────────────────────────────────────────────────────────┘ │
└────────────────────────────┬──────────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│                      Configuration Layer                          │
│                        (config.py)                               │
│                                                                   │
│  ┌─────────────────────────────────────────────────────────────┐ │
│  │                   ConfigManager Class                       │ │
│  │  - YAML Configuration Storage                               │ │
│  │  - Host Credential Management                               │ │
│  │  - Script Storage                                           │ │
│  │  - Auto-save and Persistence                                │ │
│  └─────────────────────────────────────────────────────────────┘ │
└────────────────────────────┬──────────────────────────────────────┘
                             │
                             ▼
┌───────────────────────────────────────────────────────────────────┐
│                       External Layer                              │
│                                                                   │
│  ┌──────────────────────┐  ┌──────────────────────┐            │
│  │   Paramiko Library   │  │   Remote Server      │            │
│  │   (SSH Protocol)     │  │   (sshd)             │            │
│  └──────────────────────┘  └──────────────────────┘            │
└───────────────────────────────────────────────────────────────────┘
```

### Key Architectural Principles

1. **Separation of Concerns:** Each layer has distinct responsibilities
2. **Single Responsibility:** Each component has one clear purpose
3. **Dependency Inversion:** Higher layers depend on abstractions, not implementations
4. **Open/Closed:** Open for extension (new tools), closed for modification
5. **Interface Segregation:** Focused, minimal interfaces for each component

---

## Component Architecture

### 1. MCP Server Component

**File:** `ssh_mcp_server.py`

**Responsibilities:**
- Expose SSH functionality as MCP tools
- Handle incoming tool requests from Claude
- Validate parameters and credentials
- Return structured responses using Pydantic models

**Key Elements:**

```python
# Server Initialization
mcp = FastMCP("SSH Remote Tool")

# Tool Registration Pattern
@mcp.tool()
def ssh_execute(username: str, command: str,
                host: str = None, password: str = None) -> CommandResult:
    """Execute a command on remote SSH server"""
    # Implementation

# Structured Output Models
class CommandResult(BaseModel):
    success: bool = Field(description="Whether the command succeeded")
    exit_code: int = Field(description="Process exit code")
    stdout: str = Field(description="Standard output")
    stderr: str = Field(description="Standard error output")
```

**Design Patterns:**
- **Decorator Pattern:** `@mcp.tool()` for tool registration
- **Factory Pattern:** `get_ssh_connection()` for connection creation
- **Data Transfer Object:** Pydantic models for structured output

**Component Diagram:**

```
┌─────────────────────────────────────────────────────────────┐
│                    FastMCP Server                           │
├─────────────────────────────────────────────────────────────┤
│  + run(transport="stdio")                                   │
│  + tools: List[Tool]                                       │
└─────────────────────────────────────────────────────────────┘
                          │
         ┌────────────────┼────────────────┐
         ▼                ▼                ▼
┌──────────────┐  ┌──────────────┐  ┌──────────────┐
│ ssh_execute  │  │ ssh_gpu_     │  │ ssh_system_  │
│              │  │ status       │  │ info         │
└──────────────┘  └──────────────┘  └──────────────┘
         │                │                │
         └────────────────┼────────────────┘
                          ▼
                  ┌───────────────┐
                  │ get_ssh_      │
                  │ connection()  │
                  └───────────────┘
```

### 2. SSH Manager Component

**File:** `ssh_manager.py`

**Responsibilities:**
- Manage SSH connections using paramiko
- Execute commands on remote servers
- Handle file transfers via SFTP
- Provide context manager for resource cleanup

**Key Methods:**

```python
class SSHManager:
    def connect(self, timeout: int = 10) -> Tuple[bool, str]
    def close(self) -> None
    def execute_command(self, command: str) -> Tuple[int, str, str]
    def execute_commands(self, commands: List[str]) -> List[Tuple[int, str, str]]
    def mkdir(self, path: str, parents: bool = True,
              mode: str = "755") -> Tuple[int, str, str]
    def upload_file(self, local_path: str,
                    remote_path: str) -> Tuple[bool, str]
    def download_file(self, remote_path: str,
                      local_path: str) -> Tuple[bool, str]
    def get_shell(self) -> paramiko.Channel
```

**Design Patterns:**
- **Context Manager:** `__enter__` and `__exit__` for resource management
- **Facade Pattern:** Simplified interface to complex paramiko operations
- **Template Method:** Standardized connection lifecycle

**State Diagram:**

```
     ┌──────────┐
     │  Created │
     └────┬─────┘
          │ connect()
          ▼
     ┌──────────┐
     │ Connected│◄─────────┐
     └────┬─────┘          │
          │                │
          │ execute()      │ close()
          ▼                │
     ┌──────────┐          │
     │ Executing│──────────┘
     └────┬─────┘
          │
          ▼
     ┌──────────┐
     │  Closed  │
     └──────────┘
```

### 3. Configuration Manager Component

**File:** `config.py`

**Responsibilities:**
- Persistent storage of host credentials
- YAML-based configuration management
- Auto-creation of configuration directories
- Script storage and retrieval

**Key Methods:**

```python
class ConfigManager:
    def __init__(self, config_path: str = None)
    def load(self) -> None
    def save(self) -> None
    def add_host(self, name: str, host: str, username: str,
                 password: str = None, port: int = 22)
    def get_host(self, name: str) -> Optional[Dict]
    def list_hosts(self) -> Dict
    def remove_host(self, name: str)
    def add_script(self, name: str, commands: List[str])
    def get_script(self, name: str) -> Optional[List[str]]
```

**Design Patterns:**
- **Singleton Pattern:** Single configuration instance per application
- **Repository Pattern:** Abstract configuration storage
- **Observer Pattern:** Auto-save on configuration changes

**Configuration Schema:**

```yaml
hosts:
  <hostname>:
    host: <ip_or_hostname>
    username: <username>
    password: <password>  # Optional
    port: <port>          # Optional, defaults to 22

scripts:
  <script_name>:
    - command1
    - command2
    - command3
```

### 4. CLI Components

**Multiple interfaces for different workflows:**

#### ssh_cli.py (Full-Featured CLI)
- Click-based framework
- Subcommands: exec, shell, mkdir, script, config
- Comprehensive error handling
- Rich terminal output

#### ssh.py (Quick Commands)
- Simplified interface
- Minimal arguments
- Fast execution

#### shell.py (Interactive Shell)
- Continuous command input
- Special commands (gpu, sys, help, clear, exit)
- Current directory display

#### keep.py (Persistent Connection)
- Auto-reconnect on connection drops
- Long-running task support
- Connection monitoring

---

## Data Flow

### Request Flow

```
┌──────────────┐
│    Claude    │
│   Desktop/   │
│     CLI      │
└──────┬───────┘
       │ 1. User Request
       │    "Execute 'ls -la' on myserver"
       ▼
┌──────────────────────────────────┐
│      Claude MCP Client           │
│  - Parse user intent             │
│  - Identify required tool        │
│  - Prepare parameters            │
└──────┬───────────────────────────┘
       │ 2. MCP Tool Call
       │    ssh_execute(username="myuser",
       │                command="ls -la")
       ▼
┌──────────────────────────────────┐
│      SSH MCP Server              │
│  - Receive tool call             │
│  - Validate parameters           │
│  - Load credentials              │
└──────┬───────────────────────────┘
       │ 3. Credential Lookup
       ▼
┌──────────────────────────────────┐
│      Config Manager              │
│  - Read ~/.ssh-remote/config.yaml│
│  - Return host credentials       │
└──────┬───────────────────────────┘
       │ 4. SSH Connection
       ▼
┌──────────────────────────────────┐
│      SSH Manager                 │
│  - Create paramiko client        │
│  - Establish SSH connection      │
│  - Execute command               │
└──────┬───────────────────────────┘
       │ 5. SSH Protocol
       ▼
┌──────────────────────────────────┐
│      Remote Server               │
│  - Execute command               │
│  - Capture output                │
└──────┬───────────────────────────┘
       │ 6. Return Results
       ▼
┌──────────────────────────────────┐
│      SSH Manager                 │
│  - Receive exit code, stdout,    │
│    stderr                        │
└──────┬───────────────────────────┘
       │ 7. Structured Response
       ▼
┌──────────────────────────────────┐
│      SSH MCP Server              │
│  - Create CommandResult object   │
│  - Serialize to JSON             │
└──────┬───────────────────────────┘
       │ 8. MCP Response
       ▼
┌──────────────────────────────────┐
│      Claude MCP Client           │
│  - Receive structured response   │
│  - Parse JSON                    │
└──────┬───────────────────────────┘
       │ 9. Display to User
       ▼
┌──────────────┐
│    Claude    │
│   Desktop/   │
│     CLI      │
└──────────────┘
```

### Error Flow

```
┌──────────────┐
│ Error Occurs │
└──────┬───────┘
       │
       ▼
┌──────────────────────────────────┐
│      Component Detection         │
│  - SSH Manager catches exception │
│  - MCP Server catches errors     │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│      Error Classification        │
│  - Connection errors             │
│  - Authentication errors         │
│  - Command execution errors      │
│  - File operation errors         │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│      Error Transformation        │
│  - Convert to structured result  │
│  - Include error message         │
│  - Set success=False             │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│      Resource Cleanup            │
│  - Close SSH connections         │
│  - Release file handles          │
└──────┬───────────────────────────┘
       │
       ▼
┌──────────────────────────────────┐
│      Return Error Response       │
│  - Send to Claude                │
│  - Display to user               │
└──────────────────────────────────┘
```

---

## Technology Stack

### Core Technologies

| Technology | Version | Purpose |
|------------|---------|---------|
| **Python** | 3.8+ | Primary language |
| **Paramiko** | 3.0.0+ | SSH protocol implementation |
| **FastMCP** | Latest | MCP server framework |
| **Pydantic** | Latest | Data validation and serialization |
| **Click** | 8.1.0+ | CLI framework |
| **Rich** | 13.0.0+ | Terminal formatting |
| **PyYAML** | 6.0+ | Configuration file parsing |

### Architecture Patterns

| Pattern | Implementation |
|---------|----------------|
| **MCP Protocol** | stdio transport for Claude integration |
| **SSH Protocol** | Paramiko library for SSH connections |
| **SFTP** | Paramiko SFTP client for file transfers |
| **YAML** | Human-readable configuration storage |
| **Context Managers** | Resource management and cleanup |

### Communication Protocols

```
Claude Desktop/CLI  ←→  MCP Server    :  MCP Protocol (stdio)
MCP Server          ←→  SSH Manager   :  Python method calls
SSH Manager         ←→  Remote Server :  SSH Protocol (TCP 22)
Config Manager      ←→  File System   :  File I/O (YAML)
```

---

## Design Patterns

### 1. Factory Pattern

**Implementation:** `get_ssh_connection()`

```python
def get_ssh_connection(username: str, host: str = None,
                       password: str = None, port: int = 22) -> SSHManager:
    """Get or create SSH connection"""
    # Load from config or use provided parameters
    if not host:
        host = config_manager.get_host(username)['host']

    return SSHManager(host, username, password, port)
```

**Benefits:**
- Centralized connection creation
- Credential lookup abstraction
- Consistent connection initialization

### 2. Context Manager Pattern

**Implementation:** `SSHManager.__enter__` and `__exit__`

```python
class SSHManager:
    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
        return False
```

**Benefits:**
- Automatic resource cleanup
- Exception safety
- Clean, readable code

### 3. Decorator Pattern

**Implementation:** `@mcp.tool()`

```python
@mcp.tool()
def ssh_execute(username: str, command: str,
                host: str = None, password: str = None) -> CommandResult:
    """Execute a command on remote SSH server"""
    # Implementation
```

**Benefits:**
- Declarative tool registration
- Separation of registration and implementation
- Metadata extraction for documentation

### 4. Data Transfer Object Pattern

**Implementation:** Pydantic models

```python
class CommandResult(BaseModel):
    success: bool = Field(description="Whether the command succeeded")
    exit_code: int = Field(description="Process exit code")
    stdout: str = Field(description="Standard output")
    stderr: str = Field(description="Standard error output")
```

**Benefits:**
- Structured, validated output
- Automatic serialization
- Self-documenting data structures

### 5. Repository Pattern

**Implementation:** `ConfigManager`

```python
class ConfigManager:
    def add_host(self, name: str, host: str, username: str, ...)
    def get_host(self, name: str) -> Optional[Dict]
    def list_hosts(self) -> Dict
    def remove_host(self, name: str)
```

**Benefits:**
- Abstracted configuration storage
- Consistent access interface
- Easy to change storage backend

---

## Security Architecture

### Current Security Model

```
┌─────────────────────────────────────────────────────────────┐
│                   Security Layers                           │
├─────────────────────────────────────────────────────────────┤
│  1. Application Layer                                      │
│     - Parameter validation (Pydantic)                      │
│     - Input sanitization                                   │
│     - Error message sanitization                           │
├─────────────────────────────────────────────────────────────┤
│  2. Configuration Layer                                    │
│     - File permissions (600 recommended)                   │
│     - Plain text password storage (current limitation)     │
│     - Environment variable support                        │
├─────────────────────────────────────────────────────────────┤
│  3. Transport Layer                                        │
│     - SSH protocol (encrypted)                             │
│     - Paramiko AutoAddPolicy (current limitation)          │
│     - No host key verification (current limitation)        │
├─────────────────────────────────────────────────────────────┤
│  4. Network Layer                                          │
│     - TCP port 22 (or custom port)                         │
│     - Firewall rules (server-side)                         │
└─────────────────────────────────────────────────────────────┘
```

### Security Considerations

1. **Password Storage:**
   - Current: Plain text in YAML
   - Risk: File system compromise
   - Mitigation: File permissions, environment variables
   - Future: Encryption, SSH keys

2. **Host Verification:**
   - Current: AutoAddPolicy (no verification)
   - Risk: Man-in-the-middle attacks
   - Mitigation: Manual verification
   - Future: Known hosts file support

3. **Command Injection:**
   - Current: Basic validation
   - Risk: Malicious command execution
   - Mitigation: Input sanitization, parameter escaping
   - Future: Command whitelisting

4. **Audit Trail:**
   - Current: Server-side logging only
   - Risk: No client-side audit trail
   - Mitigation: Monitor server logs
   - Future: Client-side audit logging

---

## Performance Considerations

### Performance Characteristics

| Operation | Typical Time | Bottleneck |
|-----------|--------------|------------|
| **Connection Setup** | 1-2 seconds | Network latency, SSH handshake |
| **Command Execution** | <1 second | Command complexity |
| **File Transfer** | Variable | Network bandwidth, file size |
| **GPU Query** | <1 second | nvidia-smi execution |
| **System Info** | 1-2 seconds | Multiple command executions |

### Optimization Strategies

1. **Connection Reuse:**
   - Current: New connection per operation
   - Future: Connection pooling

2. **Parallel Execution:**
   - Current: Sequential operations
   - Future: Async/await support

3. **Caching:**
   - Current: No caching
   - Future: Cache system info, GPU status

4. **Batch Operations:**
   - Current: Single commands
   - Future: Batch command execution

### Resource Management

```python
# Current: Explicit cleanup
ssh = get_ssh_connection(username, host, password)
try:
    result = ssh.execute_command(command)
finally:
    ssh.close()

# Alternative: Context manager
with SSHManager(host, username, password) as ssh:
    result = ssh.execute_command(command)
```

---

## Scalability

### Current Limitations

1. **Single Connection:** One connection per operation
2. **No Connection Pooling:** New connection each time
3. **Synchronous Operations:** Blocking execution
4. **Single Server:** Direct connection to one server at a time

### Future Scalability Enhancements

1. **Connection Pooling:**
```python
class SSHConnectionPool:
    def __init__(self, max_connections=5):
        self.pool = {}
        self.max_connections = max_connections

    def get_connection(self, host, username):
        # Reuse existing connection
        pass

    def release_connection(self, host, username):
        # Return connection to pool
        pass
```

2. **Async Operations:**
```python
@mcp.tool()
async def ssh_execute_async(username: str, command: str,
                            host: str = None, password: str = None):
    async with SSHManagerAsync(host, username, password) as ssh:
        return await ssh.execute_command_async(command)
```

3. **Multi-Server Operations:**
```python
@mcp.tool()
def ssh_execute_multiple(servers: List[Dict], command: str):
    """Execute command on multiple servers in parallel"""
    pass
```

4. **Load Balancing:**
```python
class SSHLoadBalancer:
    def __init__(self, servers: List[str]):
        self.servers = servers
        self.current_index = 0

    def get_next_server(self) -> str:
        server = self.servers[self.current_index]
        self.current_index = (self.current_index + 1) % len(self.servers)
        return server
```

---

## Conclusion

The SSH MCP Server architecture follows clean design principles with clear separation of concerns. The three-tier architecture (MCP Layer, Business Logic Layer, Configuration Layer) provides a solid foundation for current functionality and future enhancements.

### Strengths

1. **Clear separation of concerns**
2. **Reusable components**
3. **Multiple interfaces (CLI, MCP)**
4. **Structured, validated output**
5. **Resource management with context managers**

### Areas for Improvement

1. **Security:** Password encryption, host key verification
2. **Performance:** Connection pooling, async operations
3. **Scalability:** Multi-server support, load balancing
4. **Observability:** Comprehensive logging, metrics

### Future Directions

1. **SSH Key Authentication**
2. **Async/Await Support**
3. **Connection Pooling**
4. **Comprehensive Audit Logging**
5. **Multi-Server Batch Operations**
6. **Advanced File Operations**
7. **Tunneling and Port Forwarding**

---

**Document Version:** 1.0
**Last Updated:** 2025-03-10
**Maintainer:** SSH MCP Server Team
