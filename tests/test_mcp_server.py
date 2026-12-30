import unittest
import asyncio
from unittest.mock import patch
import os
import tempfile

from backend import memory_store

from backend.minecraft_commands import search_commands
from backend.mcp_server import (_parse_server_address, _plain_text, _read_varint, _valid_memory_token, _varint, _memory_rate_limit_allowed, _read_bounded_request_body)


class MemoryTokenTests(unittest.TestCase):
    def test_requires_configured_and_matching_bearer_token(self):
        self.assertTrue(_valid_memory_token("secret-value", "secret-value"))
        self.assertFalse(_valid_memory_token("", "secret-value"))
        self.assertFalse(_valid_memory_token("wrong", "secret-value"))
        self.assertFalse(_valid_memory_token("secret-value", ""))


class MemorySnapshotProtectionTests(unittest.TestCase):
    def test_rate_limit_blocks_after_configured_limit(self):
        async def check():
            with patch("backend.mcp_server.MEMORY_RATE_LIMIT_PER_MINUTE", 1):
                backend_module = __import__("backend.mcp_server", fromlist=["_MEMORY_RATE_LIMITS"])
                backend_module._MEMORY_RATE_LIMITS.clear()
                first = await _memory_rate_limit_allowed("test-client")
                second = await _memory_rate_limit_allowed("test-client")
                backend_module._MEMORY_RATE_LIMITS.clear()
                return first, second
        first, second = asyncio.run(check())
        self.assertEqual(first, (True, 0))
        self.assertFalse(second[0])
        self.assertGreaterEqual(second[1], 1)

    def test_bounded_reader_rejects_declared_oversize(self):
        class FakeRequest:
            headers = {"content-length": "5000"}
            async def stream(self):
                yield b"x"
        async def check():
            with patch("backend.mcp_server.MEMORY_MAX_BODY_BYTES", 1024):
                with self.assertRaisesRegex(ValueError, "request_too_large"):
                    await _read_bounded_request_body(FakeRequest())
        asyncio.run(check())

    def test_bounded_reader_rejects_chunked_oversize(self):
        class FakeRequest:
            headers = {}
            async def stream(self):
                yield b"x" * 700
                yield b"y" * 400
        async def check():
            with patch("backend.mcp_server.MEMORY_MAX_BODY_BYTES", 1024):
                with self.assertRaisesRegex(ValueError, "request_too_large"):
                    await _read_bounded_request_body(FakeRequest())
        asyncio.run(check())


class ServerAddressTests(unittest.TestCase):
    def test_hostname_and_default_port(self):
        self.assertEqual(_parse_server_address("play.example.net", 25565),
                         ("play.example.net", 25565))

    def test_hostname_with_port(self):
        self.assertEqual(_parse_server_address("play.example.net:25570", 25565),
                         ("play.example.net", 25570))

    def test_bracketed_ipv6_with_port(self):
        self.assertEqual(_parse_server_address("[2001:db8::1]:25570", 25565),
                         ("2001:db8::1", 25570))

    def test_ipv6_with_separate_port(self):
        self.assertEqual(_parse_server_address("2001:db8::1", 25565),
                         ("2001:db8::1", 25565))

    def test_rejects_url_and_conflicting_ports(self):
        with self.assertRaises(ValueError):
            _parse_server_address("https://example.net", 25565)
        with self.assertRaises(ValueError):
            _parse_server_address("example.net:25570", 25566)

    def test_rejects_invalid_port(self):
        with self.assertRaises(ValueError):
            _parse_server_address("example.net:70000", 25565)


class ProtocolHelpersTests(unittest.TestCase):
    def test_varint_round_trip(self):
        for value in (0, 1, 127, 128, 255, 774, 2147483647):
            encoded = _varint(value)
            decoded, offset = _read_varint(encoded)
            self.assertEqual(decoded, value)
            self.assertEqual(offset, len(encoded))

    def test_plain_text_flattens_component(self):
        component = {"text": "Hello ", "extra": [{"text": "world"}]}
        self.assertEqual(_plain_text(component), "Hello world")


class MinecraftCommandKnowledgeTests(unittest.TestCase):
    def test_searches_vanilla_commands_by_name_and_syntax(self):
        result = search_commands("teleport")
        self.assertTrue(any(item["name"] == "teleport" for item in result["commands"]))
        self.assertEqual(result["reference"], "curated_vanilla")
        self.assertFalse(result["server_specific_commands_included"])

    def test_filters_by_category_and_strips_leading_slash(self):
        result = search_commands("/give", "items")
        self.assertTrue(any(item["name"] == "give" for item in result["commands"]))
        self.assertTrue(all(item["category"] == "items" for item in result["commands"]))

    def test_reports_operator_requirements_and_caps_limit(self):
        result = search_commands("stop", limit=500)
        command = next(item for item in result["commands"] if item["name"] == "stop")
        self.assertTrue(command["requires_operator"])
        self.assertEqual(command["minimum_op_level"], 4)
        self.assertLessEqual(result["count"], 100)

    def test_unknown_plugin_command_is_not_invented(self):
        result = search_commands("essentialsx_home")
        self.assertEqual(result["commands"], [])
        self.assertFalse(result["server_specific_commands_included"])


class LiveServerCommandTreeTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.old_db = os.environ.get("MINECRAFT_AI_MEMORY_DB")
        self.old_url = os.environ.get("DATABASE_URL")
        os.environ["MINECRAFT_AI_MEMORY_DB"] = os.path.join(self.temp_dir.name, "test.sqlite3")
        os.environ.pop("DATABASE_URL", None)
        memory_store.initialize()
        self.player_uuid = "12345678-1234-5678-1234-567812345678"

    def tearDown(self):
        if self.old_db is None:
            os.environ.pop("MINECRAFT_AI_MEMORY_DB", None)
        else:
            os.environ["MINECRAFT_AI_MEMORY_DB"] = self.old_db
        if self.old_url is None:
            os.environ.pop("DATABASE_URL", None)
        else:
            os.environ["DATABASE_URL"] = self.old_url
        self.temp_dir.cleanup()

    def test_stores_and_searches_live_nested_commands(self):
        tree = {"children": [
            {"name": "home", "executable": True, "children": []},
            {"name": "essentials", "executable": False, "children": [
                {"name": "spawn", "executable": True, "children": []}
            ]},
        ]}
        saved = memory_store.record_server_command_tree(self.player_uuid, "server.example|minecraft:overworld", tree)
        self.assertTrue(saved["saved"])
        result = memory_store.search_live_server_commands(self.player_uuid, "spawn")
        self.assertTrue(result["found"])
        self.assertEqual(result["commands"], [{"command": "essentials spawn", "executable": True}])
        self.assertEqual(result["permission_scope"], "commands advertised to this connected player")

    def test_rejects_invalid_or_empty_command_tree(self):
        self.assertEqual(
            memory_store.record_server_command_tree("bad-uuid", "server", {"children": []})["status"],
            "invalid_player_uuid",
        )
        self.assertEqual(
            memory_store.record_server_command_tree(self.player_uuid, "server", {"children": []})["status"],
            "empty_command_tree",
        )

    def test_reports_missing_tree_and_context_mismatch(self):
        self.assertEqual(
            memory_store.search_live_server_commands(self.player_uuid)["status"],
            "no_live_server_tree",
        )
        memory_store.record_server_command_tree(
            self.player_uuid, "server-a", {"children": [{"name": "spawn", "executable": True}]}
        )
        self.assertEqual(
            memory_store.search_live_server_commands(self.player_uuid, world_id="server-b")["status"],
            "server_context_mismatch",
        )


if __name__ == "__main__":
    unittest.main()
