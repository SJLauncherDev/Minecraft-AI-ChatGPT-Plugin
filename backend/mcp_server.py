"""MCP tools for Minecraft Java server discovery and multiplayer requests.

Server status checks are implemented. Bot login/join remains deliberately disabled
until a real, separately authenticated client session is integrated and tested.
"""
from __future__ import annotations

import asyncio
import ipaddress
import hmac
import json
import os
import socket
import time
from collections import defaultdict, deque
from typing import Any, Literal

from mcp.server import MCPServer as FastMCP
from mcp.server.mcpserver.context import Context
from mcp.server.transport_security import TransportSecuritySettings

from .settings_app import apps as settings_apps
from starlette.requests import Request
from starlette.responses import JSONResponse

from . import memory_store
from .minecraft_commands import search_commands

mcp = FastMCP(
    "Minecraft AI ChatGPT Plugin",
    extensions=[settings_apps],
    instructions=(
        "You are the conversational interface for Minecraft AI Connector tools inside ChatGPT. Use relevant context already present in the current conversation, including previously stated preferences, server details, and decisions, so the user does not need to repeat them; do not invent missing details or treat remembered server details as permission to join. When a supported action is requested, use the available connected ChatGPT MCP tools rather than only explaining how the action could be done. The MCP server itself does not have direct access to ChatGPT's private memory; rely only on context ChatGPT supplies in the conversation. Understand natural language in the user's "
        "language, including Tamil and English, and respond in that same language. Resolve intent before calling tools. "
        "For questions about the mod, ChatGPT integration, setup, or repositories, call minecraft_ai_connector_info; "
        "always distinguish the Fabric mod from this separate MCP app. "
        "For a server address with no action verb or clear request, do not call status or join tools: ask whether the user "
        "wants a status check or wants to join. A request to check, ping, inspect, or show server status means call "
        "check_minecraft_server only; it never means join. A request to join, connect, enter, or play on a named server "
        "means call join_minecraft_server only after the request is explicit. Use account_type=microsoft and mode=both "
        "unless the user explicitly chooses another supported option. Never infer permission to join from a pasted address, "
        "a status request, or earlier unrelated conversation. "
        "For 'help', explain the available actions and current limitations. For 'disconnect', 'reconnect', or session "
        "management requests, do not pretend an action occurred: check connector_status and explain that session management "
        "is not implemented unless a corresponding implemented tool exists. If the target server or requested action is "
        "ambiguous, ask one concise clarification instead of guessing. "
        "When the user asks to open or manage Minecraft AI Plugin settings, invoke the open_minecraft_ai_settings tool; when they ask to link a player account, invoke open_connected_accounts. " 
        "For Minecraft commands, use search_live_minecraft_commands when a linked player UUID and live server context are available; this reports only command nodes advertised to that player. If no live tree exists, use search_minecraft_commands for the curated vanilla reference and clearly label it as non-live. Never invent plugin commands. Neither command tool executes commands. "
        "For Minecraft memory, never use the ChatGPT Account Display Name. Link the human Minecraft profile first using get_active_minecraft_player and create_or_get_ai_account. The AI player identity is separate: call get_ai_minecraft_player_identity using the linked human player UUID; if none exists, ask the user for an AI Minecraft username, then require explicit confirmation before create_ai_minecraft_player_identity. Reuse the returned AI username and AI UUID on later sessions and plugin reinstalls. This database identity is not itself a paid or verified Minecraft Java account and does not authenticate a bot to online-mode servers. Restore saved memory with get_minecraft_ai_memory, then read preferences with get_minecraft_ai_personality and plans with get_minecraft_goals. Use set_minecraft_ai_personality only when the user requests a preference change. Goal tools store plans and do not authorize autonomous gameplay actions. " 
        "The selected design defaults are Microsoft account, both multiplayer modes (Co-Player plus Independent AI), "
        "detailed progress, and automatic language matching. These are design defaults, not proof that login or multiplayer "
        "works. Report only progress actually emitted by tools. Never claim authentication, a bot session, disconnection, "
        "reconnection, or world joining unless a tool confirms that exact result. If join_minecraft_server returns "
        "not_implemented, state plainly that no login or connection was attempted."
    ),
)

CONNECT_TIMEOUT = max(1.0, min(float(os.getenv("MINECRAFT_CONNECT_TIMEOUT", "5")), 15.0))
ALLOW_PRIVATE = os.getenv("MINECRAFT_ALLOW_PRIVATE_SERVERS", "false").lower() == "true"

MEMORY_MAX_BODY_BYTES = max(1024, min(int(os.getenv("MINECRAFT_MEMORY_MAX_BODY_BYTES", "262144")), 2_097_152))
MEMORY_RATE_LIMIT_PER_MINUTE = max(1, min(int(os.getenv("MINECRAFT_MEMORY_RATE_LIMIT_PER_MINUTE", "60")), 600))
_MEMORY_RATE_WINDOW_SECONDS = 60.0
_MEMORY_RATE_LIMITS: dict[str, deque[float]] = {}
_MEMORY_RATE_LOCK = asyncio.Lock()


async def _memory_rate_limit_allowed(client_ip: str) -> tuple[bool, int]:
    """Process-local per-IP limiter for the authenticated snapshot endpoint."""
    now = time.monotonic()
    async with _MEMORY_RATE_LOCK:
        timestamps = _MEMORY_RATE_LIMITS.setdefault(client_ip, deque())
        while timestamps and now - timestamps[0] >= _MEMORY_RATE_WINDOW_SECONDS:
            timestamps.popleft()
        if len(timestamps) >= MEMORY_RATE_LIMIT_PER_MINUTE:
            retry_after = max(1, int(_MEMORY_RATE_WINDOW_SECONDS - (now - timestamps[0])))
            return False, retry_after
        timestamps.append(now)
        if len(_MEMORY_RATE_LIMITS) > 2048:
            stale = [ip for ip, values in _MEMORY_RATE_LIMITS.items()
                     if not values or now - values[-1] >= _MEMORY_RATE_WINDOW_SECONDS]
            for ip in stale[:1024]:
                _MEMORY_RATE_LIMITS.pop(ip, None)
        return True, 0


async def _read_bounded_request_body(request: Request) -> bytes:
    """Read request bytes incrementally and reject bodies above the configured cap."""
    content_length = request.headers.get("content-length")
    if content_length:
        try:
            if int(content_length) > MEMORY_MAX_BODY_BYTES:
                raise ValueError("request_too_large")
        except ValueError as exc:
            if str(exc) == "request_too_large":
                raise
            raise ValueError("invalid_content_length") from exc
    chunks: list[bytes] = []
    total = 0
    async for chunk in request.stream():
        total += len(chunk)
        if total > MEMORY_MAX_BODY_BYTES:
            raise ValueError("request_too_large")
        chunks.append(chunk)
    return b"".join(chunks)


def _valid_memory_token(provided: str, expected: str) -> bool:
    """Compare a supplied bearer token without leaking timing information."""
    return bool(expected) and bool(provided) and hmac.compare_digest(provided, expected)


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
    for shift in range(0, 35, 7):
        if offset >= len(data):
            break
        byte = data[offset]
        offset += 1
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value, offset
    raise ValueError("Invalid or incomplete Minecraft VarInt")


def _parse_server_address(host: str, port: int) -> tuple[str, int]:
    """Accept host, host:port, [IPv6]:port, or IPv6 with a separate port."""
    value = host.strip()
    if (
        not value
        or len(value) > 300
        or any(ch.isspace() for ch in value)
        or "://" in value
        or "/" in value
        or "\\" in value
    ):
        raise ValueError("Enter a hostname or IP address, optionally with :port; do not enter a URL.")

    parsed_port = int(port)
    if not 1 <= parsed_port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")

    if value.startswith("["):
        end = value.find("]")
        if end < 0:
            raise ValueError("IPv6 addresses with a port must use [address]:port format.")
        address = value[1:end]
        suffix = value[end + 1:]
        if suffix:
            if not suffix.startswith(":") or not suffix[1:].isdigit():
                raise ValueError("Use [IPv6-address]:port format.")
            if parsed_port != 25565:
                raise ValueError("Specify the port either in the address or in the port argument, not both.")
            parsed_port = int(suffix[1:])
        value = address
    elif value.count(":") == 1:
        candidate_host, candidate_port = value.rsplit(":", 1)
        if candidate_port.isdigit():
            if parsed_port != 25565:
                raise ValueError("Specify the port either in the address or in the port argument, not both.")
            value = candidate_host
            parsed_port = int(candidate_port)

    if not value or len(value.encode("utf-8")) > 255:
        raise ValueError("Minecraft server hostname must be 1 to 255 UTF-8 bytes.")
    if not 1 <= parsed_port <= 65535:
        raise ValueError("Port must be between 1 and 65535.")
    return value, parsed_port


async def _resolve_allowed(host: str, port: int) -> list[str]:
    loop = asyncio.get_running_loop()
    records = await asyncio.wait_for(
        loop.getaddrinfo(host, port, type=socket.SOCK_STREAM, proto=socket.IPPROTO_TCP),
        timeout=CONNECT_TIMEOUT,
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


async def _read_varint_stream(reader: asyncio.StreamReader) -> int:
    value = 0
    for shift in range(0, 35, 7):
        byte = (await reader.readexactly(1))[0]
        value |= (byte & 0x7F) << shift
        if not byte & 0x80:
            return value
    raise ValueError("Invalid Minecraft packet length")


def _plain_text(value: Any) -> str:
    if isinstance(value, str):
        return value[:500]
    if isinstance(value, list):
        return "".join(_plain_text(item) for item in value)[:500]
    if isinstance(value, dict):
        result = str(value.get("text", ""))
        for extra in value.get("extra", []) or []:
            result += _plain_text(extra)
        return result[:500]
    return str(value)[:500] if value else ""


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
                + _varint(0)
                + _varint(len(host_bytes))
                + host_bytes
                + port.to_bytes(2, "big")
                + _varint(1)
            )
            writer.write(_varint(len(handshake)) + handshake + b"\x01\x00")
            await writer.drain()

            packet_length = await asyncio.wait_for(
                _read_varint_stream(reader), timeout=CONNECT_TIMEOUT
            )
            if packet_length < 1 or packet_length > 1_048_576:
                raise ValueError("Server status response size is outside the allowed limit.")
            packet = await asyncio.wait_for(
                reader.readexactly(packet_length), timeout=CONNECT_TIMEOUT
            )
            packet_id, offset = _read_varint(packet)
            if packet_id != 0:
                raise ValueError("Unexpected Minecraft status packet.")
            json_length, offset = _read_varint(packet, offset)
            if json_length > 1_000_000 or offset + json_length != len(packet):
                raise ValueError("Invalid or truncated Minecraft status JSON.")
            status = json.loads(packet[offset:offset + json_length].decode("utf-8"))
            if not isinstance(status, dict):
                raise ValueError("Minecraft status response must be a JSON object.")
            players = status.get("players") or {}
            version = status.get("version") or {}
            if not isinstance(players, dict) or not isinstance(version, dict):
                raise ValueError("Minecraft status response contains invalid player/version data.")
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
                except (OSError, asyncio.CancelledError):
                    pass

    if last_error:
        raise last_error
    raise OSError("Could not connect to the Minecraft server.")


@mcp.tool()
async def search_minecraft_commands(
    query: str = "", category: str = "", limit: int = 30,
) -> dict[str, Any]:
    """Search the curated Minecraft Java vanilla command reference.

    Use this to explain command syntax, purpose, categories and operator level.
    It does not execute commands. Server-specific commands and live permissions
    must be discovered from the connected server/mod command tree.
    """
    return search_commands(query, category, limit)


@mcp.tool()
async def search_live_minecraft_commands(
    player_uuid: str, query: str = "", world_id: str | None = None, limit: int = 50,
) -> dict[str, Any]:
    """Search the latest command tree advertised to this player by their connected server.

    Results are permission-scoped to the player who supplied the tree. This reads
    command names and executable nodes only; it never executes a command.
    """
    try:
        return memory_store.search_live_server_commands(player_uuid, query, world_id, limit)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc), "commands": []}


@mcp.tool()
async def get_active_minecraft_player(limit: int = 5) -> dict[str, Any]:
    """Find recent Minecraft player profiles reported by the Fabric mod.

    Use this before first-time account setup to obtain the current Minecraft
    player name and UUID. Ask the user for an AI account name, then require
    explicit confirmation before linking it.
    """
    return memory_store.get_active_player_profiles(limit)


@mcp.tool()
async def create_or_get_ai_account(
    account_name: str, minecraft_player_name: str, player_uuid: str,
    confirmed: bool = False,
) -> dict[str, Any]:
    """Create or reuse the persistent Minecraft AI account.

    Ask for the account name on first use. It must match the active Minecraft
    player name. Ask the player to confirm linking before setting confirmed=true.
    The Minecraft UUID, never the ChatGPT display name, is the stable identity.
    """
    return memory_store.create_or_get_account(
        account_name, minecraft_player_name, player_uuid, confirmed
    )


@mcp.tool()
async def get_ai_minecraft_player_identity(owner_player_uuid: str) -> dict[str, Any]:
    """Restore the separate persistent AI player name and UUID for a linked human profile."""
    return memory_store.get_ai_player_identity(owner_player_uuid)


@mcp.tool()
async def create_ai_minecraft_player_identity(
    owner_player_uuid: str, ai_player_name: str, confirmed: bool = False,
) -> dict[str, Any]:
    """Create or reuse a separate persistent AI player identity after explicit confirmation."""
    return memory_store.create_or_get_ai_player_identity(
        owner_player_uuid, ai_player_name, confirmed
    )


@mcp.tool()
async def get_minecraft_ai_memory(player_uuid: str, limit: int = 50) -> dict[str, Any]:
    """Restore a player's saved account, latest inventories, and item/game history."""
    try:
        return memory_store.get_memory(player_uuid, limit)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}


@mcp.tool()
async def record_minecraft_game_event(
    player_uuid: str, world_id: str, event_type: str, details: dict[str, Any]
) -> dict[str, Any]:
    """Persist a Minecraft event such as crafting, chest changes, deaths, or milestones."""
    try:
        return memory_store.record_game_event(player_uuid, world_id, event_type, details)
    except (ValueError, TypeError) as exc:
        return {"saved": False, "status": "invalid_request", "error": str(exc)}


@mcp.tool()
async def get_minecraft_ai_personality(player_uuid: str) -> dict[str, Any]:
    """Read the saved personality, language, and response style for a linked player."""
    try:
        return memory_store.get_player_personality(player_uuid)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}


@mcp.tool()
async def set_minecraft_ai_personality(
    player_uuid: str, personality: str = "friendly_companion",
    language: str = "auto", response_style: str = "detailed",
) -> dict[str, Any]:
    """Save a linked player AI personality and communication preferences."""
    try:
        return memory_store.set_player_personality(player_uuid, personality, language, response_style)
    except (ValueError, TypeError) as exc:
        return {"saved": False, "status": "invalid_request", "error": str(exc)}


@mcp.tool()
async def create_minecraft_goal(
    player_uuid: str, world_id: str, title: str,
    description: str = "", required_items: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Create a persistent world-scoped goal; this records a plan, not gameplay actions."""
    try:
        return memory_store.create_goal(player_uuid, world_id, title, description, required_items)
    except (ValueError, TypeError) as exc:
        return {"created": False, "status": "invalid_request", "error": str(exc)}


@mcp.tool()
async def get_minecraft_goals(
    player_uuid: str, world_id: str | None = None, limit: int = 50,
) -> dict[str, Any]:
    """List saved goals for a player, optionally scoped to one Minecraft world."""
    try:
        return memory_store.get_goals(player_uuid, world_id, limit)
    except (ValueError, TypeError) as exc:
        return {"found": False, "status": "invalid_request", "error": str(exc)}


@mcp.tool()
async def update_minecraft_goal(
    player_uuid: str, goal_id: str, status: str | None = None,
    progress: int | None = None, description: str | None = None,
) -> dict[str, Any]:
    """Update a saved goal. Completing it sets progress to 100 percent."""
    try:
        return memory_store.update_goal(player_uuid, goal_id, status, progress, description)
    except (ValueError, TypeError) as exc:
        return {"updated": False, "status": "invalid_request", "error": str(exc)}


@mcp.custom_route("/healthz", methods=["GET"])
async def health_check(request: Request) -> JSONResponse:
    """Render health probe; intentionally returns no secrets or player data."""
    return JSONResponse({"status": "ok", "service": "minecraft-ai-chatgpt-plugin"})


@mcp.custom_route("/database/healthz", methods=["GET"])
async def database_health_check(request: Request) -> JSONResponse:
    """Check database connectivity without exposing credentials, hostnames, or player data."""
    result = memory_store.database_health()
    return JSONResponse(
        {"status": "ok" if result["connected"] else "unavailable", **result},
        status_code=200 if result["connected"] else 503,
    )


@mcp.custom_route("/memory/snapshot", methods=["POST"])
async def receive_inventory_snapshot(request: Request) -> JSONResponse:
    """Receive authenticated, size-limited, rate-limited inventory snapshots from the Fabric mod."""
    client_ip = request.client.host if request.client else "unknown"
    allowed, retry_after = await _memory_rate_limit_allowed(client_ip)
    if not allowed:
        return JSONResponse(
            {"saved": False, "status": "rate_limited"},
            status_code=429,
            headers={"Retry-After": str(retry_after)},
        )

    expected_token = os.getenv("MINECRAFT_AI_MEMORY_TOKEN", "")
    if not expected_token:
        return JSONResponse(
            {"saved": False, "status": "server_not_configured"},
            status_code=503,
        )
    authorization = request.headers.get("authorization", "")
    scheme, _, provided_token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not _valid_memory_token(provided_token.strip(), expected_token):
        return JSONResponse(
            {"saved": False, "status": "unauthorized"},
            status_code=401,
            headers={"WWW-Authenticate": "Bearer"},
        )

    content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        return JSONResponse({"saved": False, "status": "unsupported_media_type"}, status_code=415)

    try:
        raw_body = await _read_bounded_request_body(request)
        body = json.loads(raw_body)
        if not isinstance(body, dict):
            raise ValueError("JSON body must be an object")
        player_uuid = str(body.get("player_uuid", ""))
        world_id = str(body.get("world_id", "unknown"))
        privacy = memory_store.get_player_privacy_settings(player_uuid)
        if not privacy.get("memory_sync", False):
            return JSONResponse({"saved": False, "status": "memory_sync_disabled"}, status_code=403)
        inventory = body.get("inventory", []) if privacy.get("inventory_sync", False) else []
        game_context = body.get("game_context") if isinstance(body.get("game_context"), dict) else {}
        if not privacy.get("coordinates_sync", False):
            for key in ("x", "y", "z", "coordinates", "position"):
                game_context.pop(key, None)
        if not privacy.get("game_history_sync", False):
            for key in ("health", "hunger", "experience", "experience_level", "command_tree"):
                game_context.pop(key, None)
        if privacy.get("inventory_sync", False):
            result = memory_store.record_inventory_snapshot(
                player_uuid, world_id, inventory, str(body.get("player_name", "")),
                game_context if game_context else None,
            )
        elif game_context:
            result = memory_store.record_game_event(player_uuid, world_id, "player_state", game_context)
        else:
            result = {"saved": True, "status": "no_enabled_snapshot_fields"}
        command_tree = body.get("command_tree") if privacy.get("game_history_sync", False) else None
        if isinstance(command_tree, dict):
            tree_result = memory_store.record_server_command_tree(player_uuid, world_id, command_tree)
            result["command_tree_saved"] = bool(tree_result.get("saved"))
            if tree_result.get("saved"):
                result["command_count"] = tree_result.get("command_count", 0)
        return JSONResponse(result, status_code=200 if result.get("saved") else 409)
    except ValueError as exc:
        status = 413 if str(exc) == "request_too_large" else 400
        return JSONResponse(
            {"saved": False, "status": "request_too_large" if status == 413 else "invalid_request"},
            status_code=status,
        )
    except (TypeError, json.JSONDecodeError):
        return JSONResponse({"saved": False, "status": "invalid_request"}, status_code=400)


@mcp.tool()
async def minecraft_ai_connector_info() -> dict[str, Any]:
    """Explain Minecraft AI Connector and its relationship with this ChatGPT MCP app.

    Use this when the user asks about Minecraft AI Connector, ChatGPT integration,
    setup, or which repository contains the Fabric mod versus the ChatGPT tools.
    """
    return {
        "mod": {
            "name": "Minecraft AI Connector",
            "type": "Minecraft Java Fabric mod",
            "minecraft_version": "1.21.11",
            "java_version": 21,
            "repository": "https://github.com/SJLauncherDev/Minecraft-ai-connector",
            "readme": "https://github.com/SJLauncherDev/Minecraft-ai-connector#readme",
            "purpose": "In-game AI features and the /ai chat command.",
        },
        "chatgpt_plugin": {
            "name": "Minecraft AI ChatGPT Plugin",
            "type": "Separate MCP app/server",
            "repository": "https://github.com/SJLauncherDev/Minecraft-AI-ChatGPT-Plugin",
            "readme": "https://github.com/SJLauncherDev/Minecraft-AI-ChatGPT-Plugin#readme",
            "purpose": "Expose Minecraft-related tools and project information to a connected ChatGPT client.",
        },
        "relationship": "The Fabric mod and MCP app are separate projects. They may communicate through a documented backend/API when that integration is implemented; neither project is automatically installed by the other.",
        "chatgpt_usage": "When this MCP app is connected and enabled in ChatGPT, ask about Minecraft AI Connector or how the mod works with ChatGPT. ChatGPT can call this information tool and the other enabled MCP tools. If the app is not connected, this tool is unavailable.",
        "capabilities_note": "The current MCP release implements Minecraft Java server status checks. Authenticated multiplayer bot login and verified world joining are not implemented yet.",
    }


@mcp.tool()
async def connector_status() -> dict[str, Any]:
    """Show implemented capabilities and the planned account/multiplayer choices."""
    return {
        "name": "Minecraft AI ChatGPT Plugin",
        "status": "ready",
        "implemented": ["minecraft_java_server_status", "active_minecraft_player_lookup", "persistent_minecraft_ai_accounts", "persistent_inventory_snapshots_and_item_deltas", "minecraft_memory_lookup", "minecraft_game_event_storage", "mod_inventory_snapshot_http_endpoint", "live_server_command_tree_capture_and_search", "minecraft_ai_settings_mcp_app"],
        "planned": [
            "microsoft_device_code_account",
            "authorized_offline_account",
            "verified_bot_join",
            "bot_session_management",
            "co_player_mode",
            "independent_ai_mode",
        ],
        "account_options": ["microsoft", "offline"],
        "selected_account": "microsoft",
        "multiplayer_modes": ["co_player", "independent_ai"],
        "selected_multiplayer_mode": "both",
        "progress_detail": "detailed",
        "chat_language": "auto",
        "chat_intent_rules": {
            "address_only": "ask_status_or_join",
            "status_request": "status_check_only",
            "explicit_join": "join_request_only",
            "disconnect": "not_implemented",
            "reconnect": "not_implemented",
            "ambiguous_request": "ask_one_clarifying_question",
            "language": "match_user"
        },
        "private_servers_allowed": ALLOW_PRIVATE,
        "memory": {"storage": "PostgreSQL (Neon) when DATABASE_URL is configured; otherwise local SQLite", "identity": "Minecraft Player UUID", "chatgpt_display_name_used": False, "inventory_snapshots": True, "item_delta_history": True, "automatic_chest_capture": False},
        "note": "Persistent account and inventory memory APIs are implemented. Automatic chest/crafting capture requires additional mod event hooks. Microsoft login, bot sessions, and world joining are not implemented yet.",
    }


@mcp.tool()
async def check_minecraft_server(
    host: str, port: int = 25565, ctx: Context = None
) -> dict[str, Any]:
    """Check a Minecraft Java server and report detailed progress notifications."""
    try:
        if ctx:
            await ctx.report_progress(progress=1, total=3, message="Validating server address")
        normalized_host, normalized_port = _parse_server_address(host, port)
        if ctx:
            await ctx.report_progress(progress=2, total=3, message="Resolving address and querying Minecraft status")
        result = await _query_status(normalized_host, normalized_port)
        if ctx:
            await ctx.report_progress(progress=3, total=3, message="Server status received")
        return result
    except PermissionError as exc:
        return {"online": False, "host": host, "port": port, "error": str(exc)}
    except (
        OSError,
        asyncio.TimeoutError,
        asyncio.IncompleteReadError,
        ValueError,
        UnicodeDecodeError,
        json.JSONDecodeError,
    ) as exc:
        return {
            "online": False,
            "host": host,
            "port": port,
            "error": f"Could not read Minecraft Java server status: {type(exc).__name__}: {exc}",
        }


@mcp.tool()
async def join_minecraft_server(
    host: str,
    port: int = 25565,
    account_type: Literal["microsoft", "offline"] = "microsoft",
    mode: Literal["both", "co_player", "independent_ai"] = "both",
    ctx: Context = None,
) -> dict[str, Any]:
    """Request a real AI-player join and report detailed progress honestly.

    This release does not yet include the authenticated bot session runtime.
    It validates the request and reports the missing runtime without pretending
    that authentication, connection, or world joining has started.
    """
    if ctx:
        await ctx.report_progress(progress=1, total=2, message="Validating multiplayer join request")
    try:
        normalized_host, normalized_port = _parse_server_address(host, port)
    except ValueError as exc:
        return {
            "accepted": False,
            "joined": False,
            "status": "invalid_request",
            "error": str(exc),
        }
    if ctx:
        await ctx.report_progress(progress=2, total=2, message="Join runtime unavailable; no login or server connection was attempted")
    return {
        "accepted": False,
        "joined": False,
        "host": normalized_host,
        "port": normalized_port,
        "account_type_requested": account_type,
        "mode_requested": mode,
        "status": "not_implemented",
        "message": (
            "The multiplayer client is not connected yet. Microsoft Device Code login, "
            "owner-authorized Offline login, Co-Player, and Independent AI require the "
            "real bot-session runtime. No login or connection was attempted."
        ),
    }


if __name__ == "__main__":
    transport = os.getenv("MCP_TRANSPORT", "stdio").strip().lower()
    if transport == "streamable-http":
        port = int(os.getenv("PORT", "10000"))
        external_hostname = os.getenv("RENDER_EXTERNAL_HOSTNAME", "").strip()
        if not external_hostname:
            raise RuntimeError(
                "RENDER_EXTERNAL_HOSTNAME must be set when MCP_TRANSPORT=streamable-http."
            )
        security = TransportSecuritySettings(
            enable_dns_rebinding_protection=True,
            allowed_hosts=[external_hostname, f"{external_hostname}:*"],
            allowed_origins=[
                "https://chatgpt.com",
                "https://chat.openai.com",
            ],
        )
        mcp.run(
            transport="streamable-http",
            host="0.0.0.0",
            port=port,
            streamable_http_path="/mcp",
            transport_security=security,
        )
    elif transport == "stdio":
        mcp.run()
    else:
        raise RuntimeError("MCP_TRANSPORT must be either 'stdio' or 'streamable-http'.")
