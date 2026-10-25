"""Small synchronous facade over the MCP STDIO server for graph nodes."""

import asyncio
import os
import sys
from pathlib import Path
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools

from .config import DATABASE_PATH

PROJECT_DIR = Path(__file__).resolve().parent.parent
SERVER_PATH = PROJECT_DIR / "mcp_server.py"


async def _call_tool_async(name: str, arguments: dict[str, Any]) -> Any:
    """Start a short-lived STDIO MCP session for one tool invocation.

    This keeps the demo transport simple and isolates each call; it trades
    startup overhead for avoiding a separately managed long-lived MCP process.
    """
    client = MultiServerMCPClient(
        {
            "quickloan": {
                "command": sys.executable,
                "args": [str(SERVER_PATH)],
                "transport": "stdio",
                "env": {
                    "QUICKLOAN_DATABASE_PATH": os.getenv(
                        "QUICKLOAN_DATABASE_PATH", str(DATABASE_PATH)
                    )
                },
            }
        }
    )
    async with client.session("quickloan") as session:
        tools = await load_mcp_tools(session, server_name="quickloan")
        tool = next((candidate for candidate in tools if candidate.name == name), None)
        if tool is None:
            raise RuntimeError(f"MCP server does not provide the required {name!r} tool.")
        return await tool.ainvoke(arguments)


def call_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Call a discovered MCP tool; failures are reported to the caller."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(_call_tool_async(name, arguments))
    raise RuntimeError(
        "Synchronous QuickLoan graph calls cannot run inside an active event loop."
    )
