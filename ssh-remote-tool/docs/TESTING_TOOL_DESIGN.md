# Testing MCP Tool - Complete Design Document

## Executive Summary

This document outlines the complete architecture for a new Testing MCP Tool that provides automated web application testing capabilities through Model Context Protocol (MCP) integration with Claude Desktop. The tool leverages Playwright for browser automation and follows the same architectural patterns established by the SSH Remote Tool.

## Table of Contents

1. [Overview](#overview)
2. [Architecture](#architecture)
3. [File Structure](#file-structure)
4. [Core Components](#core-components)
5. [Pydantic Models](#pydantic-models)
6. [MCP Tools](#mcp-tools)
7. [Configuration Management](#configuration-management)
8. [Error Handling](#error-handling)
9. [Browser Session Management](#browser-session-management)
10. [Testing Strategy](#testing-strategy)

---

## Overview

The Testing MCP Tool provides comprehensive web application testing capabilities through 8 specialized tools:

1. **testing_auth_test** - Test login/authentication flows
2. **testing_discover_pages** - Discover all pages and endpoints
3. **testing_analyze_page** - Analyze page structure (forms, modals, pagination, etc.)
4. **testing_crud_create** - Test create operations
5. **testing_crud_read** - Test read operations
6. **testing_crud_update** - Test update operations
7. **testing_crud_delete** - Test delete operations
8. **testing_run_suite** - Run complete test suite and generate report

### Key Features

- **Automated Browser Control**: Playwright-based browser automation
- **Intelligent Element Discovery**: Automatic detection of forms, buttons, links, modals
- **CRUD Testing**: Automated Create, Read, Update, Delete operation testing
- **Screenshot & Video Capture**: Visual evidence of test execution
- **Network Monitoring**: Capture and analyze network requests
- **Console Log Collection**: JavaScript error detection and logging
- **Structured Reporting**: Comprehensive test reports with actionable insights
- **Session Persistence**: Reusable browser sessions across multiple tests

---

## Architecture

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interfaces                            │
├─────────────────────────────────────────────────────────────┤
│  Testing CLI │  Quick Tests │  Interactive Shell │  Reports │
│  - Full suite  │  - Single   │  - Live debugging  │  - HTML   │
│  - Scripts     │  - Quick    │  - Session replay  │  - JSON   │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      MCP Server Layer                        │
│                 (testing_mcp_server.py)                      │
├─────────────────────────────────────────────────────────────┤
│  @mcp.tool() Decorators │ FastMCP Framework │ Pydantic Models│
│  - testing_auth_test     │ - stdio transport │ - TestResult  │
│  - testing_discover_pages│ - Tool registration│ - PageInfo   │
│  - testing_analyze_page │ - Error handling  │ - CRUDResult  │
│  - testing_crud_*       │                   │ - SuiteReport │
│  - testing_run_suite    │                   │              │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                   Core Browser Manager                       │
│                 (playwright_manager.py)                      │
├─────────────────────────────────────────────────────────────┤
│  Playwright Wrapper │ Context Manager │ Element Operations  │
│  - connect()        │ - __enter__     │ - click()          │
│  - navigate()       │ - __exit__      │ - fill()           │
│  - screenshot()     │ Auto-close      │ - select()         │
│  - get_page()       │                 │ - wait_for()       │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│              Testing Engine & Analyzers                      │
│              (testing_engine.py)                             │
├─────────────────────────────────────────────────────────────┤
│  Test Execution │ Page Analysis │ CRUD Operations           │
│  - run_test()   │ - analyze()   │ - test_create()          │
│  - discover()   │ - find_forms()│ - test_read()            │
│  - capture()    │ - find_modals│ - test_update()           │
│  - validate()   │ - find_links │ - test_delete()           │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                  Configuration Layer                         │
│                   (test_config.py)                           │
├─────────────────────────────────────────────────────────────┤
│  YAML Storage │ Site Management │ Test Configuration         │
│  - ~/.testing-tool/config.yaml │ - add_site() │ - add_test()│
│  - load/save() │ - get_site()   │ - get_test()             │
│  - Auto-create │ - list_sites() │ - list_tests()           │
│  - Credentials │ - remove_site()│                          │
└─────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                    Playwright Library                        │
│                   (External Dependency)                      │
├─────────────────────────────────────────────────────────────┤
│  Browser Automation │ Element Selectors │ Network Monitoring│
│  - Chromium/WebKit  │ - CSS/XPath      │ - Request capture │
│  - Firefox          │ - Text/Role      │ - Response analysis│
│  - Mobile emulation │ - Accessibility  │ - WebSocket       │
└─────────────────────────────────────────────────────────────┘
```

### Design Principles

1. **Separation of Concerns**: Clear boundaries between browser control, test logic, and configuration
2. **Resource Safety**: Context managers for automatic cleanup
3. **Type Safety**: Pydantic models for all data structures
4. **Error Recovery**: Comprehensive error handling with retry logic
5. **Extensibility**: Plugin-based architecture for custom test types
6. **Performance**: Connection pooling and caching for efficient execution

---

## File Structure

```
testing-tool/
├── testing_mcp_server.py      # MCP server with 8 testing tools
├── playwright_manager.py       # Core browser connection and control
├── testing_engine.py           # Test execution and analysis logic
├── test_config.py              # Configuration management
├── models/
│   ├── __init__.py
│   ├── test_results.py         # Pydantic models for test results
│   ├── page_info.py            # Page structure models
│   ├── auth_models.py          # Authentication testing models
│   └── crud_models.py          # CRUD testing models
├── analyzers/
│   ├── __init__.py
│   ├── page_analyzer.py        # Page structure analysis
│   ├── form_analyzer.py        # Form detection and analysis
│   ├── modal_analyzer.py       # Modal/dialog detection
│   └── link_analyzer.py        # Link and navigation analysis
├── testers/
│   ├── __init__.py
│   ├── auth_tester.py          # Authentication testing
│   ├── crud_tester.py          # CRUD operation testing
│   └── suite_runner.py         # Test suite execution
├── utils/
│   ├── __init__.py
│   ├── element_helpers.py      # Element location and interaction
│   ├── network_monitor.py      # Network request/response capture
│   ├── console_logger.py       # Console log collection
│   ├── screenshot_manager.py   # Screenshot and video capture
│   └── retry_handler.py        # Retry logic with exponential backoff
├── cli/
│   ├── __init__.py
│   ├── test_cli.py             # Full-featured CLI
│   ├── quick_test.py           # Quick test commands
│   └── interactive_shell.py    # Interactive testing shell
├── reporting/
│   ├── __init__.py
│   ├── report_generator.py     # Test report generation
│   ├── html_template.py        # HTML report templates
│   └── json_export.py          # JSON export functionality
├── tests/
│   ├── __init__.py
│   ├── test_playwright_manager.py
│   ├── test_testing_engine.py
│   ├── test_mcp_server.py
│   └── integration/
│       ├── test_auth_flows.py
│       ├── test_crud_operations.py
│       └── test_page_discovery.py
├── config/
│   └── default_config.yaml     # Default configuration
├── requirements.txt            # Python dependencies
├── setup.py                    # Package setup
└── README.md                   # Documentation
```

---

## Core Components

### 1. PlaywrightManager (`playwright_manager.py`)

The core browser connection and control class, analogous to `SSHManager`.

```python
#!/usr/bin/env python3
"""
Playwright Manager - Core browser connection and control
"""

from playwright.sync_api import Browser, Page, BrowserContext
from typing import Optional, List, Dict, Any
from pathlib import Path
import time


class PlaywrightManager:
    """Manages browser connections and page interactions"""

    def __init__(
        self,
        url: str,
        headless: bool = True,
        browser_type: str = "chromium",
        viewport: Dict[str, int] = None,
        user_agent: str = None,
        timeout: int = 30000
    ):
        """
        Initialize Playwright manager

        Args:
            url: Target URL
            headless: Run browser in headless mode
            browser_type: chromium, firefox, or webkit
            viewport: Viewport dimensions {'width': 1920, 'height': 1080}
            user_agent: Custom user agent string
            timeout: Default timeout in milliseconds
        """
        self.url = url
        self.headless = headless
        self.browser_type = browser_type
        self.viewport = viewport or {'width': 1920, 'height': 1080}
        self.user_agent = user_agent
        self.timeout = timeout

        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    def connect(self) -> tuple[bool, str]:
        """
        Establish browser connection and navigate to URL

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            from playwright.sync_api import sync_playwright

            self.playwright = sync_playwright().start()

            # Select browser type
            browser_launcher = {
                'chromium': self.playwright.chromium,
                'firefox': self.playwright.firefox,
                'webkit': self.playwright.webkit
            }.get(self.browser_type, self.playwright.chromium)

            # Launch browser
            self.browser = browser_launcher.launch(
                headless=self.headless,
                args=['--no-sandbox', '--disable-setuid-sandbox']
            )

            # Create context with custom settings
            self.context = self.browser.new_context(
                viewport=self.viewport,
                user_agent=self.user_agent,
                ignore_https_errors=True
            )

            # Create page
            self.page = self.context.new_page()
            self.page.set_default_timeout(self.timeout)

            # Navigate to URL
            self.page.goto(self.url, wait_until='networkidle')

            return True, f"Connected to {self.url}"

        except Exception as e:
            return False, f"Connection error: {str(e)}"

    def navigate(self, url: str, wait_until: str = "networkidle") -> tuple[bool, str]:
        """
        Navigate to a specific URL

        Args:
            url: Target URL
            wait_until: domcontentloaded, load, networkidle

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            self.page.goto(url, wait_until=wait_until)
            return True, f"Navigated to {url}"
        except Exception as e:
            return False, f"Navigation error: {str(e)}"

    def screenshot(self, path: str, full_page: bool = False) -> tuple[bool, str]:
        """
        Capture screenshot of current page

        Args:
            path: Output file path
            full_page: Capture full scrollable page

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            self.page.screenshot(path=path, full_page=full_page)
            return True, f"Screenshot saved to {path}"
        except Exception as e:
            return False, f"Screenshot error: {str(e)}"

    def execute_script(self, script: str) -> Any:
        """Execute JavaScript in page context"""
        return self.page.evaluate(script)

    def wait_for_selector(self, selector: str, timeout: int = None) -> bool:
        """Wait for element to appear"""
        try:
            self.page.wait_for_selector(selector, timeout=timeout or self.timeout)
            return True
        except:
            return False

    def get_console_logs(self) -> List[Dict[str, Any]]:
        """Get captured console logs"""
        # Implementation requires console log listener setup
        return []

    def get_network_requests(self) -> List[Dict[str, Any]]:
        """Get captured network requests"""
        # Implementation requires network listener setup
        return []

    def close(self):
        """Close browser and cleanup resources"""
        try:
            if self.page:
                self.page.close()
            if self.context:
                self.context.close()
            if self.browser:
                self.browser.close()
            if self.playwright:
                self.playwright.stop()
        except:
            pass

    def __enter__(self):
        """Context manager entry"""
        success, msg = self.connect()
        if not success:
            raise ConnectionError(msg)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
```

### 2. TestingEngine (`testing_engine.py`)

Core test execution and analysis logic.

```python
#!/usr/bin/env python3
"""
Testing Engine - Core test execution and analysis
"""

from typing import List, Dict, Any, Optional
from playwright_manager import PlaywrightManager
from models.page_info import PageInfo, FormInfo, ModalInfo, LinkInfo
from analyzers.page_analyzer import PageAnalyzer
from analyzers.form_analyzer import FormAnalyzer
from analyzers.modal_analyzer import ModalAnalyzer
from analyzers.link_analyzer import LinkAnalyzer
from utils.screenshot_manager import ScreenshotManager
from utils.network_monitor import NetworkMonitor
from utils.console_logger import ConsoleLogger


class TestingEngine:
    """Main testing engine for web application testing"""

    def __init__(
        self,
        url: str,
        headless: bool = True,
        screenshot_dir: str = "./screenshots",
        video_dir: str = "./videos"
    ):
        """
        Initialize testing engine

        Args:
            url: Target application URL
            headless: Run browser in headless mode
            screenshot_dir: Directory for screenshots
            video_dir: Directory for video recordings
        """
        self.url = url
        self.headless = headless
        self.screenshot_dir = screenshot_dir
        self.video_dir = video_dir

        self.browser: Optional[PlaywrightManager] = None
        self.page_analyzer = PageAnalyzer()
        self.form_analyzer = FormAnalyzer()
        self.modal_analyzer = ModalAnalyzer()
        self.link_analyzer = LinkAnalyzer()
        self.screenshot_mgr = ScreenshotManager(screenshot_dir)
        self.network_monitor = NetworkMonitor()
        self.console_logger = ConsoleLogger()

    def start_session(self) -> tuple[bool, str]:
        """Start browser session"""
        self.browser = PlaywrightManager(self.url, self.headless)
        success, message = self.browser.connect()

        if success:
            # Setup monitoring
            self.network_monitor.attach(self.browser.page)
            self.console_logger.attach(self.browser.page)

        return success, message

    def discover_pages(self, max_depth: int = 2, max_pages: int = 50) -> List[str]:
        """
        Discover all pages and endpoints in the application

        Args:
            max_depth: Maximum crawl depth
            max_pages: Maximum pages to discover

        Returns:
            List of discovered URLs
        """
        discovered = set()
        to_visit = [(self.url, 0)]

        while to_visit and len(discovered) < max_pages:
            current_url, depth = to_visit.pop(0)

            if current_url in discovered or depth > max_depth:
                continue

            try:
                self.browser.navigate(current_url)
                discovered.add(current_url)

                # Analyze page for links
                links = self.link_analyzer.find_links(self.browser.page)
                for link in links:
                    if link.url not in discovered and link.is_internal:
                        to_visit.append((link.url, depth + 1))

            except Exception as e:
                print(f"Error discovering {current_url}: {e}")

        return list(discovered)

    def analyze_page(self) -> PageInfo:
        """
        Analyze current page structure

        Returns:
            PageInfo with forms, modals, links, pagination
        """
        forms = self.form_analyzer.find_forms(self.browser.page)
        modals = self.modal_analyzer.find_modals(self.browser.page)
        links = self.link_analyzer.find_links(self.browser.page)
        pagination = self.page_analyzer.find_pagination(self.browser.page)

        return PageInfo(
            url=self.browser.page.url,
            title=self.browser.page.title(),
            forms=forms,
            modals=modals,
            links=links,
            pagination=pagination,
            has_search=self.page_analyzer.has_search(self.browser.page),
            has_filters=self.page_analyzer.has_filters(self.browser.page)
        )

    def close(self):
        """Close browser session"""
        if self.browser:
            self.browser.close()
```

### 3. TestConfigManager (`test_config.py`)

Configuration management for test sites and credentials.

```python
#!/usr/bin/env python3
"""
Test Configuration Manager
"""

import yaml
import os
from pathlib import Path
from typing import Optional, Dict, Any, List


class TestConfigManager:
    """Manages test configurations for different sites"""

    def __init__(self, config_path: str = None):
        if config_path is None:
            config_path = os.path.join(Path.home(), '.testing-tool', 'config.yaml')
        self.config_path = config_path
        self.config_dir = os.path.dirname(config_path)
        self.config: Dict[str, Any] = {}
        self._ensure_config_dir()
        self.load()

    def _ensure_config_dir(self):
        """Create config directory if it doesn't exist"""
        if not os.path.exists(self.config_dir):
            os.makedirs(self.config_dir)

    def load(self):
        """Load configuration from file"""
        if os.path.exists(self.config_path):
            with open(self.config_path, 'r') as f:
                self.config = yaml.safe_load(f) or {}
        else:
            self.config = {'sites': {}, 'test_suites': {}}

    def save(self):
        """Save configuration to file"""
        with open(self.config_path, 'w') as f:
            yaml.dump(self.config, f, default_flow_style=False)

    def add_site(
        self,
        name: str,
        url: str,
        login_url: str = None,
        credentials: Dict[str, str] = None,
        test_config: Dict[str, Any] = None
    ):
        """Add or update a site configuration"""
        self.config['sites'][name] = {
            'url': url,
            'login_url': login_url or url,
        }

        if credentials:
            self.config['sites'][name]['credentials'] = credentials

        if test_config:
            self.config['sites'][name]['test_config'] = test_config

        self.save()

    def get_site(self, name: str) -> Optional[Dict[str, Any]]:
        """Get site configuration by name"""
        return self.config.get('sites', {}).get(name)

    def list_sites(self) -> Dict[str, Dict[str, Any]]:
        """List all configured sites"""
        return self.config.get('sites', {})

    def remove_site(self, name: str) -> bool:
        """Remove a site configuration"""
        if name in self.config.get('sites', {}):
            del self.config['sites'][name]
            self.save()
            return True
        return False

    def add_test_suite(self, name: str, tests: List[Dict[str, Any]]):
        """Add a test suite configuration"""
        if 'test_suites' not in self.config:
            self.config['test_suites'] = {}
        self.config['test_suites'][name] = tests
        self.save()

    def get_test_suite(self, name: str) -> Optional[List[Dict[str, Any]]]:
        """Get test suite by name"""
        return self.config.get('test_suites', {}).get(name)
```

---

## Pydantic Models

### Test Results (`models/test_results.py`)

```python
#!/usr/bin/env python3
"""
Pydantic models for test results
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class ActionResult(BaseModel):
    """Result of a single action"""
    success: bool = Field(description="Whether the action succeeded")
    action: str = Field(description="Action performed")
    element: str = Field(description="Element interacted with")
    screenshot_path: Optional[str] = Field(description="Path to screenshot", default=None)
    error: Optional[str] = Field(description="Error message if failed", default=None)
    execution_time_ms: int = Field(description="Execution time in milliseconds")


class TestResult(BaseModel):
    """Result of a single test"""
    test_name: str = Field(description="Name of the test")
    success: bool = Field(description="Whether the test passed")
    steps: List[ActionResult] = Field(description="Test steps executed")
    start_time: datetime = Field(description="Test start time")
    end_time: datetime = Field(description="Test end time")
    duration_seconds: float = Field(description="Test duration in seconds")
    screenshots: List[str] = Field(description="Paths to screenshots", default_factory=list)
    console_errors: List[str] = Field(description="Console errors detected", default_factory=list)
    network_errors: List[str] = Field(description="Network errors detected", default_factory=list)
    error_message: Optional[str] = Field(description="Error message if failed", default=None)


class SuiteReport(BaseModel):
    """Report for a complete test suite"""
    suite_name: str = Field(description="Name of the test suite")
    site_url: str = Field(description="Base URL of tested site")
    start_time: datetime = Field(description="Suite start time")
    end_time: datetime = Field(description="Suite end time")
    total_tests: int = Field(description="Total number of tests")
    passed_tests: int = Field(description="Number of passed tests")
    failed_tests: int = Field(description="Number of failed tests")
    test_results: List[TestResult] = Field(description="Individual test results")
    summary: str = Field(description="Executive summary of results")
    recommendations: List[str] = Field(description="Recommendations for improvements")
    coverage_metrics: Dict[str, float] = Field(description="Test coverage metrics", default_factory=dict)


class ValidationResult(BaseModel):
    """Result of validation check"""
    check_type: str = Field(description="Type of validation performed")
    passed: bool = Field(description="Whether validation passed")
    expected: Any = Field(description="Expected value")
    actual: Any = Field(description="Actual value")
    message: str = Field(description="Validation message")
```

### Page Information (`models/page_info.py`)

```python
#!/usr/bin/env python3
"""
Pydantic models for page information
"""

from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any


class FormField(BaseModel):
    """Information about a form field"""
    name: str = Field(description="Field name attribute")
    field_type: str = Field(description="Field type (text, email, password, etc.)")
    label: Optional[str] = Field(description="Field label text", default=None)
    required: bool = Field(description="Whether field is required")
    placeholder: Optional[str] = Field(description="Placeholder text", default=None)
    selector: str = Field(description="CSS selector for the field")
    options: Optional[List[str]] = Field(description="Options for select/radio fields", default=None)


class FormInfo(BaseModel):
    """Information about a form"""
    form_id: Optional[str] = Field(description="Form ID attribute", default=None)
    action: Optional[str] = Field(description="Form action URL", default=None)
    method: str = Field(description="Form method (GET/POST)", default="POST")
    fields: List[FormField] = Field(description="Form fields")
    submit_button_selector: str = Field(description="Selector for submit button")
    has_validation: bool = Field(description="Whether form has client-side validation")
    selector: str = Field(description="CSS selector for the form")


class ModalInfo(BaseModel):
    """Information about a modal/dialog"""
    modal_id: Optional[str] = Field(description="Modal ID attribute", default=None)
    title: str = Field(description="Modal title text")
    content_selector: str = Field(description="Selector for modal content")
    close_selector: str = Field(description="Selector for close button")
    trigger_selector: str = Field(description="Selector that triggers the modal")
    selector: str = Field(description="CSS selector for the modal")


class LinkInfo(BaseModel):
    """Information about a link"""
    text: str = Field(description="Link text")
    url: str = Field(description="Link href URL")
    is_internal: bool = Field(description="Whether link points to same domain")
    selector: str = Field(description="CSS selector for the link")
    is_navigation: bool = Field(description="Whether link is a navigation link", default=False)


class PaginationInfo(BaseModel):
    """Information about pagination"""
    current_page: int = Field(description="Current page number")
    total_pages: Optional[int] = Field(description="Total number of pages", default=None)
    next_selector: str = Field(description="Selector for next button")
    prev_selector: str = Field(description="Selector for previous button")
    type: str = Field(description="Pagination type (numbered, next-prev, load_more)")


class PageInfo(BaseModel):
    """Comprehensive page information"""
    url: str = Field(description="Page URL")
    title: str = Field(description="Page title")
    forms: List[FormInfo] = Field(description="Forms found on page", default_factory=list)
    modals: List[ModalInfo] = Field(description="Modals found on page", default_factory=list)
    links: List[LinkInfo] = Field(description="Links found on page", default_factory=list)
    pagination: Optional[PaginationInfo] = Field(description="Pagination information", default=None)
    has_search: bool = Field(description="Whether page has search functionality", default=False)
    has_filters: bool = Field(description="Whether page has filters", default=False)
    load_time_ms: int = Field(description="Page load time in milliseconds", default=0)
    size_bytes: int = Field(description="Page size in bytes", default=0)
```

### Authentication Models (`models/auth_models.py`)

```python
#!/usr/bin/env python3
"""
Pydantic models for authentication testing
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any


class AuthTestResult(BaseModel):
    """Result of authentication testing"""
    success: bool = Field(description="Whether authentication test passed")
    login_url: str = Field(description="Login page URL")
    username_field_selector: str = Field(description="Selector for username field")
    password_field_selector: str = Field(description="Selector for password field")
    submit_button_selector: str = Field(description="Selector for submit button")
    has_forgot_password: bool = Field(description="Whether forgot password link exists")
    has_remember_me: bool = Field(description="Whether remember me checkbox exists")
    has_social_login: List[str] = Field(description="Social login providers available", default_factory=list)
    error_message_on_failure: Optional[str] = Field(description="Error message shown on failed login", default=None)
    redirect_after_login: Optional[str] = Field(description="URL redirected to after successful login", default=None)
    session_cookies: List[Dict[str, Any]] = Field(description="Session cookies after login", default_factory=list)
    login_time_ms: int = Field(description="Time taken to login in milliseconds")
    vulnerabilities: List[str] = Field(description="Potential security vulnerabilities found", default_factory=list)
```

### CRUD Models (`models/crud_models.py`)

```python
#!/usr/bin/env python3
"""
Pydantic models for CRUD testing
"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal


class CRUDTestResult(BaseModel):
    """Result of CRUD operation testing"""
    operation: Literal['create', 'read', 'update', 'delete'] = Field(description="CRUD operation tested")
    entity_name: str = Field(description="Name of entity being tested")
    success: bool = Field(description="Whether operation test passed")
    steps: List[str] = Field(description="Steps performed during test", default_factory=list)
    pre_state: Optional[Dict[str, Any]] = Field(description="State before operation", default=None)
    post_state: Optional[Dict[str, Any]] = Field(description="State after operation", default=None)
    validation_results: List[Dict[str, Any]] = Field(description="Validation checks performed", default_factory=list)
    error_message: Optional[str] = Field(description="Error message if failed", default=None)
    performance_metrics: Dict[str, float] = Field(description="Performance metrics", default_factory=dict)
    screenshots: List[str] = Field(description="Paths to screenshots", default_factory=list)


class CRUDTestSuite(BaseModel):
    """Complete CRUD test suite results"""
    entity_name: str = Field(description="Name of entity tested")
    base_url: str = Field(description="Base URL of application")
    create_result: Optional[CRUDTestResult] = Field(description="Create operation result", default=None)
    read_result: Optional[CRUDTestResult] = Field(description="Read operation result", default=None)
    update_result: Optional[CRUDTestResult] = Field(description="Update operation result", default=None)
    delete_result: Optional[CRUDTestResult] = Field(description="Delete operation result", default=None)
    overall_success: bool = Field(description="Whether all CRUD operations passed")
    recommendations: List[str] = Field(description="Recommendations for improvements", default_factory=list)
```

---

## MCP Tools

### Tool 1: testing_auth_test

```python
@mcp.tool()
def testing_auth_test(
    site_name: str,
    url: str = None,
    username: str = None,
    password: str = None,
    login_url: str = None
) -> AuthTestResult:
    """
    Test login/authentication flows for a web application

    Performs comprehensive authentication testing including:
    - Login form detection and analysis
    - Credential validation
    - Session management verification
    - Post-login redirect verification
    - Security vulnerability checks

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        username: Username for login (optional if saved)
        password: Password for login (optional if saved)
        login_url: Custom login URL (optional, defaults to url/login)

    Returns:
        AuthTestResult with comprehensive authentication analysis
    """
    # Load config and get credentials
    config = get_test_config(site_name, url, username, password, login_url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)
    engine.start_session()

    try:
        from testers.auth_tester import AuthTester

        tester = AuthTester(engine)
        result = tester.test_authentication(
            username=config['username'],
            password=config['password'],
            login_url=config.get('login_url')
        )

        return result

    finally:
        engine.close()
```

### Tool 2: testing_discover_pages

```python
@mcp.tool()
def testing_discover_pages(
    site_name: str,
    url: str = None,
    max_depth: int = 2,
    max_pages: int = 50,
    exclude_patterns: list[str] = None
) -> list[str]:
    """
    Discover all pages and endpoints in a web application

    Crawls the application starting from the base URL and discovers
    all accessible pages, API endpoints, and navigation paths.

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL to start discovery (optional if site_name is saved)
        max_depth: Maximum crawl depth (default: 2)
        max_pages: Maximum pages to discover (default: 50)
        exclude_patterns: URL patterns to exclude (e.g., ["/logout", "/admin"])

    Returns:
        List of discovered URLs
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)
    engine.start_session()

    try:
        # Apply exclusion patterns
        exclude = exclude_patterns or []

        # Discover pages
        pages = engine.discover_pages(
            max_depth=max_depth,
            max_pages=max_pages,
            exclude_patterns=exclude
        )

        return pages

    finally:
        engine.close()
```

### Tool 3: testing_analyze_page

```python
@mcp.tool()
def testing_analyze_page(
    site_name: str,
    url: str = None,
    page_url: str = None
) -> PageInfo:
    """
    Analyze page structure including forms, modals, pagination, etc.

    Performs comprehensive page analysis to identify:
    - All forms and their fields
    - Modals and dialogs
    - Navigation links
    - Pagination controls
    - Search and filter functionality
    - Interactive elements

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        page_url: Specific page URL to analyze (optional, uses base url if not provided)

    Returns:
        PageInfo with comprehensive page structure information
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    target_url = page_url or config['url']
    engine = TestingEngine(target_url, headless=True)
    engine.start_session()

    try:
        # Analyze page
        page_info = engine.analyze_page()

        return page_info

    finally:
        engine.close()
```

### Tool 4: testing_crud_create

```python
@mcp.tool()
def testing_crud_create(
    site_name: str,
    url: str = None,
    entity_name: str = None,
    form_selector: str = None,
    test_data: dict = None
) -> CRUDTestResult:
    """
    Test create operations for an entity

    Tests the ability to create new records in the application including:
    - Form submission
    - Validation checks
    - Success message verification
    - Record persistence
    - Error handling

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        entity_name: Name of entity to test (e.g., "user", "product")
        form_selector: CSS selector for create form (auto-detected if not provided)
        test_data: Dictionary of test data to submit (auto-generated if not provided)

    Returns:
        CRUDTestResult with detailed create operation test results
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)
    engine.start_session()

    try:
        from testers.crud_tester import CRUDTester

        tester = CRUDTester(engine)
        result = tester.test_create(
            entity_name=entity_name,
            form_selector=form_selector,
            test_data=test_data
        )

        return result

    finally:
        engine.close()
```

### Tool 5: testing_crud_read

```python
@mcp.tool()
def testing_crud_read(
    site_name: str,
    url: str = None,
    entity_name: str = None,
    record_id: str = None,
    list_page_selector: str = None
) -> CRUDTestResult:
    """
    Test read operations for an entity

    Tests the ability to view and read records including:
    - List view functionality
    - Detail view functionality
    - Search functionality
    - Filter functionality
    - Pagination

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        entity_name: Name of entity to test (e.g., "user", "product")
        record_id: ID of specific record to test (optional)
        list_page_selector: CSS selector for list page (auto-detected if not provided)

    Returns:
        CRUDTestResult with detailed read operation test results
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)
    engine.start_session()

    try:
        from testers.crud_tester import CRUDTester

        tester = CRUDTester(engine)
        result = tester.test_read(
            entity_name=entity_name,
            record_id=record_id,
            list_page_selector=list_page_selector
        )

        return result

    finally:
        engine.close()
```

### Tool 6: testing_crud_update

```python
@mcp.tool()
def testing_crud_update(
    site_name: str,
    url: str = None,
    entity_name: str = None,
    record_id: str = None,
    form_selector: str = None,
    update_data: dict = None
) -> CRUDTestResult:
    """
    Test update operations for an entity

    Tests the ability to update existing records including:
    - Edit form loading
    - Field pre-population
    - Update submission
    - Validation checks
    - Change persistence

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        entity_name: Name of entity to test (e.g., "user", "product")
        record_id: ID of record to update (optional, uses first found if not provided)
        form_selector: CSS selector for edit form (auto-detected if not provided)
        update_data: Dictionary of data to update (auto-generated if not provided)

    Returns:
        CRUDTestResult with detailed update operation test results
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)
    engine.start_session()

    try:
        from testers.crud_tester import CRUDTester

        tester = CRUDTester(engine)
        result = tester.test_update(
            entity_name=entity_name,
            record_id=record_id,
            form_selector=form_selector,
            update_data=update_data
        )

        return result

    finally:
        engine.close()
```

### Tool 7: testing_crud_delete

```python
@mcp.tool()
def testing_crud_delete(
    site_name: str,
    url: str = None,
    entity_name: str = None,
    record_id: str = None,
    delete_button_selector: str = None,
    confirm_dialog: bool = True
) -> CRUDTestResult:
    """
    Test delete operations for an entity

    Tests the ability to delete records including:
    - Delete button functionality
    - Confirmation dialog handling
    - Record removal verification
    - Cancellation handling
    - Error handling

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        entity_name: Name of entity to test (e.g., "user", "product")
        record_id: ID of record to delete (optional, uses first found if not provided)
        delete_button_selector: CSS selector for delete button (auto-detected if not provided)
        confirm_dialog: Whether delete shows confirmation dialog (default: True)

    Returns:
        CRUDTestResult with detailed delete operation test results
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)
    engine.start_session()

    try:
        from testers.crud_tester import CRUDTester

        tester = CRUDTester(engine)
        result = tester.test_delete(
            entity_name=entity_name,
            record_id=record_id,
            delete_button_selector=delete_button_selector,
            confirm_dialog=confirm_dialog
        )

        return result

    finally:
        engine.close()
```

### Tool 8: testing_run_suite

```python
@mcp.tool()
def testing_run_suite(
    site_name: str,
    url: str = None,
    suite_name: str = None,
    tests: list[str] = None,
    parallel: bool = False,
    screenshot_on_error: bool = True
) -> SuiteReport:
    """
    Run complete test suite and generate comprehensive report

    Executes a comprehensive test suite including:
    - Authentication testing
    - Page discovery and analysis
    - CRUD operation testing
    - Performance testing
    - Security vulnerability scanning

    Args:
        site_name: Name of site (must match saved config or provide url)
        url: Base URL of application (optional if site_name is saved)
        suite_name: Name of test suite to run (optional, runs default suite if not provided)
        tests: List of specific tests to run (optional, runs all if not provided)
        parallel: Run tests in parallel (default: False)
        screenshot_on_error: Capture screenshots on test failures (default: True)

    Returns:
        SuiteReport with comprehensive test results and recommendations
    """
    # Load config
    config = get_test_config(site_name, url)

    # Initialize testing engine
    engine = TestingEngine(config['url'], headless=True)

    try:
        from testers.suite_runner import SuiteRunner

        runner = SuiteRunner(engine, screenshot_on_error=screenshot_on_error)
        report = runner.run_suite(
            suite_name=suite_name,
            tests=tests,
            parallel=parallel
        )

        return report

    finally:
        engine.close()
```

### Configuration Helper

```python
def get_test_config(site_name: str, url: str = None, *args) -> Dict[str, Any]:
    """Helper to load test configuration"""
    config_manager = TestConfigManager()

    # Try to load from saved config
    if site_name:
        site_config = config_manager.get_site(site_name)
        if site_config:
            config = site_config.copy()
            if url:
                config['url'] = url
            return config

    # Use provided parameters
    if not url:
        raise ValueError(f"No configuration found for {site_name}. Please provide url parameter.")

    return {'url': url}
```

---

## Configuration Management

### Configuration File Structure

`~/.testing-tool/config.yaml`:

```yaml
sites:
  myapp:
    url: https://example.com
    login_url: https://example.com/login
    credentials:
      username: testuser
      password: testpass123
    test_config:
      default_timeout: 30000
      screenshot_on_error: true
      video_recording: false
      headless: true
      browser: chromium
      viewport:
        width: 1920
        height: 1080

test_suites:
  smoke_test:
    - testing_auth_test
    - testing_analyze_page
    - testing_discover_pages

  full_crud:
    - testing_auth_test
    - testing_crud_create
    - testing_crud_read
    - testing_crud_update
    - testing_crud_delete

  comprehensive:
    - testing_auth_test
    - testing_discover_pages
    - testing_run_suite

settings:
  screenshot_dir: ./screenshots
  video_dir: ./videos
  report_dir: ./reports
  log_level: INFO
  parallel_execution: false
  max_parallel_tests: 3
  retry_failed_tests: true
  max_retries: 2
```

---

## Error Handling

### Error Handling Strategy

1. **Connection Errors**: Automatic retry with exponential backoff
2. **Timeout Errors**: Configurable timeouts with graceful degradation
3. **Element Not Found**: Smart retry with alternative selectors
4. **Validation Failures**: Detailed error messages with screenshots
5. **Network Errors**: Automatic retry and network condition logging

### Error Handler Implementation

```python
class RetryHandler:
    """Handle retries with exponential backoff"""

    def __init__(self, max_retries: int = 3, base_delay: float = 1.0):
        self.max_retries = max_retries
        self.base_delay = base_delay

    def retry_with_backoff(self, func, *args, **kwargs):
        """Execute function with retry logic"""
        import time

        last_error = None
        for attempt in range(self.max_retries):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                last_error = e
                if attempt < self.max_retries - 1:
                    delay = self.base_delay * (2 ** attempt)
                    time.sleep(delay)
                    continue
                raise

        raise last_error
```

---

## Browser Session Management

### Session Pool Implementation

```python
class BrowserSessionPool:
    """Pool of reusable browser sessions"""

    def __init__(self, max_sessions: int = 3):
        self.max_sessions = max_sessions
        self.sessions: Dict[str, PlaywrightManager] = {}
        self.session_usage: Dict[str, int] = {}

    def get_session(self, url: str) -> PlaywrightManager:
        """Get or create session for URL"""
        # Find existing session for same domain
        domain = self._extract_domain(url)

        if domain in self.sessions and len(self.sessions) < self.max_sessions:
            self.session_usage[domain] += 1
            return self.sessions[domain]

        # Create new session
        session = PlaywrightManager(url)
        session.connect()
        self.sessions[domain] = session
        self.session_usage[domain] = 1

        return session

    def release_session(self, url: str):
        """Release session usage"""
        domain = self._extract_domain(url)
        if domain in self.session_usage:
            self.session_usage[domain] -= 1
            if self.session_usage[domain] == 0:
                self.sessions[domain].close()
                del self.sessions[domain]
                del self.session_usage[domain]

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL"""
        from urllib.parse import urlparse
        parsed = urlparse(url)
        return parsed.netloc
```

---

## Testing Strategy

### Unit Testing

- Mock Playwright browser and page objects
- Test individual components in isolation
- Use pytest framework
- Aim for >80% code coverage

### Integration Testing

- Test tool functions directly (like SSH tool)
- Use real browser but local/test applications
- Test config loading and saving
- Verify MCP server startup

### End-to-End Testing

- Test complete workflows from MCP call to report
- Use demo applications
- Verify screenshot and video capture
- Test error recovery

### Test Example

```python
def test_testing_auth_tool():
    """Test authentication tool"""
    result = testing_auth_test(
        site_name="testapp",
        url="https://example.com",
        username="testuser",
        password="testpass"
    )

    assert result.success == True
    assert result.login_url != ""
    assert result.username_field_selector != ""
```

---

## Implementation Phases

### Phase 1: Core Infrastructure (Week 1-2)
- [ ] Implement PlaywrightManager
- [ ] Implement TestConfigManager
- [ ] Create Pydantic models
- [ ] Setup MCP server structure

### Phase 2: Basic Tools (Week 3-4)
- [ ] Implement testing_auth_test
- [ ] Implement testing_discover_pages
- [ ] Implement testing_analyze_page
- [ ] Add error handling and retry logic

### Phase 3: CRUD Tools (Week 5-6)
- [ ] Implement testing_crud_create
- [ ] Implement testing_crud_read
- [ ] Implement testing_crud_update
- [ ] Implement testing_crud_delete

### Phase 4: Suite Runner (Week 7-8)
- [ ] Implement testing_run_suite
- [ ] Add report generation
- [ ] Add parallel execution
- [ ] Add performance monitoring

### Phase 5: Testing & Documentation (Week 9-10)
- [ ] Write comprehensive tests
- [ ] Create documentation
- [ ] Add examples
- [ ] Performance optimization

---

## Conclusion

This design provides a comprehensive blueprint for implementing a robust Testing MCP Tool that follows the established patterns of the SSH Remote Tool while adding browser-specific capabilities for automated web application testing. The architecture is modular, extensible, and maintains clean separation of concerns across all layers.

The design prioritizes:
- **Type Safety**: Pydantic models for all data structures
- **Resource Management**: Context managers and session pooling
- **Error Recovery**: Comprehensive error handling with retry logic
- **Extensibility**: Plugin-based architecture for custom tests
- **Performance**: Connection pooling and parallel execution
- **User Experience**: Clear error messages and detailed reports

The tool will seamlessly integrate with Claude Desktop through MCP, providing AI-powered testing capabilities that can understand and test complex web applications automatically.
