import os
import tempfile
import unittest
from unittest.mock import patch
import uuid

from backend import memory_store


class PersistentMemoryTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.env = patch.dict(os.environ, {"MINECRAFT_AI_MEMORY_DB": os.path.join(self.tempdir.name, "memory.sqlite3")})
        self.env.start()
        self.player_uuid = str(uuid.uuid4())

    def tearDown(self):
        self.env.stop()
        self.tempdir.cleanup()

    def test_database_health_reports_sqlite_connection_without_secrets(self):
        result = memory_store.database_health()
        self.assertTrue(result["connected"])
        self.assertEqual(result["backend"], "sqlite")
        self.assertNotIn("url", result)
        self.assertNotIn("password", result)

    def test_account_requires_name_match_and_confirmation_then_reuses_uuid(self):
        mismatch = memory_store.create_or_get_account("Builder", "Steve", self.player_uuid, True)
        self.assertEqual(mismatch["status"], "name_mismatch")
        pending = memory_store.create_or_get_account("Steve", "Steve", self.player_uuid, False)
        self.assertEqual(pending["status"], "confirmation_required")
        created = memory_store.create_or_get_account("Steve", "Steve", self.player_uuid, True)
        self.assertTrue(created["created"])
        reused = memory_store.create_or_get_account("Steve", "Steve", self.player_uuid, True)
        self.assertEqual(reused["status"], "existing")
        self.assertEqual(reused["account"]["account_id"], created["account"]["account_id"])

    def test_separate_ai_player_identity_persists_and_is_reused(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        pending = memory_store.create_or_get_ai_player_identity(
            self.player_uuid, "SJ_AI", False
        )
        self.assertEqual(pending["status"], "confirmation_required")
        created = memory_store.create_or_get_ai_player_identity(
            self.player_uuid, "SJ_AI", True
        )
        self.assertTrue(created["created"])
        self.assertNotEqual(created["identity"]["ai_player_uuid"], self.player_uuid)
        restored = memory_store.get_ai_player_identity(self.player_uuid)
        self.assertTrue(restored["found"])
        self.assertEqual(restored["identity"]["ai_player_name"], "SJ_AI")
        self.assertEqual(restored["identity"]["ai_player_uuid"], created["identity"]["ai_player_uuid"])
        reused = memory_store.create_or_get_ai_player_identity(
            self.player_uuid, "SJ_AI", True
        )
        self.assertEqual(reused["status"], "existing")
        self.assertEqual(reused["identity"]["ai_player_uuid"], created["identity"]["ai_player_uuid"])

    def test_ai_player_identity_rejects_invalid_names_and_unlinked_owner(self):
        invalid = memory_store.create_or_get_ai_player_identity(
            self.player_uuid, "bad name", True
        )
        self.assertEqual(invalid["status"], "invalid_name")
        unlinked = memory_store.create_or_get_ai_player_identity(
            self.player_uuid, "SJ_AI", True
        )
        self.assertEqual(unlinked["status"], "owner_account_not_linked")

    def test_privacy_settings_are_opt_in_and_master_switch_clears_categories(self):
        initial = memory_store.get_player_privacy_settings(self.player_uuid)
        self.assertFalse(initial["memory_sync"])
        self.assertFalse(initial["inventory_sync"])
        enabled = memory_store.set_player_privacy_settings(self.player_uuid, {
            "memory_sync": True, "inventory_sync": True,
            "coordinates_sync": True, "game_history_sync": False,
        })
        self.assertTrue(enabled["saved"])
        self.assertTrue(enabled["inventory_sync"])
        restored = memory_store.get_player_privacy_settings(self.player_uuid)
        self.assertTrue(restored["coordinates_sync"])
        disabled = memory_store.set_player_privacy_settings(self.player_uuid, {"memory_sync": False})
        self.assertFalse(disabled["inventory_sync"])
        self.assertFalse(disabled["coordinates_sync"])
        self.assertFalse(disabled["game_history_sync"])

    def test_inventory_snapshot_persists_current_state_and_item_deltas(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        first = memory_store.record_inventory_snapshot(
            self.player_uuid, "world-a", [{"item_id": "minecraft:diamond", "count": 5}]
        )
        second = memory_store.record_inventory_snapshot(
            self.player_uuid, "world-a", [{"item_id": "minecraft:diamond", "count": 3},
                                          {"item_id": "minecraft:iron_ingot", "count": 2}]
        )
        self.assertTrue(first["saved"])
        self.assertTrue(second["saved"])
        memory = memory_store.get_memory(self.player_uuid)
        self.assertEqual(memory["current_inventory_by_world"]["world-a"]["items"],
                         {"minecraft:diamond": 3, "minecraft:iron_ingot": 2})
        deltas = {(e["item_id"], e["delta"], e["event_type"]) for e in memory["inventory_history"]}
        self.assertIn(("minecraft:diamond", -2, "used_or_removed"), deltas)
        self.assertIn(("minecraft:iron_ingot", 2, "collected"), deltas)

    def test_inventory_snapshot_records_live_player_state_for_chatgpt_memory(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        result = memory_store.record_inventory_snapshot(
            self.player_uuid, "world-a",
            [{"item_id": "minecraft:torch", "count": 12}],
            "Alex",
            {"dimension": "minecraft:overworld", "x": 12.5, "y": 64, "z": -8,
             "health": 18.0, "hunger": 17, "experience_level": 4},
        )
        self.assertTrue(result["saved"])
        memory = memory_store.get_memory(self.player_uuid)
        states = [event for event in memory["game_history"] if event["event_type"] == "player_state"]
        self.assertEqual(len(states), 1)
        self.assertEqual(states[0]["details"]["dimension"], "minecraft:overworld")
        self.assertEqual(states[0]["details"]["experience_level"], 4)

    def test_mod_profile_is_discoverable_before_account_creation(self):
        memory_store.register_player_profile("Steve", self.player_uuid, "minecraft:overworld")
        active = memory_store.get_active_player_profiles()
        self.assertEqual(active["count"], 1)
        self.assertEqual(active["profiles"][0]["player_name"], "Steve")
        self.assertEqual(active["profiles"][0]["player_uuid"], self.player_uuid)

    def test_linked_account_listing_contains_no_credentials(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        result = memory_store.get_linked_accounts()
        self.assertEqual(result["count"], 1)
        account = result["accounts"][0]
        self.assertEqual(account["player_uuid"], self.player_uuid)
        self.assertEqual(account["account_name"], "Alex")
        self.assertNotIn("access_token", account)
        self.assertNotIn("refresh_token", account)

    def test_snapshot_rejected_until_account_is_linked(self):
        result = memory_store.record_inventory_snapshot(self.player_uuid, "world", [])
        self.assertEqual(result["status"], "account_not_linked")


    def test_personality_preferences_persist_for_linked_player(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        saved = memory_store.set_player_personality(
            self.player_uuid, "strategist", "ta", "concise"
        )
        self.assertTrue(saved["saved"])
        restored = memory_store.get_player_personality(self.player_uuid)
        self.assertEqual(restored["personality"], "strategist")
        self.assertEqual(restored["language"], "ta")
        self.assertEqual(restored["response_style"], "concise")

    def test_permission_preferences_default_to_low_risk_and_persist(self):
        defaults = memory_store.get_player_permissions(self.player_uuid)
        self.assertEqual(defaults["permission_mode"], "low_risk")
        self.assertTrue(defaults["permissions"]["read_memory"])
        self.assertFalse(defaults["permissions"]["join_server"])
        saved = memory_store.set_player_permissions(
            self.player_uuid, "allow_all",
            {"read_memory": True, "join_server": True, "execute_commands": True},
        )
        self.assertTrue(saved["saved"])
        restored = memory_store.get_player_permissions(self.player_uuid)
        self.assertEqual(restored["permission_mode"], "allow_all")
        self.assertTrue(restored["permissions"]["join_server"])
        self.assertTrue(restored["permissions"]["execute_commands"])

    def test_low_risk_and_read_only_modes_disable_high_impact_actions(self):
        low = memory_store.set_player_permissions(
            self.player_uuid, "low_risk",
            {"read_memory": True, "join_server": True, "execute_commands": True},
        )
        self.assertTrue(low["permissions"]["read_memory"])
        self.assertFalse(low["permissions"]["join_server"])
        self.assertFalse(low["permissions"]["execute_commands"])
        read_only = memory_store.set_player_permissions(
            self.player_uuid, "read_only",
            {"read_memory": True, "send_chat": True},
        )
        self.assertTrue(read_only["permissions"]["read_memory"])
        self.assertFalse(read_only["permissions"]["send_chat"])

    def test_goals_are_persistent_and_world_scoped(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        created = memory_store.create_goal(
            self.player_uuid, "world-a", "Build a house", "Gather materials",
            [{"item_id": "minecraft:oak_planks", "count": 64}],
        )
        self.assertTrue(created["created"])
        updated = memory_store.update_goal(
            self.player_uuid, created["goal_id"], status="active", progress=35
        )
        self.assertTrue(updated["updated"])
        world_goals = memory_store.get_goals(self.player_uuid, "world-a")
        other_world_goals = memory_store.get_goals(self.player_uuid, "world-b")
        self.assertEqual(world_goals["count"], 1)
        self.assertEqual(world_goals["goals"][0]["progress"], 35)
        self.assertEqual(other_world_goals["count"], 0)

    def test_completed_goal_sets_progress_to_100(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        created = memory_store.create_goal(self.player_uuid, "world-a", "Finish base")
        result = memory_store.update_goal(
            self.player_uuid, created["goal_id"], status="completed"
        )
        self.assertEqual(result["progress"], 100)

    def test_goal_progress_and_personality_values_are_validated(self):
        memory_store.create_or_get_account("Alex", "Alex", self.player_uuid, True)
        with self.assertRaises(ValueError):
            memory_store.set_player_personality(self.player_uuid, "unknown")
        created = memory_store.create_goal(self.player_uuid, "world-a", "Test")
        with self.assertRaises(ValueError):
            memory_store.update_goal(self.player_uuid, created["goal_id"], progress=101)


if __name__ == "__main__":
    unittest.main()
