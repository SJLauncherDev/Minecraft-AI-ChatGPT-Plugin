"""Persistent Minecraft AI account and inventory memory (SQLite)."""
from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _db_path() -> str:
    path = Path(os.getenv("MINECRAFT_AI_MEMORY_DB", "data/minecraft_ai_memory.sqlite3"))
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(_db_path(), timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    return connection


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def initialize() -> None:
    with _connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS ai_accounts (
            account_id TEXT PRIMARY KEY,
            account_name TEXT NOT NULL,
            player_name TEXT NOT NULL,
            player_uuid TEXT NOT NULL UNIQUE,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS player_profiles (
            player_uuid TEXT PRIMARY KEY,
            player_name TEXT NOT NULL,
            world_id TEXT NOT NULL,
            last_seen TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS inventory_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_uuid TEXT NOT NULL,
            world_id TEXT NOT NULL,
            captured_at TEXT NOT NULL,
            inventory_json TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS inventory_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_uuid TEXT NOT NULL,
            world_id TEXT NOT NULL,
            item_id TEXT NOT NULL,
            delta INTEGER NOT NULL,
            event_type TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS game_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            player_uuid TEXT NOT NULL,
            world_id TEXT NOT NULL,
            event_type TEXT NOT NULL,
            details_json TEXT NOT NULL,
            recorded_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS player_preferences (
            player_uuid TEXT PRIMARY KEY,
            personality TEXT NOT NULL DEFAULT 'friendly_companion',
            language TEXT NOT NULL DEFAULT 'auto',
            response_style TEXT NOT NULL DEFAULT 'detailed',
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS goals (
            goal_id TEXT PRIMARY KEY,
            player_uuid TEXT NOT NULL,
            world_id TEXT NOT NULL,
            title TEXT NOT NULL,
            description TEXT NOT NULL,
            status TEXT NOT NULL,
            progress INTEGER NOT NULL DEFAULT 0,
            required_items_json TEXT NOT NULL DEFAULT '[]',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_goals_player_world
            ON goals(player_uuid, world_id, status, updated_at DESC);
        CREATE INDEX IF NOT EXISTS idx_snapshots_player_world
            ON inventory_snapshots(player_uuid, world_id, id DESC);
        CREATE INDEX IF NOT EXISTS idx_inventory_events_player
            ON inventory_events(player_uuid, id DESC);
        CREATE INDEX IF NOT EXISTS idx_game_events_player
            ON game_events(player_uuid, id DESC);
        """)


def create_or_get_account(account_name: str, player_name: str, player_uuid: str,
                          confirmed: bool) -> dict[str, Any]:
    initialize()
    account_name = account_name.strip()
    player_name = player_name.strip()
    try:
        normalized_uuid = str(uuid.UUID(player_uuid))
    except (ValueError, AttributeError):
        return {"created": False, "status": "invalid_player_uuid"}
    if not account_name or not player_name or len(account_name) > 32:
        return {"created": False, "status": "invalid_name"}
    if account_name.casefold() != player_name.casefold():
        return {
            "created": False,
            "status": "name_mismatch",
            "message": "The AI account name must match the current Minecraft player name.",
            "minecraft_player_name": player_name,
        }
    if not confirmed:
        return {
            "created": False,
            "status": "confirmation_required",
            "message": "Ask the player to confirm linking this Minecraft profile before creating the persistent AI account.",
        }
    with _connect() as db:
        existing = db.execute(
            "SELECT * FROM ai_accounts WHERE player_uuid = ?", (normalized_uuid,)
        ).fetchone()
        if existing:
            return {"created": False, "status": "existing", "account": dict(existing)}
        account_id = str(uuid.uuid4())
        created_at = _now()
        db.execute(
            "INSERT INTO ai_accounts(account_id, account_name, player_name, player_uuid, created_at) VALUES(?,?,?,?,?)",
            (account_id, account_name, player_name, normalized_uuid, created_at),
        )
        return {
            "created": True,
            "status": "created",
            "account": {
                "account_id": account_id,
                "account_name": account_name,
                "player_name": player_name,
                "player_uuid": normalized_uuid,
                "created_at": created_at,
            },
        }


def register_player_profile(player_name: str, player_uuid: str, world_id: str) -> dict[str, Any]:
    initialize()
    player_name = (player_name or "").strip()[:32]
    if not player_name:
        raise ValueError("Minecraft player name is required")
    normalized_uuid = str(uuid.UUID(player_uuid))
    world_id = (world_id or "unknown").strip()[:256] or "unknown"
    with _connect() as db:
        db.execute(
            "INSERT INTO player_profiles(player_uuid,player_name,world_id,last_seen) VALUES(?,?,?,?) "
            "ON CONFLICT(player_uuid) DO UPDATE SET player_name=excluded.player_name,world_id=excluded.world_id,last_seen=excluded.last_seen",
            (normalized_uuid, player_name, world_id, _now()),
        )
    return {"registered": True, "player_name": player_name, "player_uuid": normalized_uuid, "world_id": world_id}



def get_linked_accounts(limit: int = 50) -> dict[str, Any]:
    """Return linked Minecraft AI accounts without exposing credentials."""
    initialize()
    limit = max(1, min(int(limit), 200))
    with _connect() as db:
        rows = db.execute(
            "SELECT account_id, account_name, player_name, player_uuid, created_at "
            "FROM ai_accounts ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return {"accounts": [dict(row) for row in rows], "count": len(rows)}

def get_active_player_profiles(limit: int = 5) -> dict[str, Any]:
    initialize()
    limit = max(1, min(int(limit), 20))
    with _connect() as db:
        rows = db.execute(
            "SELECT player_name,player_uuid,world_id,last_seen FROM player_profiles ORDER BY last_seen DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return {"profiles": [dict(row) for row in rows], "count": len(rows)}


def _normalize_inventory(items: Any) -> dict[str, int]:
    if not isinstance(items, list) or len(items) > 512:
        raise ValueError("inventory must be a list containing at most 512 item stacks")
    result: dict[str, int] = {}
    for item in items:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("item_id", "")).strip()[:160]
        count = item.get("count", 0)
        if not item_id or not isinstance(count, int) or count < 0 or count > 2_147_483_647:
            continue
        if count:
            result[item_id] = result.get(item_id, 0) + count
    return result


def record_inventory_snapshot(player_uuid: str, world_id: str, items: Any, player_name: str = "") -> dict[str, Any]:
    initialize()
    try:
        normalized_uuid = str(uuid.UUID(player_uuid))
    except (ValueError, AttributeError):
        raise ValueError("invalid player UUID")
    world_id = (world_id or "unknown").strip()[:256] or "unknown"
    if player_name.strip():
        register_player_profile(player_name, normalized_uuid, world_id)
    current = _normalize_inventory(items)
    now = _now()
    with _connect() as db:
        account = db.execute(
            "SELECT account_id FROM ai_accounts WHERE player_uuid = ?", (normalized_uuid,)
        ).fetchone()
        if not account:
            return {"saved": False, "status": "account_not_linked"}
        previous_row = db.execute(
            "SELECT inventory_json FROM inventory_snapshots WHERE player_uuid=? AND world_id=? ORDER BY id DESC LIMIT 1",
            (normalized_uuid, world_id),
        ).fetchone()
        previous = json.loads(previous_row["inventory_json"]) if previous_row else {}
        for item_id in sorted(set(previous) | set(current)):
            delta = int(current.get(item_id, 0)) - int(previous.get(item_id, 0))
            if delta:
                db.execute(
                    "INSERT INTO inventory_events(player_uuid,world_id,item_id,delta,event_type,recorded_at) VALUES(?,?,?,?,?,?)",
                    (normalized_uuid, world_id, item_id, delta,
                     "collected" if delta > 0 else "used_or_removed", now),
                )
        db.execute(
            "INSERT INTO inventory_snapshots(player_uuid,world_id,captured_at,inventory_json) VALUES(?,?,?,?)",
            (normalized_uuid, world_id, now, json.dumps(current, sort_keys=True)),
        )
    return {"saved": True, "status": "saved", "item_types": len(current), "captured_at": now}


def record_game_event(player_uuid: str, world_id: str, event_type: str,
                      details: dict[str, Any]) -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    if not isinstance(details, dict):
        raise ValueError("details must be an object")
    encoded = json.dumps(details, ensure_ascii=False)[:12000]
    with _connect() as db:
        if not db.execute("SELECT 1 FROM ai_accounts WHERE player_uuid=?", (normalized_uuid,)).fetchone():
            return {"saved": False, "status": "account_not_linked"}
        db.execute(
            "INSERT INTO game_events(player_uuid,world_id,event_type,details_json,recorded_at) VALUES(?,?,?,?,?)",
            (normalized_uuid, (world_id or "unknown")[:256], event_type[:64], encoded, _now()),
        )
    return {"saved": True}


def get_memory(player_uuid: str, limit: int = 50) -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    limit = max(1, min(int(limit), 200))
    with _connect() as db:
        account = db.execute(
            "SELECT account_id,account_name,player_name,player_uuid,created_at FROM ai_accounts WHERE player_uuid=?",
            (normalized_uuid,),
        ).fetchone()
        if not account:
            return {"found": False, "status": "account_not_linked"}
        snapshots = db.execute(
            "SELECT world_id,captured_at,inventory_json FROM inventory_snapshots WHERE player_uuid=? ORDER BY id DESC LIMIT ?",
            (normalized_uuid, limit),
        ).fetchall()
        events = db.execute(
            "SELECT world_id,item_id,delta,event_type,recorded_at FROM inventory_events WHERE player_uuid=? ORDER BY id DESC LIMIT ?",
            (normalized_uuid, limit),
        ).fetchall()
        game_events = db.execute(
            "SELECT world_id,event_type,details_json,recorded_at FROM game_events WHERE player_uuid=? ORDER BY id DESC LIMIT ?",
            (normalized_uuid, limit),
        ).fetchall()
    latest_by_world: dict[str, Any] = {}
    for row in snapshots:
        if row["world_id"] not in latest_by_world:
            latest_by_world[row["world_id"]] = {
                "captured_at": row["captured_at"],
                "items": json.loads(row["inventory_json"]),
            }
    return {
        "found": True,
        "account": dict(account),
        "current_inventory_by_world": latest_by_world,
        "inventory_history": [dict(row) for row in events],
        "game_history": [
            {**dict(row), "details": json.loads(row["details_json"])} for row in game_events
        ],
    }


def set_player_personality(player_uuid: str, personality: str = "friendly_companion",
                           language: str = "auto", response_style: str = "detailed") -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    personality = (personality or "friendly_companion").strip().lower()
    language = (language or "auto").strip().lower()
    response_style = (response_style or "detailed").strip().lower()
    allowed_personalities = {"friendly_companion", "strategist", "explorer", "builder"}
    if personality not in allowed_personalities:
        raise ValueError("unsupported personality")
    if not language or len(language) > 16:
        raise ValueError("language must be 1 to 16 characters")
    if response_style not in {"concise", "detailed"}:
        raise ValueError("response_style must be concise or detailed")
    now = _now()
    with _connect() as db:
        if not db.execute("SELECT 1 FROM ai_accounts WHERE player_uuid=?", (normalized_uuid,)).fetchone():
            return {"saved": False, "status": "account_not_linked"}
        db.execute(
            "INSERT INTO player_preferences(player_uuid,personality,language,response_style,updated_at) "
            "VALUES(?,?,?,?,?) ON CONFLICT(player_uuid) DO UPDATE SET "
            "personality=excluded.personality,language=excluded.language,"
            "response_style=excluded.response_style,updated_at=excluded.updated_at",
            (normalized_uuid, personality, language, response_style, now),
        )
    return {"saved": True, "personality": personality, "language": language,
            "response_style": response_style, "updated_at": now}


def get_player_personality(player_uuid: str) -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    with _connect() as db:
        if not db.execute("SELECT 1 FROM ai_accounts WHERE player_uuid=?", (normalized_uuid,)).fetchone():
            return {"found": False, "status": "account_not_linked"}
        row = db.execute(
            "SELECT personality,language,response_style,updated_at FROM player_preferences WHERE player_uuid=?",
            (normalized_uuid,),
        ).fetchone()
    if row is None:
        return {"found": True, "personality": "friendly_companion",
                "language": "auto", "response_style": "detailed", "is_default": True}
    return {"found": True, **dict(row), "is_default": False}


def create_goal(player_uuid: str, world_id: str, title: str, description: str = "",
                required_items: Any = None) -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    title = (title or "").strip()[:120]
    description = (description or "").strip()[:2000]
    world_id = (world_id or "unknown").strip()[:256] or "unknown"
    if not title:
        raise ValueError("goal title is required")
    if required_items is None:
        required_items = []
    if not isinstance(required_items, list) or len(required_items) > 128:
        raise ValueError("required_items must be a list with at most 128 entries")
    encoded_items = json.dumps(required_items, ensure_ascii=False)[:12000]
    goal_id = str(uuid.uuid4())
    now = _now()
    with _connect() as db:
        if not db.execute("SELECT 1 FROM ai_accounts WHERE player_uuid=?", (normalized_uuid,)).fetchone():
            return {"created": False, "status": "account_not_linked"}
        db.execute(
            "INSERT INTO goals(goal_id,player_uuid,world_id,title,description,status,progress,"
            "required_items_json,created_at,updated_at) VALUES(?,?,?,?,?,'pending',0,?,?,?)",
            (goal_id, normalized_uuid, world_id, title, description, encoded_items, now, now),
        )
    return {"created": True, "goal_id": goal_id, "world_id": world_id,
            "title": title, "description": description, "status": "pending",
            "progress": 0, "required_items": required_items, "created_at": now}


def update_goal(player_uuid: str, goal_id: str, status: str | None = None,
                progress: int | None = None, description: str | None = None) -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    try:
        normalized_goal_id = str(uuid.UUID(goal_id))
    except (ValueError, AttributeError):
        raise ValueError("invalid goal_id")
    allowed_statuses = {"pending", "active", "completed", "paused"}
    if status is not None and status not in allowed_statuses:
        raise ValueError("invalid goal status")
    if progress is not None and (not isinstance(progress, int) or not 0 <= progress <= 100):
        raise ValueError("progress must be an integer from 0 to 100")
    if description is not None:
        description = description.strip()[:2000]
    now = _now()
    with _connect() as db:
        row = db.execute(
            "SELECT * FROM goals WHERE goal_id=? AND player_uuid=?",
            (normalized_goal_id, normalized_uuid),
        ).fetchone()
        if row is None:
            return {"updated": False, "status": "goal_not_found"}
        next_status = status or row["status"]
        next_progress = 100 if next_status == "completed" else (
            progress if progress is not None else row["progress"]
        )
        next_description = description if description is not None else row["description"]
        db.execute(
            "UPDATE goals SET status=?,progress=?,description=?,updated_at=? WHERE goal_id=? AND player_uuid=?",
            (next_status, next_progress, next_description, now, normalized_goal_id, normalized_uuid),
        )
    return {"updated": True, "goal_id": normalized_goal_id, "status": next_status,
            "progress": next_progress, "description": next_description, "updated_at": now}


def get_goals(player_uuid: str, world_id: str | None = None, limit: int = 50) -> dict[str, Any]:
    initialize()
    normalized_uuid = str(uuid.UUID(player_uuid))
    limit = max(1, min(int(limit), 200))
    with _connect() as db:
        if not db.execute("SELECT 1 FROM ai_accounts WHERE player_uuid=?", (normalized_uuid,)).fetchone():
            return {"found": False, "status": "account_not_linked", "goals": []}
        if world_id:
            rows = db.execute(
                "SELECT * FROM goals WHERE player_uuid=? AND world_id=? ORDER BY updated_at DESC LIMIT ?",
                (normalized_uuid, world_id[:256], limit),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM goals WHERE player_uuid=? ORDER BY updated_at DESC LIMIT ?",
                (normalized_uuid, limit),
            ).fetchall()
    goals = []
    for row in rows:
        item = dict(row)
        item["required_items"] = json.loads(item.pop("required_items_json"))
        goals.append(item)
    return {"found": True, "goals": goals, "count": len(goals)}
