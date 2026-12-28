# Minecraft AI ChatGPT Plugin

A standalone MCP server that connects ChatGPT to Minecraft Java multiplayer utilities. This repository is separate from the **Minecraft AI Connector Fabric mod**.

## Current scope

- MCP server using the official Python MCP SDK.
- Minecraft Java server status checks (host + port).
- A clearly separated multiplayer bot-session interface.
- Safe defaults: no credentials in chat, no automatic authentication fallback, and private/LAN targets are disabled unless explicitly enabled by the operator.

## Status

**Initial scaffold.** Server status checking is the first implementation milestone. Actual multiplayer login/join is not implemented yet; the join tool reports this honestly and never claims a player joined.

## Requirements

- Python 3.11+
- An MCP-compatible ChatGPT app/client and an eligible account/workspace.
- Public HTTPS hosting for remote ChatGPT connections (local stdio is available for development).

> ChatGPT subscription and OpenAI API billing are separate. This MCP server does not require an OpenAI API key for its current status-check tools.

## Run locally (stdio)

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r backend/requirements.txt
python -m backend.mcp_server
```

## Configuration

- `MINECRAFT_ALLOW_PRIVATE_SERVERS=false` by default. Set to `true` only when you operate the MCP server in a trusted private network and intentionally need LAN targets.
- `MINECRAFT_CONNECT_TIMEOUT=5` controls the TCP connection timeout.

Do not paste Microsoft passwords, access tokens, refresh tokens, or session secrets into ChatGPT conversations. Microsoft authentication for a future bot client must use a secure device-code flow and store tokens outside chat.

## MCP tools

| Tool | Purpose |
|---|---|
| `connector_status` | Reports plugin readiness and implemented capabilities. |
| `check_minecraft_server` | Queries a Java server's status and player sample. |
| `join_minecraft_server` | Reports bot-join capability status; currently not implemented. |

## Multiplayer design documents

- [Account providers and multiplayer modes](docs/ACCOUNT_AND_MULTIPLAYER.md) — Microsoft Device Code, authorized Offline profiles, Co-Player and Independent AI design.
- [Bot client compatibility](docs/BOT_CLIENT_COMPATIBILITY.md) — Minecraft 1.21.11 protocol/client compatibility and verification gates.

The Java bot-client module currently performs a status-only compatibility probe. It does not log in or join a world.

## Related project: Minecraft AI Connector Mod

- [Minecraft AI Connector](https://github.com/SJLauncherDev/Minecraft-ai-connector) — separate Fabric mod for in-game AI.
- [Mod README and setup](https://github.com/SJLauncherDev/Minecraft-ai-connector#readme)
- This repository — standalone ChatGPT MCP integration and future headless multiplayer bot service.

These are two independent projects/repositories. They may communicate through a documented API later, but neither is required to build the other.
