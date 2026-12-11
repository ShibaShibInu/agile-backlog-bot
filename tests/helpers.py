from unittest.mock import MagicMock

import requests

FAKE_ENV = {
    "TRELLO_KEY": "fake-key",
    "TRELLO_TOKEN": "fake-token",
    "TRELLO_BOARD_ID": "fake-board",
    "WEBEX_BOT_TOKEN": "fake-bot-token",
    "WEBEX_ROOM_ID": "fake-room",
}

BACKLOG = [
    {"id": "c1", "name": "Build CLI tables", "list": "In Progress",
     "members": ["Ethan Guisama"], "due": "2020-01-01T08:00:00.000Z",
     "overdue": True, "labels": ["ui"], "url": "https://trello.com/c/abc1"},
    {"id": "c2", "name": "Write tests", "list": "Sprint Backlog",
     "members": ["Justin Corpuz"], "due": "2099-01-01T08:00:00.000Z",
     "overdue": False, "labels": [], "url": "https://trello.com/c/abc2"},
    {"id": "c3", "name": "Set up repo", "list": "Done",
     "members": ["Cris Laguardia"], "due": "2020-01-02T08:00:00.000Z",
     "overdue": False, "labels": ["setup"], "url": "https://trello.com/c/abc3"},
    {"id": "c4", "name": "No owner, no date", "list": "Sprint Backlog",
     "members": [], "due": None, "overdue": False, "labels": [], "url": None},
]


def make_response(status=200, data=None, bad_json=False):
    """A fake requests response."""
    response = MagicMock(status_code=status)
    if bad_json:
        error = getattr(requests.exceptions, "JSONDecodeError", ValueError)
        response.json.side_effect = (error("bad", "doc", 0)
                                     if error is not ValueError
                                     else ValueError("bad"))
    else:
        response.json.return_value = data
    return response


def trello_router(lists, cards, members, status=200):
    """Fake requests.get that answers by URL, so call order does not matter."""
    replies = {"/lists": lists, "/cards": cards, "/members": members}

    def fake_get(url, *args, **kwargs):
        for part, data in replies.items():
            if part in url:
                return make_response(status, data)
        raise AssertionError("Unexpected URL: " + url)

    return fake_get


def one_card(**overrides):
    """A Trello board with exactly one card; change fields with keywords."""
    card = {"id": "c1", "name": "Task", "due": None, "dueComplete": False,
            "idList": "l1", "idMembers": [], "labels": [],
            "shortUrl": "https://trello.com/c/abc"}
    card.update(overrides)
    return trello_router(
        lists=[{"id": "l1", "name": "In Progress"}],
        cards=[card],
        members=[{"id": "m1", "fullName": "Ethan Guisama"}],
    )