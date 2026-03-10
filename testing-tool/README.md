# Testing MCP Tool

A powerful Python MCP server for automated web application testing using Playwright browser automation.

## Features

- **Authentication Testing** - Test login flows and session management
- **Page Discovery** - Automatically discover all pages and endpoints
- **Page Analysis** - Analyze forms, modals, pagination, tables, and more
- **CRUD Testing** - Automated Create, Read, Update, Delete operation testing
- **Test Suite Execution** - Run complete test suites with detailed reports
- **Screenshot & Video Capture** - Visual evidence of test execution
- **Console Log Collection** - JavaScript error detection
- **Network Monitoring** - Capture and analyze network requests

## Installation

1. Navigate to the project directory:
```bash
cd testing-tool
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Install Playwright browsers:
```bash
playwright install
```

## Configuration

Configuration is stored in `~/.testing-tool/config.yaml`:

```yaml
sites:
  myapp:
    url: https://example.com
    login_url: https://example.com/login
    default_user: test_user

test_data:
  users:
    test_user:
      username: tester
      password: test123
    admin:
      username: admin
      password: admin123

browsers:
  - chromium
  - firefox
  - webkit

default_timeout: 30000
headless: true
screenshot_on_failure: true
```

## MCP Tools

The server provides 8 tools for Claude Desktop:

1. **testing_auth_test** - Test login/authentication flows
2. **testing_discover_pages** - Discover all pages and endpoints
3. **testing_analyze_page** - Analyze page structure
4. **testing_crud_create** - Test create operations
5. **testing_crud_read** - Test read operations
6. **testing_crud_update** - Test update operations
7. **testing_crud_delete** - Test delete operations
8. **testing_run_suite** - Run complete test suite

## Usage with Claude Desktop

Add to your Claude Desktop config (`%APPDATA%\Claude\claude_desktop_config.json`):

```json
{
  "mcpServers": {
    "testing": {
      "command": "python",
      "args": ["C:\\Users\\ASK 1\\Documents\\yousef\\claude-tool\\testing-tool\\testing_mcp_server.py"]
    }
  }
}
```

## Architecture

The tool follows the same patterns as the SSH MCP tool:

- **FastMCP Server** - MCP protocol integration
- **PlaywrightManager** - Browser connection management (like SSHManager)
- **TestConfigManager** - YAML configuration (like ConfigManager)
- **Pydantic Models** - Structured output for all results

## Project Structure

```
testing-tool/
├── testing_mcp_server.py    # MCP server with 8 tools
├── playwright_manager.py     # Core browser manager
├── test_config.py            # Configuration management
├── models/                   # Pydantic models
│   ├── test_results.py
│   ├── page_info.py
│   ├── auth_models.py
│   └── crud_models.py
├── requirements.txt
├── setup.py
└── README.md
```

## Examples

### Test Authentication

```python
# In Claude Desktop:
"testing_auth_test for site myapp with username test_user"
```

### Analyze Page Structure

```python
"testing_analyze_page https://example.com/users"
```

### Run Test Suite

```python
"testing_run_suite for myapp with tests auth, crud_users"
```

## Development Status

✅ Core implementation complete
- MCP Server with 8 tools
- Pydantic models for structured output
- Configuration management
- Browser manager

🚧 Additional features planned:
- Report generation (HTML/JSON)
- Advanced CRUD testing
- API endpoint discovery
- Parallel test execution

## License

MIT License - Feel free to use and modify.
