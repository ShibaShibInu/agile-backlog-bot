"""Post stand-up reminders and task updates to Webex."""
import requests

from config import load_settings
from trello_client import group_by_list, summary_by_member

WEBEX_URL = "https://webexapis.com/v1/messages"
TIMEOUT = 10
NA = "Not available"


class WebexError(Exception):
    """Raised when a Webex request fails. Message never holds secrets."""


def _show(value):
    if value is None or value == "" or value == []:
        return NA
    if isinstance(value, list):
        return ", ".join(value)
    return str(value)


def format_standup(cards):
    """Short markdown stand-up reminder."""
    lines = ["**Stand-up reminder**", ""]

    in_progress = []
    for name, group in group_by_list(cards).items():
        if (name or "").strip().lower() == "in progress":
            in_progress = group
    lines.append("**In progress**")
    if in_progress:
        for card in in_progress:
            lines.append(f"- {_show(card['name'])} ({_show(card['members'])})")
    else:
        lines.append("- Nothing in progress")

    overdue = [c for c in cards if c["overdue"]]
    lines += ["", "**Overdue**"]
    if overdue:
        for card in overdue:
            lines.append(
                f"- {_show(card['name'])} (due {_show(card['due'])}, "
                f"{_show(card['members'])})"
            )
    else:
        lines.append("- Nothing overdue")

    lines += ["", "**Who owns what**"]
    for member, counts in summary_by_member(cards).items():
        lines.append(
            f"- {member}: {counts['total']} cards, {counts['overdue']} overdue"
        )
    return "\n".join(lines)


def format_task_update(card):
    """One markdown message about one card."""
    lines = [
        f"**{_show(card['name'])}**",
        f"- List: {_show(card['list'])}",
        f"- Members: {_show(card['members'])}",
        f"- Due: {_show(card['due'])}" + (" (OVERDUE)" if card["overdue"] else ""),
        f"- Labels: {_show(card['labels'])}",
        f"- Link: {_show(card['url'])}",
    ]
    return "\n".join(lines)


def post_message(text):
    """Post markdown text to the Webex space. Returns the message id."""
    settings = load_settings()
    headers = {"Authorization": f"Bearer {settings['webex_token']}"}
    body = {"roomId": settings["room_id"], "markdown": text}
    try:
        response = requests.post(
            WEBEX_URL, headers=headers, json=body, timeout=TIMEOUT
        )
    except requests.RequestException:
        raise WebexError("Webex request failed") from None
    if response.status_code != 200:
        raise WebexError(f"Webex returned HTTP {response.status_code}")
    try:
        return response.json()["id"]
    except (ValueError, KeyError, TypeError):
        raise WebexError("Webex returned an unexpected reply") from None
