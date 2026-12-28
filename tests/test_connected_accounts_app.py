import unittest

from backend.connected_accounts_app import HTML, RESOURCE_URI, apps


class ConnectedAccountsAppTests(unittest.TestCase):
    def test_resource_is_registered_as_mcp_app(self):
        resources = apps.resources()
        self.assertTrue(any(item.resource.uri == RESOURCE_URI for item in resources))

    def test_account_linking_ui_requires_name_match_and_confirmation(self):
        self.assertIn("confirmed:true", HTML)
        self.assertIn("account_name", HTML)
        self.assertIn("minecraft_player_name", HTML)
        self.assertIn("player_uuid", HTML)
        self.assertIn("connected_accounts_active_players", HTML)
        self.assertIn("connected_accounts_list", HTML)

    def test_app_only_account_mutation_tools_are_registered(self):
        names = {binding.fn.__name__ for binding in apps.tools()}
        self.assertIn("connected_accounts_link_player", names)
        self.assertIn("connected_accounts_active_players", names)
        self.assertIn("connected_accounts_list", names)
        self.assertIn("open_connected_accounts", names)


if __name__ == "__main__":
    unittest.main()
