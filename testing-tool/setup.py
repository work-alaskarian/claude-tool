from setuptools import setup, find_packages

setup(
    name="testing-mcp-server",
    version="1.0.0",
    description="Playwright-based testing MCP server for Claude",
    author="Testing Tool Team",
    packages=find_packages(),
    install_requires=[
        "playwright>=1.40.0",
        "pydantic>=2.0.0",
        "mcp>=0.1.0",
        "pyyaml>=6.0",
        "click>=8.1.0",
        "rich>=13.0.0",
    ],
    python_requires=">=3.10",
    entry_points={
        "console_scripts": [
            "testing-mcp-server=testing_mcp_server:mcp",
        ],
    },
)
