import unittest

from backend.minecraft_commands import search_commands
from backend.mcp_server import _parse_server_address, _plain_text, _read_varint, _valid_memory_token, _varint


class MemoryTokenTests(unittest.TestCase):
    def test_requires_configured_and_matching_bearer_token(self):
        self.assertTrue(_valid_memory_token("secret-value", "secret-value"))
        self.assertFalse(_valid_memory_token("", "secret-value"))
        self.assertFalse(_valid_memory_token("wrong", "secret-value"))
        self.assertFalse(_valid_memory_token("secret-value", ""))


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


if __name__ == "__main__":
    unittest.main()
