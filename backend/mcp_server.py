"""MCP tools for Minecraft Java server discovery.

This first milestone intentionally supports status queries only. A real bot login
and multiplayer join will be added as a separate, authenticated service.
"""
from __future__ import annotations

import asyncio
import ipaddress
import json
import os
import socket
from typing import Any

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Minecraft AI ChatGPT Plugin")

CONNECT_TIMEOUT = max(1.0, min(float(os.getenv("MINECRAFT_CONNECT_TIMEOUT", "5")), 15.0))
ALLOW_PRIVATE = os.getenv("MINECRAFT_ALLOW_PRIVATE_SERVERS", "false").lower() == "true"


def _varint(value: int) -> bytes:
    out = bytearray()
    while True:
        part = value & 0x7F
        value >>= 7
        if value:
            out.append(part | 0x80)
        else:
            out.append(part)
            return bytes(out)


def _read_varint(data: bytes, offset: int = 0) -> tuple[int, int]:
    value = 0
    shift = 0
    while offset < len(data) and shift < 35:
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
        shift += 7
    raise ValueError("Invalid or incomplete Minecraft VarInt")


async def _read_varint_stream(reader: asyncio.StreamReader) -> int:
    value = 0
    for shift in range(0, 35, 7):
        byte = (await reader.readexactly(1))[0]
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value
    raise ValueError("Invalid Minecraft packet length")


async def _resolve_allowed(host: str, port: int) -> list[str]:
    if not host or len(host) > 253 or any(ch.isspace() for ch in host):
        raise ValueError("Enter a valid Minecraft server hostname or IP address.")
    loop = asyncio.get_running_loop()
    records = await loop.getaddrinfo(
        host, port, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP
    )
    addresses = list(dict.fromkeys(record[4][0] for record in records))
    if not addresses:
        raise OSError("The hostname did not resolve to an address.")
    if not ALLOW_PRIVATE:
        for address in addresses:
            ip = ipaddress.ip_address(address.split("%", 1)[0])
            if not ip.is_global:
                raise PermissionError(
                    "Private, local, and non-public server addresses are disabled "
                    "by this MCP server operator."
                )
    return addresses


async def _query_status(host: str, port: int) -> dict[str, Any]:
    addresses = await _resolve_allowed(host, port)
    last_error: Exception | None = None

    for address in addresses:
        writer: asyncio.StreamWriter | None = None
        try:
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(address, port), timeout=CONNECT_TIMEOUT
            )
            host_bytes = host.encode("utf-8")
            handshake = (
                _varint(0)
                + _varint(0)  # protocol version 0: status-only compatibility probe
                + _varint(len(host_bytes))
                + host_bytes
                + port.to_bytes(2, "big")
                + _varint(1)  # status state
            )
            writer.write(_varint(len(handshake)) + handshake + b"\x01\x00")
            await writer.drain()

            packet_length = await asyncio.wait_for(
                _read_varint_stream(reader), timeout=CONNECT_TIMEOUT
            )
            if packet_length > 1_048_576:
                raise ValueError("Server status response exceeded the 1 MiB limit.")
            packet = await asyncio.wait_for(
                reader.readexactly(packet_length), timeout=CONNECT_TIMEOUT
            )
            packet_id, offset = _read_varint(packet)
            if packet_id != 0:
                raise ValueError("Unexpected Minecraft status packet.")
            json_length, offset = _read_varint(packet, offset)
            payload = packet[offset : offset + json_length]
            if len(payload) != json_length:
                raise ValueError("Truncated Minecraft status JSON.")
            status = json.loads(payload.decode("utf-8"))
            players = status.get("players") or {}
            version = status.get("version") or {}
            return {
                "online": True,
                "host": host,
                "port": port,
                "version": version.get("name", "Unknown"),
                "protocol": version.get("protocol"),
                "players_online": players.get("online"),
                "players_max": players.get("max"),
                "description": _plain_text(status.get("description", "")),
                "enforces_secure_chat": status.get("enforcesSecureChat"),
            }
        except Exception as exc:
            last_error = exc
        finally:
            if writer is not None:
                writer.close()
                try:
                    await writer.wait_closed()
                except Exception:
                    pass

    if last_error:
        raise last_error
    raise OSError("Could not connect to the Minecraft server.")


def _plain_text(value: Any) -> str:
    if isinstance(value, str):
        return value[:500]
    if isinstance(value, list):
        return "".join(_plain_text(item) for item in value)[:500]
    if isinstance(value, dict):
        if "text" in value:
            result = str(value.get("text", ""))
        else:
            result = ""
        for extra in value.get("extra", []) or []:
            result += _plain_text(extra)
        return result[:500]
    return str(value)[:500] if value else ""


@mcp.tool()
async def connector_status() -> dict[str, Any]:
    """Show plugin readiness and which Minecraft integration features are implemented."""
    return {
        "name": "Minecraft AI ChatGPT Plugin",
        "status": "ready",
        "implemented": ["minecraft_java_server_status"],
        "planned": ["authenticated_bot_login", "verified_multiplayer_join", "bot_session_management"],
        "private_servers_allowed": ALLOW_PRIVATE,
        "note": "A server status response does not mean a player has joined."
    }


@mcp.tool()
async def check_minecraft_server(host: str, port: int = 25565) -> dict[str, Any]:
    """Check the live status of a Minecraft Java server using its hostname/IP and port."""
    if not 1 <= int(port) <= 65535:
        return {"online": False, "error": "Port must be between 1 and 65535."}
    try:
        return await _query_status(host.strip(), int(port))
    except PermissionError as exc:
        return {"online": False, "host": host, "port": port, "error": str(exc)}
    except (OSError, asyncio.TimeoutError, ValueError, json.JSONDecodeError) as exc:
        return {
            "online": False,
            "host": host,
            "port": port,
            "error": f"Could not read Minecraft Java server status: {type(exc).__name__}: {exc}"
        }


@mcp.tool()
async def join_minecraft_server(host: str, port: int = 25565, account_type: str = "microsoft") -> dict[str, Any]:
    """Request a multiplayer bot join. This capability is not implemented in this release.

    No login is attempted and no player is created. A future implementation will
    require an explicit account authorization flow and verified server-side join.
    """
    return {
        "accepted": False,
        "joined": False,
        "host": host,
        "port": port,
        "account_type_requested": account_type,
        "status": "not_implemented",
        "message": (
            "Multiplayer bot login/join is not available yet. The plugin will only "
            "report joined after a real authenticated client receives server join confirmation."
        )
    }


if __name__ == "__main__":
    mcp.run()
