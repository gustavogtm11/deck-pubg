import tempfile
import unittest
from pathlib import Path

from action_runner import ActionError, execute_action
from deck_schema import ActionConfig
from security import PairingManager


class PairingTests(unittest.TestCase):
    def test_pairing_code_returns_token_and_rejects_wrong_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            manager = PairingManager(Path(tmp) / "pairing.json")
            self.assertIsNone(manager.pair("000000" if manager.code != "000000" else "111111"))
            token = manager.pair(manager.code)
            self.assertTrue(manager.verify(token))
            self.assertFalse(manager.verify("wrong-token"))

    def test_pairing_survives_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pairing.json"
            first = PairingManager(path)
            second = PairingManager(path)
            self.assertEqual(first.code, second.code)
            self.assertEqual(first.token, second.token)


class ActionSafetyTests(unittest.TestCase):
    def test_none_action_is_safe(self):
        result = execute_action(ActionConfig(type="none"))
        self.assertTrue(result["ok"])

    def test_unknown_keyboard_key_is_rejected_before_input_library(self):
        action = ActionConfig(type="keyboard_shortcut", parameters={"keys": ["CTRL", "INJECT"]})
        with self.assertRaises(ActionError):
            execute_action(action)

    def test_per_app_volume_is_windows_only(self):
        action = ActionConfig(type="app_volume", parameters={"process": "chrome.exe", "level": 30})
        with self.assertRaises(ActionError):
            execute_action(action)

    def test_open_app_requires_a_real_path(self):
        action = ActionConfig(type="open_app", parameters={"path": ""})
        with self.assertRaises(ActionError):
            execute_action(action)


if __name__ == "__main__":
    unittest.main()
