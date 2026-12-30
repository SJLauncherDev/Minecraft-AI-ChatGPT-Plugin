"""Version-aware reference for common Minecraft Java Edition commands.

This is a curated vanilla reference, not a live server command tree. Server plugins,
datapacks and permissions can add or remove commands; ask the live server/mod for
its command tree before claiming a command is available.
"""
from __future__ import annotations

COMMANDS = [
    ("help", "help [<command>]", "utility", "Shows command help.", 0),
    ("list", "list", "players", "Lists online players.", 0),
    ("msg", "msg <targets> <message>", "chat", "Sends a private message.", 0),
    ("tell", "tell <targets> <message>", "chat", "Alias of msg.", 0),
    ("w", "w <targets> <message>", "chat", "Alias of msg.", 0),
    ("me", "me <action>", "chat", "Displays an action message.", 0),
    ("say", "say <message>", "chat", "Broadcasts a server message.", 2),
    ("teammsg", "teammsg <message>", "chat", "Sends a message to your team.", 0),
    ("tm", "tm <message>", "chat", "Alias of teammsg.", 0),
    ("tellraw", "tellraw <targets> <message>", "chat", "Sends formatted JSON text.", 2),
    ("trigger", "trigger <objective> [add|set]", "scoreboard", "Changes an enabled trigger objective.", 0),
    ("seed", "seed", "world", "Shows the world seed.", 0),
    ("time", "time <set|add|query> ...", "world", "Reads or changes world time.", 2),
    ("weather", "weather <clear|rain|thunder> [duration]", "world", "Changes weather.", 2),
    ("difficulty", "difficulty <peaceful|easy|normal|hard>", "world", "Sets world difficulty.", 2),
    ("gamemode", "gamemode <mode> [<target>]", "player", "Changes a player's game mode.", 2),
    ("defaultgamemode", "defaultgamemode <mode>", "player", "Sets the default game mode.", 2),
    ("give", "give <targets> <item> [<count>]", "items", "Gives items to players.", 2),
    ("clear", "clear [<targets>] [<item>] [<maxCount>]", "items", "Clears matching inventory items.", 2),
    ("item", "item <replace|modify> ...", "items", "Edits item slots or item components.", 2),
    ("enchant", "enchant <targets> <enchantment> [<level>]", "items", "Applies an enchantment.", 2),
    ("effect", "effect <give|clear> ...", "player", "Applies or clears status effects.", 2),
    ("experience", "experience <add|set|query> ...", "player", "Manages player experience.", 2),
    ("xp", "xp <add|set|query> ...", "player", "Alias of experience.", 2),
    ("kill", "kill [<targets>]", "player", "Kills selected entities.", 2),
    ("teleport", "teleport <targets> <location|destination>", "movement", "Teleports entities.", 2),
    ("tp", "tp <targets> <location|destination>", "movement", "Alias of teleport.", 2),
    ("spawnpoint", "spawnpoint [<targets>] [<pos>]", "player", "Sets a player's respawn point.", 2),
    ("setworldspawn", "setworldspawn [<pos>]", "world", "Sets the world spawn.", 2),
    ("locate", "locate <structure|biome|poi> ...", "world", "Finds a structure, biome or point of interest.", 2),
    ("place", "place <feature|jigsaw|structure|template> ...", "world", "Places a configured world feature or structure.", 2),
    ("summon", "summon <entity> [<pos>] [<nbt>]", "entities", "Summons an entity.", 2),
    ("ride", "ride <target> <mount|dismount> ...", "entities", "Controls entity riding.", 2),
    ("data", "data <get|merge|modify|remove> ...", "data", "Reads or edits entity, block or storage data.", 2),
    ("execute", "execute <subcommand> ...", "logic", "Runs a command with a changed execution context.", 2),
    ("function", "function <name>", "datapack", "Runs a datapack function.", 2),
    ("schedule", "schedule <function> ...", "datapack", "Schedules a function.", 2),
    ("scoreboard", "scoreboard <objectives|players> ...", "scoreboard", "Manages scoreboard objectives and scores.", 2),
    ("bossbar", "bossbar <add|remove|set|get> ...", "ui", "Manages boss bars.", 2),
    ("title", "title <targets> <clear|reset|title|subtitle|actionbar|times> ...", "ui", "Displays title and action-bar text.", 2),
    ("particle", "particle <name> [<pos>] ...", "effects", "Displays particles.", 2),
    ("playsound", "playsound <sound> <source> <targets> ...", "effects", "Plays a sound for players.", 2),
    ("stopsound", "stopsound <targets> [<source>] [<sound>]", "effects", "Stops sounds for players.", 2),
    ("advancement", "advancement <grant|revoke> ...", "progress", "Changes advancement progress.", 2),
    ("recipe", "recipe <give|take> ...", "progress", "Unlocks or removes recipes.", 2),
    ("gamerule", "gamerule <rule> [<value>]", "world", "Reads or changes a gamerule.", 2),
    ("setblock", "setblock <pos> <block> [<mode>]", "blocks", "Changes one block.", 2),
    ("fill", "fill <from> <to> <block> [<mode>]", "blocks", "Fills a region with blocks.", 2),
    ("clone", "clone <begin> <end> <destination> ...", "blocks", "Copies a region.", 2),
    ("forceload", "forceload <add|remove|query> ...", "world", "Manages forced-loaded chunks.", 2),
    ("worldborder", "worldborder <add|set|center|damage|warning|get> ...", "world", "Manages the world border.", 2),
    ("op", "op <targets>", "server_admin", "Grants operator privileges.", 3),
    ("deop", "deop <targets>", "server_admin", "Removes operator privileges.", 3),
    ("ban", "ban <targets> [<reason>]", "server_admin", "Bans players.", 3),
    ("ban-ip", "ban-ip <target> [<reason>]", "server_admin", "Bans an IP address.", 3),
    ("pardon", "pardon <targets>", "server_admin", "Removes a player ban.", 3),
    ("pardon-ip", "pardon-ip <target>", "server_admin", "Removes an IP ban.", 3),
    ("kick", "kick <targets> [<reason>]", "server_admin", "Removes players from the server.", 2),
    ("whitelist", "whitelist <add|remove|list|on|off|reload> ...", "server_admin", "Manages the allowlist.", 3),
    ("stop", "stop", "server_admin", "Stops the server.", 4),
    ("save-all", "save-all [flush]", "server_admin", "Saves world data.", 4),
    ("save-off", "save-off", "server_admin", "Disables automatic world saving.", 4),
    ("save-on", "save-on", "server_admin", "Enables automatic world saving.", 4),
    ("reload", "reload", "server_admin", "Reloads datapacks and resources where supported.", 2),
    ("datapack", "datapack <enable|disable|list> ...", "datapack", "Manages datapacks.", 2),
    ("debug", "debug <start|stop|function> ...", "debug", "Runs server profiling/debug actions.", 3),
    ("publish", "publish", "singleplayer", "Opens a singleplayer world to LAN.", 4),
]

def search_commands(query: str = "", category: str = "", limit: int = 30) -> dict:
    q = (query or "").strip().lower().lstrip("/")
    cat = (category or "").strip().lower()
    try:
        cap = max(1, min(int(limit), 100))
    except (TypeError, ValueError):
        cap = 30
    rows = []
    for name, syntax, group, description, op_level in COMMANDS:
        if cat and group != cat:
            continue
        haystack = " ".join((name, syntax, group, description)).lower()
        if q and q not in haystack:
            continue
        rows.append({"name": name, "syntax": syntax, "category": group,
                     "description": description, "minimum_op_level": op_level,
                     "requires_operator": op_level > 0})
    return {"edition": "Java", "reference": "curated_vanilla",
            "server_specific_commands_included": False,
            "note": "Actual availability depends on Minecraft version, server command tree, datapacks, mods, plugins and permissions. This reference explains commands; it does not execute them.",
            "count": len(rows[:cap]), "commands": rows[:cap]}
