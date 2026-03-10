"""
Test if MCP server can list its tools
"""

import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from ssh_mcp_server import mcp


async def test_list_tools():
    """Test if MCP server can list tools"""
    print("Testing MCP Server tool listing...\n")

    try:
        tools = await mcp.list_tools()

        print(f"[OK] MCP Server is working!")
        print(f"[OK] Found {len(tools)} tools:\n")

        for tool in tools:
            # Remove Unicode arrows that cause Windows console encoding issues
            description = tool.description.replace("→", "->").replace("←", "<-")
            print(f"  - {tool.name}")
            print(f"    Description: {description}\n")

        return True
    except Exception as e:
        print(f"[FAIL] Error: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_list_tools())

    if success:
        print("\n[OK] MCP Server is ready for Claude Desktop!")
    else:
        print("\n[FAIL] MCP Server has issues")
