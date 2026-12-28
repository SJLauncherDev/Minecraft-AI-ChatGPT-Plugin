import unittest

from backend.settings_app import HTML, RESOURCE_URI, apps


class MinecraftAISettingsAppTests(unittest.TestCase):
    def test_settings_resource_is_registered(self):
        resources = apps.resources()
        self.assertTrue(any(item.resource.uri == RESOURCE_URI for item in resources))

    def test_settings_sections_are_present(self):
        for section in ("overview", "accounts", "memory", "personality", "goals", "permissions", "privacy"):
            self.assertIn('panel-' + section, HTML)

    def test_existing_backend_tools_are_wired(self):
        for name in (
            "connected_accounts_list",
            "get_minecraft_ai_memory",
            "get_minecraft_ai_personality",
            "set_minecraft_ai_personality",
            "get_minecraft_goals",
            "create_minecraft_goal",
            "update_minecraft_goal",
        ):
            self.assertIn("call('" + name + "'", HTML)

    def test_unimplemented_capabilities_are_not_presented_as_active(self):
        self.assertIn("OAuth/device-code account linking is not implemented", HTML)
        self.assertIn("does not claim to enforce per-action permission switches", HTML)
        self.assertIn("Export and permanent deletion controls are not available", HTML)


if __name__ == "__main__":
    unittest.main()
