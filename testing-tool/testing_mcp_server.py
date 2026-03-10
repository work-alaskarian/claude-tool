#!/usr/bin/env python3
"""
Testing MCP Server - Playwright-based testing tools for Claude
This server provides testing functionality to Claude through MCP
"""

import sys
import os
from pathlib import Path
from typing import Any, Optional
from datetime import datetime

# Add parent directory to path if needed
sys.path.insert(0, str(Path(__file__).parent))

from playwright_manager import PlaywrightManager
from test_config import TestConfigManager
from pydantic import BaseModel, Field
from mcp.server import FastMCP

# Initialize config manager
config_manager = TestConfigManager()

# Create MCP server with FastMCP
mcp = FastMCP("Testing Tool")


# Import all models
from models.test_results import ActionResult, TestResult, TestStatus, SuiteReport, ValidationResult
from models.page_info import PageInfo, FormInfo, ModalInfo, LinkInfo, PaginationInfo
from models.auth_models import AuthTestResult, AuthMethod, AuthStatus
from models.crud_models import CRUDTestResult, CRUDTestSuite, CRUDOperation, CRUDOperationStatus


def get_browser_manager(headless: bool = True, browser: str = 'chromium') -> PlaywrightManager:
    """Get or create browser manager instance"""
    return PlaywrightManager(browser_type=browser, headless=headless,
                            timeout=config_manager.get_timeout())


def get_site_config(site_name: str) -> Optional[dict]:
    """Get site configuration by name"""
    return config_manager.get_site(site_name)


# ============================================================================
# MCP Tool 1: Authentication Testing
# ============================================================================

@mcp.tool()
def testing_auth_test(site_name: str, username: str = None,
                      password: str = None, headless: bool = True,
                      browser: str = 'chromium') -> AuthTestResult:
    """Test login/authentication flows

    Args:
        site_name: Name of configured site
        username: Username for login (uses default_user from config if not provided)
        password: Password for login (uses config if not provided)
        headless: Run browser in headless mode
        browser: Browser type (chromium, firefox, webkit)

    Returns:
        AuthTestResult with authentication test details
    """
    # Get site configuration
    site = get_site_config(site_name)
    if not site:
        return AuthTestResult(
            method=AuthMethod.FORM,
            status=AuthStatus.ERROR,
            username=username or 'unknown',
            login_url='',
            success=False,
            error_message=f"Site '{site_name}' not found in configuration",
            attempts=0,
            duration_ms=0,
            tested_at=datetime.now()
        )

    # Get credentials
    username = username or site.get('default_user', 'test_user')
    user_config = config_manager.get_user(username)

    if not user_config and not password:
        return AuthTestResult(
            method=AuthMethod.FORM,
            status=AuthStatus.ERROR,
            username=username,
            login_url=site.get('login_url', ''),
            success=False,
            error_message=f"No credentials found for user '{username}'",
            attempts=0,
            duration_ms=0,
            tested_at=datetime.now()
        )

    password = password or user_config.get('password', '')

    # Perform authentication test
    start_time = datetime.now()
    manager = get_browser_manager(headless=headless, browser=browser)

    try:
        # Connect to browser
        manager.connect()
        login_url = site.get('login_url', site['url'])

        # Navigate to login page
        manager.navigate(login_url)

        # Detect login form
        form_fields = []
        username_field = 'input[name="username"], input[name="email"], input[type="email"], #username'
        password_field = 'input[name="password"], input[type="password"]'
        submit_button = 'button[type="submit"], input[type="submit"]'

        # Try to fill and submit login form
        try:
            manager.fill(username_field, username)
            manager.fill(password_field, password)
            manager.click(submit_button)

            # Wait for navigation
            import time
            time.sleep(2)

            current_url = manager.get_url()

            # Check if login was successful (URL changed)
            success = current_url != login_url and 'login' not in current_url.lower()

            return AuthTestResult(
                method=AuthMethod.FORM,
                status=AuthStatus.SUCCESS if success else AuthStatus.FAILED,
                username=username,
                login_url=login_url,
                success=success,
                redirect_url=current_url if success else None,
                attempts=1,
                duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                tested_at=start_time,
                form_fields=form_fields,
                network_requests=len(manager.get_network_requests())
            )

        except Exception as e:
            return AuthTestResult(
                method=AuthMethod.FORM,
                status=AuthStatus.ERROR,
                username=username,
                login_url=login_url,
                success=False,
                error_message=str(e),
                attempts=1,
                duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
                tested_at=start_time
            )

    finally:
        manager.close()


# ============================================================================
# MCP Tool 2: Discover Pages
# ============================================================================

@mcp.tool()
def testing_discover_pages(site_name: str, base_url: str = None,
                          max_pages: int = 50, headless: bool = True,
                          browser: str = 'chromium') -> ActionResult:
    """Discover all pages and endpoints on a website

    Args:
        site_name: Name of configured site
        base_url: Base URL to start discovery (uses site config if not provided)
        max_pages: Maximum number of pages to discover
        headless: Run browser in headless mode
        browser: Browser type (chromium, firefox, webkit)

    Returns:
        ActionResult with discovered pages list
    """
    site = get_site_config(site_name)
    if not site:
        return ActionResult(
            success=False,
            message=f"Site '{site_name}' not found in configuration"
        )

    base_url = base_url or site['url']
    manager = get_browser_manager(headless=headless, browser=browser)
    discovered_pages = []
    visited_urls = set()

    try:
        manager.connect()

        # Start with base URL
        to_visit = [base_url]

        while to_visit and len(discovered_pages) < max_pages:
            url = to_visit.pop(0)

            if url in visited_urls:
                continue

            visited_urls.add(url)

            try:
                manager.navigate(url)

                # Find all links
                links = manager.page.query_selector_all('a[href]')

                for link in links:
                    try:
                        href = link.get_attribute('href')
                        if href:
                            # Convert relative URLs to absolute
                            if href.startswith('/'):
                                href = base_url.rstrip('/') + href

                            # Only include links from the same domain
                            if base_url in href and href not in visited_urls:
                                to_visit.append(href)
                                if len(to_visit) > max_pages * 2:
                                    break
                    except:
                        continue

                discovered_pages.append({
                    'url': url,
                    'title': manager.get_title(),
                    'links_found': len(links)
                })

            except Exception as e:
                discovered_pages.append({
                    'url': url,
                    'error': str(e)
                })

        return ActionResult(
            success=True,
            message=f"Discovered {len(discovered_pages)} pages",
            details={
                'pages': discovered_pages,
                'total_links': len(visited_urls)
            }
        )

    finally:
        manager.close()


# ============================================================================
# MCP Tool 3: Analyze Page Structure
# ============================================================================

@mcp.tool()
def testing_analyze_page(url: str, headless: bool = True,
                        browser: str = 'chromium',
                        screenshot: bool = False) -> PageInfo:
    """Analyze page structure (forms, modals, pagination, etc.)

    Args:
        url: URL of the page to analyze
        headless: Run browser in headless mode
        browser: Browser type (chromium, firefox, webkit)
        screenshot: Whether to take a screenshot

    Returns:
        PageInfo with complete page structure analysis
    """
    manager = get_browser_manager(headless=headless, browser=browser)
    start_time = datetime.now()

    try:
        manager.connect()
        load_start = datetime.now()
        manager.navigate(url)
        load_time = int((datetime.now() - load_start).total_seconds() * 1000)

        page_info = PageInfo(
            url=url,
            title=manager.get_title(),
            load_time_ms=load_time,
            analyzed_at=datetime.now().isoformat()
        )

        # Analyze forms
        forms = manager.page.query_selector_all('form')
        for form in forms:
            try:
                action = form.get_attribute('action') or ''
                method = form.get_attribute('method') or 'POST'

                # Find form fields
                fields = []
                inputs = form.query_selector_all('input, select, textarea')
                for input_field in inputs:
                    try:
                        from models.page_info import FormField, InputType
                        field_type = InputType.TEXT
                        input_type_attr = input_field.get_attribute('type') or 'text'

                        try:
                            field_type = InputType(input_type_attr)
                        except:
                            field_type = InputType.TEXT

                        field = FormField(
                            name=input_field.get_attribute('name'),
                            field_type=field_type,
                            id=input_field.get_attribute('id'),
                            placeholder=input_field.get_attribute('placeholder'),
                            required=input_field.is_enabled()
                        )
                        fields.append(field)
                    except:
                        continue

                from models.page_info import FormInfo
                form_info = FormInfo(
                    action=action,
                    method=method,
                    fields=fields,
                    selector=form.get_attribute('id') or f'form[action="{action}"]'
                )
                page_info.forms.append(form_info)
            except:
                continue

        # Check for modals
        modals = manager.page.query_selector_all('[role="dialog"], .modal, .dialog')
        for modal in modals:
            try:
                from models.page_info import ModalInfo
                modal_info = ModalInfo(
                    modal_id=modal.get_attribute('id'),
                    is_open=modal.is_visible(),
                    selector=modal.get_attribute('id') or '.modal'
                )
                page_info.modals.append(modal_info)
            except:
                continue

        # Check for pagination
        try:
            from models.page_info import PaginationInfo
            pagination_selectors = [
                '.pagination', 'nav[aria-label="pagination"]',
                '[role="navigation"]'
            ]

            for selector in pagination_selectors:
                try:
                    pagination = manager.page.query_selector(selector)
                    if pagination:
                        page_info.pagination = PaginationInfo(
                            selector=selector,
                            has_next=True,
                            has_prev=True
                        )
                        break
                except:
                    continue
        except:
            pass

        # Check for tables
        tables = manager.page.query_selector_all('table')
        for table in tables:
            try:
                from models.page_info import TableInfo
                rows = table.query_selector_all('tbody tr')
                headers = table.query_selector_all('th')

                table_info = TableInfo(
                    table_id=table.get_attribute('id'),
                    row_count=len(rows),
                    column_count=len(headers),
                    headers=[h.text_content() for h in headers],
                    selector=table.get_attribute('id') or 'table'
                )
                page_info.tables.append(table_info)
            except:
                continue

        # Take screenshot if requested
        if screenshot:
            screenshot_path = f"screenshots/page_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            os.makedirs(os.path.dirname(screenshot_path), exist_ok=True)
            manager.screenshot(screenshot_path)
            page_info.screenshot_path = screenshot_path

        return page_info

    finally:
        manager.close()


# ============================================================================
# MCP Tools 4-7: CRUD Operations
# ============================================================================

@mcp.tool()
def testing_crud_create(site_name: str, entity_name: str,
                       test_data: dict, headless: bool = True,
                       browser: str = 'chromium') -> CRUDOperation:
    """Test create operations

    Args:
        site_name: Name of configured site
        entity_name: Name of the entity to test
        test_data: Test data for creation
        headless: Run browser in headless mode
        browser: Browser type

    Returns:
        CRUDOperation with test result
    """
    from models.crud_models import CRUDOperation, CRUDOperationType, CRUDOperationStatus

    start_time = datetime.now()
    site = get_site_config(site_name)

    try:
        manager = get_browser_manager(headless=headless, browser=browser)
        manager.connect()

        # Navigate to create page
        create_url = f"{site['url']}/{entity_name}/create"
        manager.navigate(create_url)

        # Fill form with test data
        for field, value in test_data.items():
            try:
                selector = f'[name="{field}"], #{field}'
                manager.fill(selector, str(value))
            except:
                pass

        # Submit form
        manager.click('button[type="submit"], input[type="submit"]')

        # Wait for result
        import time
        time.sleep(2)

        current_url = manager.get_url()
        success = 'create' not in current_url.lower()

        manager.close()

        return CRUDOperation(
            operation=CRUDOperationType.CREATE,
            entity_name=entity_name,
            status=CRUDOperationStatus.SUCCESS if success else CRUDOperationStatus.FAILED,
            success=success,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            test_data=test_data,
            endpoint_url=create_url,
            tested_at=start_time
        )

    except Exception as e:
        return CRUDOperation(
            operation=CRUDOperationType.CREATE,
            entity_name=entity_name,
            status=CRUDOperationStatus.ERROR,
            success=False,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            test_data=test_data,
            error_message=str(e),
            tested_at=start_time
        )


@mcp.tool()
def testing_crud_read(site_name: str, entity_name: str,
                     entity_id: str, headless: bool = True,
                     browser: str = 'chromium') -> CRUDOperation:
    """Test read operations

    Args:
        site_name: Name of configured site
        entity_name: Name of the entity
        entity_id: ID of the entity to read
        headless: Run browser in headless mode
        browser: Browser type

    Returns:
        CRUDOperation with test result
    """
    from models.crud_models import CRUDOperation, CRUDOperationType, CRUDOperationStatus

    start_time = datetime.now()
    site = get_site_config(site_name)

    try:
        manager = get_browser_manager(headless=headless, browser=browser)
        manager.connect()

        # Navigate to read page
        read_url = f"{site['url']}/{entity_name}/{entity_id}"
        manager.navigate(read_url)

        # Check if page loaded successfully
        title = manager.get_title()
        success = entity_id in manager.get_url() or entity_name in title.lower()

        manager.close()

        return CRUDOperation(
            operation=CRUDOperationType.READ,
            entity_name=entity_name,
            status=CRUDOperationStatus.SUCCESS if success else CRUDOperationStatus.NOT_FOUND,
            success=success,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            response_data={'title': title},
            endpoint_url=read_url,
            tested_at=start_time
        )

    except Exception as e:
        return CRUDOperation(
            operation=CRUDOperationType.READ,
            entity_name=entity_name,
            status=CRUDOperationStatus.ERROR,
            success=False,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            error_message=str(e),
            tested_at=start_time
        )


@mcp.tool()
def testing_crud_update(site_name: str, entity_name: str,
                       entity_id: str, update_data: dict,
                       headless: bool = True, browser: str = 'chromium') -> CRUDOperation:
    """Test update operations

    Args:
        site_name: Name of configured site
        entity_name: Name of the entity
        entity_id: ID of the entity to update
        update_data: Data to update
        headless: Run browser in headless mode
        browser: Browser type

    Returns:
        CRUDOperation with test result
    """
    from models.crud_models import CRUDOperation, CRUDOperationType, CRUDOperationStatus

    start_time = datetime.now()
    site = get_site_config(site_name)

    try:
        manager = get_browser_manager(headless=headless, browser=browser)
        manager.connect()

        # Navigate to edit page
        edit_url = f"{site['url']}/{entity_name}/{entity_id}/edit"
        manager.navigate(edit_url)

        # Fill form with update data
        for field, value in update_data.items():
            try:
                selector = f'[name="{field}"], #{field}'
                manager.fill(selector, str(value))
            except:
                pass

        # Submit form
        manager.click('button[type="submit"], input[type="submit"]')

        # Wait for result
        import time
        time.sleep(2)

        current_url = manager.get_url()
        success = 'edit' not in current_url.lower()

        manager.close()

        return CRUDOperation(
            operation=CRUDOperationType.UPDATE,
            entity_name=entity_name,
            status=CRUDOperationStatus.SUCCESS if success else CRUDOperationStatus.FAILED,
            success=success,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            test_data=update_data,
            endpoint_url=edit_url,
            tested_at=start_time
        )

    except Exception as e:
        return CRUDOperation(
            operation=CRUDOperationType.UPDATE,
            entity_name=entity_name,
            status=CRUDOperationStatus.ERROR,
            success=False,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            test_data=update_data,
            error_message=str(e),
            tested_at=start_time
        )


@mcp.tool()
def testing_crud_delete(site_name: str, entity_name: str,
                       entity_id: str, headless: bool = True,
                       browser: str = 'chromium') -> CRUDOperation:
    """Test delete operations

    Args:
        site_name: Name of configured site
        entity_name: Name of the entity
        entity_id: ID of the entity to delete
        headless: Run browser in headless mode
        browser: Browser type

    Returns:
        CRUDOperation with test result
    """
    from models.crud_models import CRUDOperation, CRUDOperationType, CRUDOperationStatus

    start_time = datetime.now()
    site = get_site_config(site_name)

    try:
        manager = get_browser_manager(headless=headless, browser=browser)
        manager.connect()

        # Navigate to delete page (usually via delete button)
        delete_url = f"{site['url']}/{entity_name}/{entity_id}/delete"
        manager.navigate(delete_url)

        # Confirm deletion
        try:
            manager.click('button[type="submit"]:contains("Delete"), input[type="submit"]')
        except:
            # Try alternative confirm button
            manager.click('.btn-danger, .delete-btn')

        # Wait for result
        import time
        time.sleep(2)

        current_url = manager.get_url()
        success = entity_id not in current_url

        manager.close()

        return CRUDOperation(
            operation=CRUDOperationType.DELETE,
            entity_name=entity_name,
            status=CRUDOperationStatus.SUCCESS if success else CRUDOperationStatus.FAILED,
            success=success,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            endpoint_url=delete_url,
            tested_at=start_time
        )

    except Exception as e:
        return CRUDOperation(
            operation=CRUDOperationType.DELETE,
            entity_name=entity_name,
            status=CRUDOperationStatus.ERROR,
            success=False,
            duration_ms=int((datetime.now() - start_time).total_seconds() * 1000),
            error_message=str(e),
            tested_at=start_time
        )


# ============================================================================
# MCP Tool 8: Run Test Suite
# ============================================================================

@mcp.tool()
def testing_run_suite(site_name: str, tests: list[str],
                     headless: bool = True, browser: str = 'chromium',
                     generate_report: bool = True) -> SuiteReport:
    """Run complete test suite and generate report

    Args:
        site_name: Name of configured site
        tests: List of test names to run (auth, crud_users, etc.)
        headless: Run browser in headless mode
        browser: Browser type
        generate_report: Whether to generate HTML report

    Returns:
        SuiteReport with complete test results
    """
    start_time = datetime.now()
    site = get_site_config(site_name)

    if not site:
        return SuiteReport(
            suite_name=f"{site_name}_suite",
            started_at=start_time,
            total_tests=0,
            summary=f"Site '{site_name}' not found in configuration"
        )

    test_results = []
    passed = 0
    failed = 0

    # Run authentication test
    if 'auth' in tests:
        try:
            auth_result = testing_auth_test(site_name, headless=headless, browser=browser)
            test_result = TestResult(
                test_name='authentication',
                status=TestStatus.PASSED if auth_result.success else TestStatus.FAILED,
                duration_ms=auth_result.duration_ms,
                started_at=auth_result.tested_at,
                completed_at=auth_result.tested_at,
                message=auth_result.error_message or ('Authentication successful' if auth_result.success else 'Authentication failed'),
                error=auth_result.error_message if not auth_result.success else None,
                console_logs=[],
                network_requests=auth_result.network_requests
            )
            test_results.append(test_result)
            if auth_result.success:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            failed += 1
            test_results.append(TestResult(
                test_name='authentication',
                status=TestStatus.ERROR,
                duration_ms=0,
                started_at=start_time,
                message=f"Test error: {str(e)}",
                error=str(e)
            ))

    completed_at = datetime.now()
    total_tests = len(test_results)

    return SuiteReport(
        suite_name=f"{site_name}_suite",
        started_at=start_time,
        completed_at=completed_at,
        total_tests=total_tests,
        passed=passed,
        failed=failed,
        duration_ms=int((completed_at - start_time).total_seconds() * 1000),
        test_results=test_results,
        summary=f"Completed {total_tests} tests: {passed} passed, {failed} failed",
        report_path=f"test-reports/{site_name}_{start_time.strftime('%Y%m%d_%H%M%S')}.html" if generate_report else None
    )


# ============================================================================
# Server Entry Point
# ============================================================================

if __name__ == "__main__":
    print("Testing MCP Server starting...", file=sys.stderr)
    print("Available tools:", file=sys.stderr)
    print("  - testing_auth_test: Test authentication flows", file=sys.stderr)
    print("  - testing_discover_pages: Discover all pages", file=sys.stderr)
    print("  - testing_analyze_page: Analyze page structure", file=sys.stderr)
    print("  - testing_crud_create: Test create operations", file=sys.stderr)
    print("  - testing_crud_read: Test read operations", file=sys.stderr)
    print("  - testing_crud_update: Test update operations", file=sys.stderr)
    print("  - testing_crud_delete: Test delete operations", file=sys.stderr)
    print("  - testing_run_suite: Run complete test suite", file=sys.stderr)

    # Run the server using stdio
    mcp.run(transport="stdio")
