# SSH MCP Architecture Analysis

## Overview

The SSH Remote Tool is a well-architected Python system that provides multiple interfaces for SSH management, with a Model Context Protocol (MCP) server integration for Claude Desktop. The architecture cleanly separates concerns between core SSH functionality, configuration management, and user interfaces.

## FastMCP Server Creation

The FastMCP server is created in a straightforward manner:

```python
from mcp.server import FastMCP
from ssh_manager import SSHManager
from config import ConfigManager
from pydantic import BaseModel, Field

# Initialize config manager
config_manager = ConfigManager()

# Create MCP server with FastMCP
mcp = FastMCP("SSH Remote Tool")
```

Key aspects of FastMCP integration:
- **Server Name**: "SSH Remote Tool" identifies the server
- **Transport**: Uses stdio transport for Claude Desktop communication (`mcp.run(transport="stdio")`)
- **Tool Registration**: Uses `@mcp.tool()` decorators to register functions as MCP tools
- **No Async**: The implementation is synchronous, not using FastMCP's async capabilities

## @mcp.tool() Decorator Pattern

The `@mcp.tool()` decorator is used to register functions as MCP tools:

```python
@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None, password: str = None) -> CommandResult:
    """Execute a command on remote SSH server

    Args:
        username: SSH username (must match saved config or provide host)
        command: Command to execute
        host: Remote host IP or hostname (optional if username is saved)
        password: SSH password (optional if saved in config)

    Returns:
        CommandResult with exit code, stdout, and stderr
    """
```

Key patterns:
- **Type Hints**: Functions use type hints for parameters and return values
- **Optional Parameters**: `host` and `password` are optional when credentials are saved in config
- **Structured Return**: Returns Pydantic models for structured output
- **Error Handling**: Uses try/finally blocks for resource cleanup
- **Documentation**: Comprehensive docstrings with parameter descriptions

## Pydantic Model Structuring

The system uses Pydantic BaseModel classes for structured output:

```python
class CommandResult(BaseModel):
    """Result of SSH command execution"""
    success: bool = Field(description="Whether the command succeeded")
    exit_code: int = Field(description="Process exit code")
    stdout: str = Field(description="Standard output")
    stderr: str = Field(description="Standard error output")

class GPUInfo(BaseModel):
    """GPU information from nvidia-smi"""
    name: str = Field(description="GPU name")
    memory_total_mb: int = Field(description="Total memory in MB")
    memory_used_mb: int = Field(description="Used memory in MB")
    memory_free_mb: int = Field(description="Free memory in MB")
    utilization_percent: int = Field(description="GPU utilization percentage")
    temperature_c: int = Field(description="GPU temperature in Celsius")
```

Key features:
- **Field Descriptions**: Each field includes a description for documentation
- **Type Safety**: Strong typing with automatic validation
- **Serialization**: Automatic JSON serialization for MCP transport
- **Consistent Structure**: All results follow a predictable pattern

## Connection Management Pattern

The connection management follows a factory pattern with centralized configuration lookup:

```python
def get_ssh_connection(username: str, host: str = None, password: str = None, port: int = 22) -> SSHManager:
    """Get or create SSH connection"""
    # If host not provided, try to find from config
    if not host:
        for name, info in config_manager.list_hosts().items():
            if info['username'] == username:
                host = info['host']
                port = info.get('port', 22)
                if not password:
                    password = info.get('password')
                break

    if not host:
        raise ValueError(f"No host found for username {username}. Please provide host parameter.")

    if not password:
        raise ValueError(f"No password saved for {username}@{host}. Please provide password parameter.")

    return SSHManager(host, username, password, port)
```

The SSHManager class provides:
- **Context Manager**: Supports `with` statements for automatic cleanup
- **Connection Lifecycle**: Manual connect/close methods with try/finally
- **Multiple Operations**: Command execution, file transfer, directory operations
- **Error Handling**: Specific exception handling for different failure scenarios

## Error Handling Patterns

### 1. Connection Errors
```python
def connect(self, timeout: int = 10) -> Tuple[bool, str]:
    try:
        self.client = paramiko.SSHClient()
        self.client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        self.client.connect(...)
        return True, f"Connected to {self.host}"
    except socket.timeout:
        return False, f"Connection timeout to {self.host}:{self.port}"
    except paramiko.AuthenticationException:
        return False, f"Authentication failed for {self.username}@{self.host}"
    except paramiko.SSHException as e:
        return False, f"SSH error: {str(e)}"
    except Exception as e:
        return False, f"Connection error: {str(e)}"
```

### 2. Resource Cleanup
```python
@mcp.tool()
def ssh_execute(username: str, command: str, host: str = None, password: str = None) -> CommandResult:
    ssh = get_ssh_connection(username, host, password)

    try:
        ssh.connect()
        exit_code, stdout, stderr = ssh.execute_command(command)
        return CommandResult(...)
    finally:
        ssh.close()  # Always close connection
```

### 3. Tool-Specific Error Handling
- **GPU Status**: Checks for nvidia-smi availability and CSV parsing
- **File Operations**: Specific handling for FileNotFoundError and PermissionError
- **Rsync**: Comprehensive timeout and subprocess error handling

## Configuration Management

The ConfigManager class handles persistent storage:

```python
class ConfigManager:
    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(Path.home(), '.ssh-remote', 'config.yaml')
        self.config_path = config_path
        self.config_dir = os.path.dirname(config_path)
        self.config = {}
        self._ensure_config_dir()  # Auto-create directory
        self.load()

    def add_host(self, name: str, host: str, username: str, password: str = None, port: int = 22):
        self.config['hosts'][name] = {
            'host': host,
            'username': username,
            'port': port
        }
        if password:
            self.config['hosts'][name]['password'] = password
        self.save()  # Auto-save on modification
```

Key features:
- **YAML Storage**: Human-readable configuration format
- **Auto Directory Creation**: Ensures config directory exists
- **Host Management**: Store multiple host configurations
- **Script Storage**: Save command sequences for reuse

## Patterns to Replicate for Testing Tool

### 1. Layered Architecture
```
┌─────────────────────────────────────────────────────────────┐
│                    MCP Server Layer                        │
│                 (testing_mcp_server.py)                     │
├─────────────────────────────────────────────────────────────┤
│  @mcp.tool() Decorators │ FastMCP Framework │ Pydantic Models│
│  - navigate_to          │ - stdio transport │ - ActionResult │
│  - click_element       │ - Tool registration│ - ElementInfo  │
│  - fill_form           │ - Error handling  │ - TestResult   │
│  - wait_for            │                   │ - SuiteResult  │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                 Playwright Manager Layer                     │
│                 (playwright_manager.py)                     │
├─────────────────────────────────────────────────────────────┤
│  Playwright Wrapper │ Context Manager │ Browser Operations   │
│  - browser()        │ - __enter__     │ - screenshot()       │
│  - page()           │ - __exit__      │ - wait_for_element() │
│  - goto()           │ Auto-close     │ - fill()            │
│  - close()          │                 │ - click()           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  Configuration Layer                        │
│                   (test_config.py)                          │
├─────────────────────────────────────────────────────────────┤
│  YAML Storage │ Site Management │ Test Script Storage       │
│  - ~/.testing-tool/config.yaml │ - add_site()   │ - add_test()│
│  - load/save() │ - get_site()   │ - get_test()              │
│  - Auto-create dir │ - list_sites() │ - list_tests()          │
│  - Credentials mgmt │ - remove_site()│                          │
└─────────────────────────────────────────────────────────────┘
```

### 2. Pydantic Models for Testing
```python
class ActionResult(BaseModel):
    success: bool = Field(description="Whether the action succeeded")
    screenshot_path: str = Field(description="Path to screenshot taken")
    console_logs: list[str] = Field(description="Console log entries")
    network_requests: list[dict] = Field(description="Network requests made")
    execution_time: float = Field(description="Execution time in seconds")

class ElementInfo(BaseModel):
    selector: str = Field(description="Element selector")
    text: str = Field(description="Element text content")
    visible: bool = Field(description="Whether element is visible")
    enabled: bool = Field(description="Whether element is enabled")

class TestResult(BaseModel):
    test_name: str = Field(description="Test name")
    passed: bool = Field(description="Whether test passed")
    steps: list[dict] = Field(description="Test steps with results")
    error_message: str = Field(description="Error message if failed")
    screenshots: list[str] = Field(description="Paths to screenshots")
```

### 3. Connection Management for Browser
```python
class PlaywrightManager:
    def __init__(self, url: str, headless: bool = False):
        self.url = url
        self.headless = headless
        self.browser = None
        self.page = None
        self.context = None

    def connect(self, timeout: int = 30):
        """Initialize browser and navigate to URL"""
        from playwright.sync_api import sync_playwright
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch(headless=self.headless)
        self.context = self.browser.new_context()
        self.page = self.context.new_page()
        self.page.goto(self.url, timeout=timeout * 1000)

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self):
        self.close()

    def close(self):
        """Clean up browser resources"""
        if self.page:
            self.page.close()
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if hasattr(self, 'playwright'):
            self.playwright.stop()
```

### 4. Tool Registration Pattern
```python
@mcp.tool()
def navigate_to(url: str) -> ActionResult:
    """Navigate to a URL and capture page state"""
    playwright = get_playwright_connection()

    try:
        with playwright:
            playwright.page.goto(url)
            screenshot_path = f"/tmp/screenshot_{int(time.time())}.png"
            playwright.page.screenshot(path=screenshot_path)

            # Get console logs
            console_logs = playwright.page.evaluate_on_new_document("() => window.console.log")

            # Get network requests
            network_requests = playwright.page.evaluate_on_new_document("() => window.performance.getEntriesByType('resource')")

            return ActionResult(
                success=True,
                screenshot_path=screenshot_path,
                console_logs=console_logs,
                network_requests=network_requests,
                execution_time=2.5
            )
    except Exception as e:
        return ActionResult(
            success=False,
            screenshot_path="",
            console_logs=[],
            network_requests=[],
            execution_time=0,
            error_message=str(e)
        )
```

### 5. Error Handling for Testing
```python
@mcp.tool()
def click_element(selector: str) -> ActionResult:
    """Click an element on the page"""
    playwright = get_playwright_connection()

    try:
        with playwright:
            # Wait for element to be visible and enabled
            element = playwright.page.wait_for_selector(selector, state="visible", timeout=10000)
            if not element.is_enabled():
                return ActionResult(success=False, error_message="Element is not enabled")

            element.click()
            screenshot_path = f"/tmp/click_{int(time.time())}.png"
            playwright.page.screenshot(path=screenshot_path)

            return ActionResult(
                success=True,
                screenshot_path=screenshot_path,
                console_logs=[],
                network_requests=[],
                execution_time=1.0
            )
    except Exception as e:
        return ActionResult(
            success=False,
            error_message=f"Failed to click element: {str(e)}",
            screenshot_path="",
            console_logs=[],
            network_requests=[],
            execution_time=0
        )
```

### 6. Configuration Management for Testing
```python
class TestConfigManager:
    def __init__(self):
        self.config_path = os.path.join(Path.home(), '.testing-tool', 'config.yaml')
        self.config_dir = os.path.dirname(self.config_path)
        self.config = {'sites': {}, 'tests': {}}
        self._ensure_config_dir()
        self.load()

    def add_site(self, name: str, url: str, credentials: dict = None):
        """Add a site configuration"""
        self.config['sites'][name] = {
            'url': url,
            'credentials': credentials or {}
        }
        self.save()

    def get_site(self, name: str) -> Optional[dict]:
        """Get site configuration by name"""
        return self.config.get('sites', {}).get(name)

    def add_test(self, name: str, site: str, steps: list):
        """Add a test configuration"""
        self.config['tests'][name] = {
            'site': site,
            'steps': steps
        }
        self.save()

    def get_test(self, name: str) -> Optional[dict]:
        """Get test configuration by name"""
        return self.config.get('tests', {}).get(name)
```

## Key Architectural Strengths

1. **Clean Separation**: Each layer has distinct responsibilities
2. **Type Safety**: Pydantic models ensure structured, validated output
3. **Resource Management**: Context managers handle cleanup automatically
4. **Configuration Flexibility**: YAML-based configuration with auto-save
5. **Error Resilience**: Comprehensive error handling at all levels
6. **Tool Registration**: Simple decorator pattern for adding new tools

## Implementation Recommendations

1. **Use Async**: FastMCP supports async - consider async/await for better performance
2. **Connection Pooling**: Reuse browser contexts for multiple operations
3. **Logging**: Add structured logging for debugging
4. **Timeout Configuration**: Make timeouts configurable per operation
5. **Element Locators**: Support multiple selector strategies (CSS, XPath, etc.)
6. **Test Assertions**: Built-in assertion methods for common testing patterns
7. **Screenshots**: Automatic screenshot on failures for debugging
8. **Network Monitoring**: Capture and analyze network requests during testing

This architecture provides an excellent foundation for a Playwright-based testing tool that integrates seamlessly with Claude Desktop through MCP.