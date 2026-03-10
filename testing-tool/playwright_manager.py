#!/usr/bin/env python3
"""
Playwright Manager - Core browser connection and control handler
Similar to SSHManager from SSH tool
"""

from typing import Optional, List, Dict, Any
from datetime import datetime
import asyncio
from pathlib import Path


class PlaywrightManager:
    """Manages Playwright browser connections and operations"""

    def __init__(self, browser_type: str = 'chromium', headless: bool = True,
                 timeout: int = 30000):
        self.browser_type = browser_type
        self.headless = headless
        self.timeout = timeout
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self._console_logs: List[str] = []
        self._network_requests: List[Dict[str, Any]] = []

    def connect(self, timeout: int = 30000) -> tuple[bool, str]:
        """
        Establish browser connection

        Args:
            timeout: Connection timeout in milliseconds

        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            from playwright.sync_api import sync_playwright

            self.playwright = sync_playwright().start()

            # Get browser launcher
            if self.browser_type == 'chromium':
                browser_launcher = self.playwright.chromium
            elif self.browser_type == 'firefox':
                browser_launcher = self.playwright.firefox
            elif self.browser_type == 'webkit':
                browser_launcher = self.playwright.webkit
            else:
                return False, f"Unsupported browser type: {self.browser_type}"

            # Launch browser
            self.browser = browser_launcher.launch(
                headless=self.headless,
                timeout=timeout
            )

            # Create context
            self.context = self.browser.new_context(
                viewport={'width': 1280, 'height': 720},
                user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            )

            # Create page
            self.page = self.context.new_page()
            self.page.set_default_timeout(timeout)

            # Setup console log collection
            self.page.on('console', self._on_console)

            # Setup network monitoring
            self.page.on('request', self._on_request)
            self.page.on('response', self._on_response)

            return True, f"Connected to {self.browser_type} browser"

        except Exception as e:
            return False, f"Browser connection error: {str(e)}"

    def _on_console(self, msg):
        """Handle console messages"""
        log_entry = f"[{msg.type}] {msg.text}"
        self._console_logs.append(log_entry)

    def _on_request(self, request):
        """Handle network requests"""
        self._network_requests.append({
            'type': 'request',
            'url': request.url,
            'method': request.method,
            'timestamp': datetime.now().isoformat()
        })

    def _on_response(self, response):
        """Handle network responses"""
        self._network_requests.append({
            'type': 'response',
            'url': response.url,
            'status': response.status,
            'timestamp': datetime.now().isoformat()
        })

    def navigate(self, url: str, wait_until: str = 'load') -> tuple[bool, str]:
        """
        Navigate to a URL

        Args:
            url: URL to navigate to
            wait_until: Wait condition (load, domcontentloaded, networkidle)

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.page:
            return False, "Not connected to browser"

        try:
            start_time = datetime.now()
            self.page.goto(url, wait_until=wait_until)
            load_time = (datetime.now() - start_time).total_seconds() * 1000
            return True, f"Navigated to {url} (load time: {load_time:.0f}ms)"
        except Exception as e:
            return False, f"Navigation error: {str(e)}"

    def click(self, selector: str, timeout: int = None) -> tuple[bool, str]:
        """
        Click an element

        Args:
            selector: CSS selector for the element
            timeout: Override timeout in milliseconds

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.page:
            return False, "Not connected to browser"

        try:
            timeout = timeout or self.timeout
            self.page.click(selector, timeout=timeout)
            return True, f"Clicked element: {selector}"
        except Exception as e:
            return False, f"Click error: {str(e)}"

    def fill(self, selector: str, value: str, timeout: int = None) -> tuple[bool, str]:
        """
        Fill a form field

        Args:
            selector: CSS selector for the element
            value: Value to fill
            timeout: Override timeout in milliseconds

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.page:
            return False, "Not connected to browser"

        try:
            timeout = timeout or self.timeout
            self.page.fill(selector, value, timeout=timeout)
            return True, f"Filled {selector} with value"
        except Exception as e:
            return False, f"Fill error: {str(e)}"

    def get_text(self, selector: str, timeout: int = None) -> tuple[bool, str, str]:
        """
        Get text content of an element

        Args:
            selector: CSS selector for the element
            timeout: Override timeout in milliseconds

        Returns:
            Tuple of (success: bool, text: str, message: str)
        """
        if not self.page:
            return False, "", "Not connected to browser"

        try:
            timeout = timeout or self.timeout
            element = self.page.wait_for_selector(selector, timeout=timeout)
            text = element.inner_text()
            return True, text, f"Retrieved text from {selector}"
        except Exception as e:
            return False, "", f"Get text error: {str(e)}"

    def screenshot(self, path: str, full_page: bool = False) -> tuple[bool, str]:
        """
        Take a screenshot

        Args:
            path: Path to save screenshot
            full_page: Whether to capture full page

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.page:
            return False, "Not connected to browser"

        try:
            self.page.screenshot(path=path, full_page=full_page)
            return True, f"Screenshot saved to {path}"
        except Exception as e:
            return False, f"Screenshot error: {str(e)}"

    def get_console_logs(self) -> List[str]:
        """Get collected console logs"""
        return self._console_logs.copy()

    def get_network_requests(self) -> List[Dict[str, Any]]:
        """Get collected network requests"""
        return self._network_requests.copy()

    def clear_logs(self):
        """Clear collected logs"""
        self._console_logs.clear()
        self._network_requests.clear()

    def execute_script(self, script: str) -> tuple[bool, Any]:
        """
        Execute JavaScript in the page

        Args:
            script: JavaScript code to execute

        Returns:
            Tuple of (success: bool, result: Any)
        """
        if not self.page:
            return False, None

        try:
            result = self.page.evaluate(script)
            return True, result
        except Exception as e:
            return False, f"Script execution error: {str(e)}"

    def wait_for_selector(self, selector: str, timeout: int = None) -> tuple[bool, str]:
        """
        Wait for a selector to appear

        Args:
            selector: CSS selector to wait for
            timeout: Override timeout in milliseconds

        Returns:
            Tuple of (success: bool, message: str)
        """
        if not self.page:
            return False, "Not connected to browser"

        try:
            timeout = timeout or self.timeout
            self.page.wait_for_selector(selector, timeout=timeout)
            return True, f"Element found: {selector}"
        except Exception as e:
            return False, f"Wait error: {str(e)}"

    def is_visible(self, selector: str) -> bool:
        """Check if an element is visible"""
        if not self.page:
            return False
        try:
            element = self.page.query_selector(selector)
            return element.is_visible() if element else False
        except:
            return False

    def get_url(self) -> str:
        """Get current page URL"""
        if self.page:
            return self.page.url
        return ""

    def get_title(self) -> str:
        """Get current page title"""
        if self.page:
            return self.page.title()
        return ""

    def close(self):
        """Close browser connection"""
        if self.page:
            self.page.close()
            self.page = None
        if self.context:
            self.context.close()
            self.context = None
        if self.browser:
            self.browser.close()
            self.browser = None
        if self.playwright:
            self.playwright.stop()
            self.playwright = None

    def __enter__(self):
        """Context manager entry"""
        success, msg = self.connect()
        if not success:
            raise ConnectionError(msg)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit"""
        self.close()
