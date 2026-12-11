import os
import subprocess
import sys
import unittest
from unittest.mock import patch

from config import load_settings
from tests.helpers import FAKE_ENV


@patch("config.load_dotenv", create=True) 
class TestLoadSettings(unittest.TestCase):
    def test_returns_all_five_settings(self, _):
        with patch.dict(os.environ, FAKE_ENV, clear=True):
            settings = load_settings()
        self.assertEqual(settings["board_id"], "fake-board")
        self.assertEqual(len(settings), 5)

    def test_missing_value_raises_value_error_naming_it(self, _):
        env = dict(FAKE_ENV)
        del env["WEBEX_ROOM_ID"]
        with patch.dict(os.environ, env, clear=True):
            with self.assertRaises(ValueError) as ctx:
                load_settings()
        self.assertIn("WEBEX_ROOM_ID", str(ctx.exception))


class TestImportWithoutEnv(unittest.TestCase):
    """Jenkins has no .env, so importing must never call load_settings().

    Runs in a separate Python process so it cannot disturb other tests.
    """

    def test_modules_import_with_no_settings(self):
        env = dict(os.environ)
        for name in FAKE_ENV:
            env[name] = ""
        env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p)
        result = subprocess.run(
            [sys.executable, "-c", "import config, trello_client, webex_client"],
            env=env, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-500:])


if __name__ == "__main__":
    unittest.main()