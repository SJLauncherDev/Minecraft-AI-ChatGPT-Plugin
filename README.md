# Minecraft AI ChatGPT Plugin

A standalone MCP server that connects ChatGPT to Minecraft Java multiplayer utilities. This repository is separate from the **Minecraft AI Connector Fabric mod**.

## License

Original project code owned by SJLauncherDev in this repository is licensed under the **Minecraft AI Connector License (MACL) v1.0**. See [LICENSE](LICENSE) for the complete terms.

Commercial use, modification, redistribution, and sale are permitted when the license is followed. **Attribution to Minecraft AI Connector / SJLauncherDev is mandatory** when distributing the Software or modified versions. Modified distributions must identify their changes. Third-party components remain under their respective licenses; MACL does not relicense them.

## ChatGPT conversation behavior

When this MCP app is connected and a user asks ChatGPT about **Minecraft AI Connector**, the app provides a dedicated `minecraft_ai_connector_info` tool. Its tool description and response explain that the Fabric mod and this MCP plugin are separate projects, how they complement each other, and where to find each README. ChatGPT decides when to call connected tools; this repository cannot force responses in chats where the app is not connected or available.

## Persistent Minecraft AI account and memory

The MCP server supports a Neon/PostgreSQL memory store when `DATABASE_URL` is configured, while retaining SQLite for local development. The linked human Minecraft profile is the owner key. Separately, the AI player identity has its own user-chosen Minecraft-style username and generated UUID; the identity record is restored by the linked owner UUID after plugin reinstall. The ChatGPT Account Display Name is never used. The generated UUID is an application identity only: it does not create a Mojang/Microsoft Java account, prove ownership of a Minecraft username, or authenticate a bot to online-mode servers. The secret-free database readiness check is available at `/database/healthz`; it reports only whether the configured database is reachable and whether the backend is PostgreSQL or SQLite. It never returns the connection string, password, hostname, or player data.

Implemented MCP tools include `get_active_minecraft_player`, `create_or_get_ai_account`, `create_ai_minecraft_player_identity`, `get_ai_minecraft_player_identity`, `get_minecraft_ai_memory`, and `record_minecraft_game_event`. The Fabric mod can send inventory snapshots to `/memory/snapshot`; the server records current inventory per world and item-count deltas as collected or used/removed history. The mod sends a snapshot when its inventory changes and periodically (every 200 game ticks) while connected. Each snapshot also records the current dimension, coordinates, health, hunger, and experience level as a player-state game event. Chest contents and crafting-specific events are not automatically captured yet; they require additional container/crafting event hooks.
The `search_minecraft_commands` tool provides a curated Minecraft Java vanilla command reference with syntax, category, description and minimum operator level. The Fabric mod also captures the Brigadier command tree advertised to the connected player and sends it through the authenticated `/memory/snapshot` endpoint. `search_live_minecraft_commands` searches that latest permission-scoped tree, including plugin commands exposed by the server. It reports only command paths and executable flags; it never executes commands. The server tree is player-specific and may omit commands hidden by permissions.

For Mod-to-Plugin sync, run the MCP server with `MCP_TRANSPORT=streamable-http`, set a long random `MINECRAFT_AI_MEMORY_TOKEN` on the server, and pass the same token to the Minecraft client as `-Dminecraftaiconnector.memoryToken=...`. Set `-Dminecraftaiconnector.memoryUrl=https://YOUR_HOST/memory/snapshot` (or your trusted LAN URL). Keep the endpoint behind HTTPS or a trusted private network. The token is not stored in the mod JAR. Without `DATABASE_URL`, the local SQLite file is `data/minecraft_ai_memory.sqlite3`; back it up with the server stopped or using a consistent SQLite backup method.

## Connected Accounts settings UI

The plugin exposes an interactive MCP App at `ui://minecraft-ai-connector/connected-accounts.html` through the `open_connected_accounts` tool. It lists UUID-linked Minecraft AI accounts and recent Fabric-reported player profiles. A user must select a profile, enter the exact Minecraft player name as the AI Account name, and tick an explicit ownership/authorization confirmation before linking. The backend independently validates the name match, UUID, and confirmation; the UI is not the security boundary. The UI does not request Microsoft credentials and does not offer account deletion/unlinking, so stored memory is not accidentally erased.

The app uses the official MCP Apps extension in MCP Python SDK 2.x and the `@modelcontextprotocol/ext-apps` browser SDK. Hosts that do not support MCP Apps can still use the ordinary account tools.

## Minecraft AI Settings UI

The plugin exposes a full in-chat settings MCP App at `ui://minecraft-ai-connector/settings.html` through the `open_minecraft_ai_settings` tool. It includes Overview, Accounts, AI Memory, Personality, Goals, Permissions, and Privacy sections. The selected linked account is resolved by Minecraft Player UUID.

The UI reads linked accounts, saved inventory/game memory, personality preferences, and goals from the existing backend tools. Personality changes and goal creation/status updates are persisted through those tools. Account creation/linking remains in the dedicated Connected Accounts panel and still requires explicit confirmation.

The Privacy section stores per-player opt-in controls for master Memory Sync, inventory, coordinates, and game history. All four settings default to OFF. The `/memory/snapshot` endpoint enforces these preferences server-side: when master sync is OFF it rejects new snapshots with HTTP 403; when a category is OFF its corresponding fields are discarded before storage. Turning sync off does not erase earlier stored records. The Fabric client also has its own local privacy switches; both the client-side switch and the plugin-side permission must allow a category before new data is stored. In Minecraft, use `/aiprivacy` to inspect local settings and `/aiprivacy memory on|off`, `/aiprivacy inventory on|off`, `/aiprivacy coordinates on|off`, `/aiprivacy history on|off` to manage them.

Permission preferences are stored per linked human Minecraft UUID and the Settings app includes a separate persistent AI player identity card. These preferences are not yet enforced by every gameplay tool; Microsoft OAuth, data export, and permanent deletion are not implemented. The AI identity is not a real Microsoft-authenticated account.

To open it in a compatible ChatGPT MCP Apps host, ask: **“Open Minecraft AI Settings.”**

## Current scope

- MCP server using the official Python MCP SDK 2.x, including the MCP Apps extension.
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
| `minecraft_ai_connector_info` | Explains the separate Fabric mod, how it relates to this ChatGPT MCP app, and links to both projects. |
| `check_minecraft_server` | Queries a Java server's status and player sample. |
| `join_minecraft_server` | Reports bot-join capability status; currently not implemented. |
| `get_active_minecraft_player` | Finds the latest Minecraft player name and UUID reported by the mod for first-time setup. |
| `search_minecraft_commands` | Searches the curated vanilla Java command reference. |
| `search_live_minecraft_commands` | Searches the latest live command tree reported by the mod for a specific player UUID. |
| `create_or_get_ai_account` | Links the human Minecraft profile after explicit confirmation. |
| `create_ai_minecraft_player_identity` | Creates a separate AI username and generated persistent UUID after confirmation. |
| `get_ai_minecraft_player_identity` | Restores the same AI identity after plugin reinstall. |
| `get_minecraft_ai_memory` | Restores saved inventory and game history for a Minecraft UUID. |
| `record_minecraft_game_event` | Stores user-approved game event records. |

## Multiplayer design documents

- [Account providers and multiplayer modes](docs/ACCOUNT_AND_MULTIPLAYER.md) — Microsoft Device Code, authorized Offline profiles, Co-Player and Independent AI design.
- [Bot client compatibility](docs/BOT_CLIENT_COMPATIBILITY.md) — Minecraft 1.21.11 protocol/client compatibility and verification gates.

The Java bot-client module currently performs a status-only compatibility probe. It does not log in or join a world.

## Related project: Minecraft AI Connector Mod

- [Minecraft AI Connector](https://github.com/SJLauncherDev/Minecraft-ai-connector) — separate Fabric mod for in-game AI.
- [Mod README and setup](https://github.com/SJLauncherDev/Minecraft-ai-connector#readme)
- This repository — standalone ChatGPT MCP integration and future headless multiplayer bot service.

These are two independent projects/repositories. They communicate through the authenticated memory snapshot endpoint when both are configured; neither is required to build the other.

## Deploy on Render (public HTTPS MCP endpoint)

The repository includes a Render Blueprint at `render.yaml`. The current Blueprint uses Render's Free web-service plan and does not attach a persistent disk.

1. In Render, create a Blueprint and select this GitHub repository.
2. Confirm the web service is on the Free plan before deploying.
3. Render generates `MINECRAFT_AI_MEMORY_TOKEN` as a secret. Keep it private; do not paste it into ChatGPT or commit it to Git.
4. Optionally configure Neon as described below, then verify `https://YOUR-SERVICE.onrender.com/healthz` returns `{"status":"ok","service":"minecraft-ai-chatgpt-plugin"}`.
5. The Streamable HTTP MCP endpoint is `https://YOUR-SERVICE.onrender.com/mcp`.

**Persistent memory with Neon:** PostgreSQL support is integrated. Create a Neon project, open its Connect dialog, select the database/role, enable Connection pooling, and copy the pooled connection string (hostname contains `-pooler`). In Render → service → Environment, add `DATABASE_URL` with that value, then redeploy. Keep the URL secret and never commit it. The app automatically creates its memory tables on first use. SQLite remains the fallback for local development when `DATABASE_URL` is absent. Existing SQLite data is not automatically copied into Neon; start with a new Neon database or plan a separate migration if existing records must be retained. Render Free services may spin down when idle, but database records are stored externally in Neon.

The inventory snapshot endpoint requires `Authorization: Bearer <MINECRAFT_AI_MEMORY_TOKEN>`. It rejects non-JSON requests, limits request bodies to 256 KiB by default (configurable with `MINECRAFT_MEMORY_MAX_BODY_BYTES`, capped at 2 MiB), and rate-limits each source IP to 60 requests per minute by default (`MINECRAFT_MEMORY_RATE_LIMIT_PER_MINUTE`, capped at 600). Requests over the body limit receive HTTP 413; requests over the rate limit receive HTTP 429 with `Retry-After`. These limits are process-local; deployments with multiple workers or instances should also enforce limits at the hosting gateway/reverse proxy. Keep the endpoint behind HTTPS. The public health check does not expose account or database information. For local stdio development, leave `MCP_TRANSPORT=stdio` (the default); Render sets `MCP_TRANSPORT=streamable-http` and supplies the service hostname and port.

### Test the deployed MCP endpoint

Run the **Remote MCP smoke test** workflow from GitHub Actions (`Actions` → `Remote MCP smoke test` → `Run workflow`); it also runs automatically on pushes to `main`. It initializes a real Streamable HTTP MCP session, lists tools, and calls `connector_status`. A browser GET to `/mcp` is not a valid MCP protocol test and may return a missing-session-ID error.
