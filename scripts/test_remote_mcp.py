"""Smoke-test a deployed Streamable HTTP MCP endpoint."""
from __future__ import annotations

import argparse
import asyncio
import sys

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client


REQUIRED_TOOLS = {
    "connector_status",
    "minecraft_ai_connector_info",
    "check_minecraft_server",
    "join_minecraft_server",
}


async def check(url: str) -> None:
    async with streamablehttp_client(url) as (read_stream, write_stream, _):
        async with ClientSession(read_stream, write_stream) as session:
            init = await session.initialize()
            print(f"Initialize: {init.protocolVersion}")
            result = await session.list_tools()
            names = {tool.name for tool in result.tools}
            print(f"Tools discovered: {len(names)}")
            for name in sorted(names):
                print(f"- {name}")
            missing = REQUIRED_TOOLS - names
            if missing:
                raise RuntimeError("Missing expected tools: " + ", ".join(sorted(missing)))
            status = await session.call_tool("connector_status", {})
            if status.isError:
                raise RuntimeError("connector_status returned an MCP error")
            print("connector_status: OK")
            print("REMOTE MCP SMOKE TEST PASSED")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="Full Streamable HTTP MCP endpoint URL")
    args = parser.parse_args()
    try:
        asyncio.run(check(args.url))
    except Exception as exc:
        print(f"REMOTE MCP SMOKE TEST FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
