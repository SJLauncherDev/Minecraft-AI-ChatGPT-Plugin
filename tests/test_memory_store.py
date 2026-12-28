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

    def test_mod_profile_is_discoverable_before_account_creation(self):
        memory_store.register_player_profile("Steve", self.player_uuid, "minecraft:overworld")
        active = memory_store.get_active_player_profiles()
        self.assertEqual(active["count"], 1)
        self.assertEqual(active["profiles"][0]["player_name"], "Steve")
        self.assertEqual(active["profiles"][0]["player_uuid"], self.player_uuid)

    def test_snapshot_rejected_until_account_is_linked(self):
        result = memory_store.record_inventory_snapshot(self.player_uuid, "world", [])
        self.assertEqual(result["status"], "account_not_linked")


if __name__ == "__main__":
    unittest.main()
