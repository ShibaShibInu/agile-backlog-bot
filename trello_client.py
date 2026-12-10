"""Read the team backlog from Trello."""
from datetime import datetime, timezone

import requests

from config import load_settings

BASE_URL = "https://api.trello.com/1"
TIMEOUT = 10


class TrelloError(Exception):
    """Raised when a Trello request fails. Message never holds the URL."""


def _get(path, settings, fields):
    url = f"{BASE_URL}{path}"
    params = {
        "key": settings["trello_key"],
        "token": settings["trello_token"],
        "fields": fields,
    }
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT)
    except requests.RequestException:
        raise TrelloError("Trello request failed") from None
    if response.status_code != 200:
        raise TrelloError(f"Trello returned HTTP {response.status_code}")
    try:
        data = response.json()
    except ValueError:
        raise TrelloError("Trello returned invalid JSON") from None
    if not isinstance(data, list):
        raise TrelloError("Trello returned an unexpected reply")
    return data


def _is_overdue(due, due_complete):
    if not due or due_complete:
        return False
    try:
        due_time = datetime.fromisoformat(due.replace("Z", "+00:00"))
    except ValueError:
        return False
    return due_time < datetime.now(timezone.utc)


def get_backlog():
    """Return one dict per card, in board order."""
    settings = load_settings()
    board = settings["board_id"]

    lists = _get(f"/boards/{board}/lists", settings, "name")
    members = _get(f"/boards/{board}/members", settings, "fullName")
    cards = _get(
        f"/boards/{board}/cards",
        settings,
        "name,due,dueComplete,idList,idMembers,labels,shortUrl",
    )

    list_names = {item.get("id"): item.get("name") for item in lists}
    member_names = {item.get("id"): item.get("fullName") for item in members}

    backlog = []
    for card in cards:
        due = card.get("due") or None
        backlog.append({
            "id": card.get("id"),
            "name": card.get("name"),
            "list": list_names.get(card.get("idList")),
            "members": [
                member_names[m]
                for m in card.get("idMembers") or []
                if member_names.get(m)
            ],
            "due": due,
            "overdue": _is_overdue(due, card.get("dueComplete")),
            "labels": [
                label["name"]
                for label in card.get("labels") or []
                if label.get("name")
            ],
            "url": card.get("shortUrl"),
        })
    return backlog


def group_by_list(cards):
    """Dict of list name -> cards, in the order lists first appear."""
    grouped = {}
    for card in cards:
        grouped.setdefault(card["list"], []).append(card)
    return grouped


def summary_by_member(cards):
    """Dict of member name -> {"total": n, "overdue": m}."""
    summary = {}
    for card in cards:
        owners = card["members"] or ["Unassigned"]
        for owner in owners:
            entry = summary.setdefault(owner, {"total": 0, "overdue": 0})
            entry["total"] += 1
            if card["overdue"]:
                entry["overdue"] += 1
    return summary
