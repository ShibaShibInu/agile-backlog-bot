"""Load settings from environment variables (.env for local use)."""
import os

from dotenv import load_dotenv

# setting name -> environment variable name
_VARIABLES = {
    "trello_key": "TRELLO_KEY",
    "trello_token": "TRELLO_TOKEN",
    "board_id": "TRELLO_BOARD_ID",
    "webex_token": "WEBEX_BOT_TOKEN",
    "room_id": "WEBEX_ROOM_ID",
}


def load_settings():
    """Return the five settings as a dict.

    Raises ValueError naming the missing variables (never the values).
    Call this inside functions, not at import time.
    """
    load_dotenv()  # does nothing if there is no .env (Jenkins)
    settings = {}
    missing = []
    for key, env_name in _VARIABLES.items():
        value = os.getenv(env_name, "").strip()
        if value:
            settings[key] = value
        else:
            missing.append(env_name)
    if missing:
        raise ValueError("Missing environment variables: " + ", ".join(missing))
    return settings
