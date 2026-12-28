"""Smoke-test a deployed Streamable HTTP MCP endpoint."""
from __future__ import annotations

import argparse
import asyncio
import sys
import traceback

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client


REQUIRED_TOOLS = {
    "connector_status",
    "minecraft_ai_connector_info",
    "check_minecraft_server",
    "join_minecraft_server",
}


async def check(url: str) -> None:
    async with streamable_http_client(url) as (read_stream, write_stream):
        async with ClientSession(read_stream, write_stream) as session:
            init = await session.initialize()
            print(f"Initialize: {init.protocol_version}")
            result = await session.list_tools()
            names = {tool.name for tool in result.tools}
            print(f"Tools discovered: {len(names)}")
            for name in sorted(names):
                print(f"- {name}")
            missing = REQUIRED_TOOLS - names
            if missing:
                raise RuntimeError("Missing expected tools: " + ", ".join(sorted(missing)))
            status = await session.call_tool("connector_status", {})
            if status.is_error:
                raise RuntimeError("connector_status returned an MCP error")
            print("connector_status: OK")
            print("REMOTE MCP SMOKE TEST PASSED")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--url", required=True, help="Full Streamable HTTP MCP endpoint URL")
    args = parser.parse_args()
    try:
        asyncio.run(check(args.url))
    except BaseException as exc:
        print(f"REMOTE MCP SMOKE TEST FAILED: {type(exc).__name__}: {exc}", file=sys.stderr)
        traceback.print_exception(exc, file=sys.stderr)
        if isinstance(exc, BaseExceptionGroup):
            def report_group(group: BaseExceptionGroup, prefix: str = "") -> None:
                for index, child in enumerate(group.exceptions, 1):
                    label = f"{prefix}{index}"
                    print(f"CAUSE {label}: {type(child).__name__}: {child}", file=sys.stderr)
                    if isinstance(child, BaseExceptionGroup):
                        report_group(child, label + ".")
            report_group(exc)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
