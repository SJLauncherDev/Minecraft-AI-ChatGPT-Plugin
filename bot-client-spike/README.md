# Bot Client Compatibility Spike

This isolated Java 21 module belongs to the ChatGPT Plugin repository. It tests the Minecraft Java 1.21.11 protocol client without adding networking dependencies to the Fabric mod.

## Current capability

The probe performs a Minecraft server status handshake and reports server version/protocol. It does **not** authenticate, log in, spawn a player, or join a world.

## Run

From this repository root:

```bash
gradle :bot-client-spike:run --args="play.example.net 25565"
```

## Dependency

Uses the MCProtocolLib 1.21.11 snapshot line. The exact compatibility reference is https://github.com/GeyserMC/MCProtocolLib/commit/a6b077e482062d7ab4a53dfb1563f9912c305e4c. The snapshot must be pinned to an immutable revision before production use.

## Next gates

1. Verify status handshake against an owner-controlled 1.21.11 server (protocol 774).
2. Implement Microsoft Device Code login with protected token storage.
3. Implement Offline identity only for explicitly authorized offline-mode test servers.
4. Verify real login, join, chat, disconnect, and stop events before enabling multiplayer tools.
