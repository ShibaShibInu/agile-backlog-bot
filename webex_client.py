"""Post stand-up reminders and task updates to Webex."""
from datetime import datetime, timedelta, timezone

import requests

from config import load_settings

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


# Words in a Trello list name that tell us the stage of a card.
STAGES = [
    ("done", ("done", "complete", "finished")),
    ("blocked", ("block",)),
    ("review", ("review", "test", "qa")),
    ("progress", ("progress", "doing")),
]
DUE_SOON = timedelta(days=2)
SHOW_LIMIT = 8


def stage_of(card):
    """One of: done, blocked, review, progress, todo."""
    list_name = (card.get("list") or "").lower()
    if any(word in list_name for word in STAGES[0][1]):
        return "done"
    labels = [label.lower() for label in card.get("labels") or []]
    if "block" in list_name or any("block" in label for label in labels):
        return "blocked"
    for stage, words in STAGES[2:]:
        if any(word in list_name for word in words):
            return stage
    return "todo"


def _due_time(due):
    if not due:
        return None
    try:
        return datetime.fromisoformat(due.replace("Z", "+00:00"))
    except ValueError:
        return None


def _short_date(due):
    due_time = _due_time(due)
    return due_time.astimezone().strftime("%b %d") if due_time else NA


def _who(card):
    return ", ".join(card["members"]) or "Unassigned"


def _card_line(card, prefix=""):
    line = f"- {prefix}{_show(card['name'])} — {_who(card)}"
    if card.get("due"):
        line += f" (due {_short_date(card['due'])})"
    return line


def _section(lines, title, cards, empty):
    lines += ["", f"**{title} ({len(cards)})**"]
    if not cards:
        lines.append(f"- {empty}")
        return
    for card in cards[:SHOW_LIMIT]:
        lines.append(_card_line(card))
    if len(cards) > SHOW_LIMIT:
        lines.append(f"- ...and {len(cards) - SHOW_LIMIT} more")


def _by_due_date(card):
    due_time = _due_time(card.get("due"))
    return (due_time is None, due_time or datetime.max.replace(tzinfo=timezone.utc))


def format_standup(cards, now=None):
    """Markdown stand-up: sprint progress, what needs attention, team status."""
    now = now or datetime.now(timezone.utc)
    stages = {"todo": [], "progress": [], "review": [], "blocked": [], "done": []}
    for card in cards:
        stages[stage_of(card)].append(card)
    open_cards = [c for c in cards if stage_of(c) != "done"]

    total, done = len(cards), len(stages["done"])
    percent = round(done * 100 / total) if total else 0
    filled = percent // 10
    lines = [
        f"**Daily stand-up – {now.astimezone():%a, %b %d}**",
        "",
        f"**Sprint progress: {done}/{total} cards done ({percent}%)**",
        "🟩" * filled + "⬜" * (10 - filled),
        f"To do {len(stages['todo'])} · In progress {len(stages['progress'])}"
        f" · In review {len(stages['review'])} · Blocked {len(stages['blocked'])}"
        f" · Done {done}",
    ]

    attention = []
    for card in open_cards:
        due_time = _due_time(card.get("due"))
        if card["overdue"]:
            attention.append(_card_line(card, "🔴 Overdue: "))
        elif due_time and now <= due_time <= now + DUE_SOON:
            attention.append(_card_line(card, "🟡 Due soon: "))
    attention += [_card_line(c, "⛔ Blocked: ") for c in stages["blocked"]]
    attention += [_card_line(c, "👤 No owner: ") for c in open_cards
                  if not c["members"]]
    lines += ["", "**⚠️ Needs attention**"]
    lines += attention or ["- Nothing overdue, due soon, blocked or unassigned ✅"]

    _section(lines, "🔨 In progress", stages["progress"], "Nothing in progress")
    _section(lines, "👀 In review / testing", stages["review"], "Nothing waiting for review")
    _section(lines, "📝 Not started", sorted(stages["todo"], key=_by_due_date),
             "Nothing left to start")

    team = {}
    for card in cards:
        stage = stage_of(card)
        for owner in card["members"] or ["Unassigned"]:
            row = team.setdefault(owner, {"done": 0, "active": 0, "todo": 0, "overdue": 0})
            if stage == "done":
                row["done"] += 1
            elif stage in ("progress", "review"):
                row["active"] += 1
            else:
                row["todo"] += 1
            if stage != "done" and card["overdue"]:
                row["overdue"] += 1
    lines += ["", "**👥 Team**"]
    if not team:
        lines.append("- No cards on the board")
    for owner, row in team.items():
        line = (f"- **{owner}**: {row['done']} done · {row['active']} in progress"
                f" · {row['todo']} to do")
        if row["overdue"]:
            line += f" · 🔴 {row['overdue']} overdue"
        lines.append(line)

    lines += ["", "_Reply here: what you finished, what you're doing today, "
              "and anything blocking you._"]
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
