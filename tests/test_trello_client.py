import os
import unittest
from unittest.mock import patch

import requests

from tests.helpers import (
    BACKLOG, FAKE_ENV, make_response, one_card, trello_router,
)
from trello_client import (
    TrelloError, get_backlog, group_by_list, summary_by_member,
)

PAST = "2020-01-01T08:00:00.000Z"
FUTURE = "2099-01-01T08:00:00.000Z"


@patch.dict(os.environ, FAKE_ENV)
@patch("trello_client.requests.get")
class TestGetBacklog(unittest.TestCase):
    """TC-02: backlog card data."""

    def test_empty_board_returns_empty_list(self, mock_get):
        mock_get.side_effect = trello_router(lists=[], cards=[], members=[])
        self.assertEqual(get_backlog(), [])

    def test_card_fields(self, mock_get):
        mock_get.side_effect = one_card(
            idMembers=["m1"], labels=[{"name": "ui"}])
        card = get_backlog()[0]
        self.assertEqual(card["name"], "Task")
        self.assertEqual(card["list"], "In Progress")
        self.assertEqual(card["members"], ["Ethan Guisama"])
        self.assertEqual(card["labels"], ["ui"])
        self.assertIsNone(card["due"])
        self.assertFalse(card["overdue"])

    def test_past_due_and_not_complete_is_overdue(self, mock_get):
        mock_get.side_effect = one_card(due=PAST)
        self.assertTrue(get_backlog()[0]["overdue"])

    def test_future_due_is_not_overdue(self, mock_get):
        mock_get.side_effect = one_card(due=FUTURE)
        self.assertFalse(get_backlog()[0]["overdue"])

    def test_past_due_but_complete_is_not_overdue(self, mock_get):
        mock_get.side_effect = one_card(due=PAST, dueComplete=True)
        self.assertFalse(get_backlog()[0]["overdue"])

    def test_card_without_members_or_url_uses_safe_defaults(self, mock_get):
        mock_get.side_effect = one_card(shortUrl=None)
        card = get_backlog()[0]
        self.assertEqual(card["members"], [])
        self.assertIsNone(card["url"])


@patch.dict(os.environ, FAKE_ENV)
@patch("trello_client.requests.get")
class TestTrelloErrors(unittest.TestCase):
    """TC-03: errors and timeouts. TC-07: no secrets in errors."""

    def test_timeout_raises_trello_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.Timeout()
        with self.assertRaises(TrelloError):
            get_backlog()

    def test_connection_error_raises_trello_error(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError()
        with self.assertRaises(TrelloError):
            get_backlog()

    def test_http_errors_raise_trello_error_with_the_status(self, mock_get):
        for status in (401, 403, 404, 429, 500):
            with self.subTest(status=status):
                mock_get.side_effect = trello_router([], [], [], status=status)
                with self.assertRaises(TrelloError) as ctx:
                    get_backlog()
                self.assertIn(str(status), str(ctx.exception))

    def test_invalid_json_raises_trello_error(self, mock_get):
        mock_get.return_value = make_response(bad_json=True)
        with self.assertRaises(TrelloError):
            get_backlog()

    def test_non_list_reply_raises_trello_error(self, mock_get):
        mock_get.side_effect = trello_router(
            lists=[], members=[], cards={"message": "oops"})
        with self.assertRaises(TrelloError):
            get_backlog()

    def test_error_does_not_leak_the_token(self, mock_get):
        mock_get.side_effect = requests.exceptions.ConnectionError(
            "failed url: ...token=" + FAKE_ENV["TRELLO_TOKEN"])
        with self.assertRaises(TrelloError) as ctx:
            get_backlog()
        self.assertNotIn(FAKE_ENV["TRELLO_TOKEN"], str(ctx.exception))
        self.assertIsNone(ctx.exception.__cause__)
        self.assertTrue(ctx.exception.__context__ is None
                        or ctx.exception.__suppress_context__)

    def test_key_and_token_go_in_params_not_in_the_url(self, mock_get):
        mock_get.side_effect = one_card()
        get_backlog()
        for call in mock_get.call_args_list:
            url = call.args[0] if call.args else call.kwargs.get("url")
            params = call.kwargs.get("params", {})
            self.assertEqual(params.get("key"), FAKE_ENV["TRELLO_KEY"])
            self.assertEqual(params.get("token"), FAKE_ENV["TRELLO_TOKEN"])
            self.assertNotIn(FAKE_ENV["TRELLO_KEY"], url)
            self.assertNotIn(FAKE_ENV["TRELLO_TOKEN"], url)
            self.assertIsNotNone(call.kwargs.get("timeout"))


class TestGroupAndSummary(unittest.TestCase):
    """TC-04: group_by_list and summary_by_member (no mocks needed)."""

    def test_groups_cards_under_their_list_name(self):
        grouped = group_by_list(BACKLOG)
        self.assertEqual([c["name"] for c in grouped["Sprint Backlog"]],
                         ["Write tests", "No owner, no date"])

    def test_lists_are_in_order_of_first_appearance(self):
        self.assertEqual(list(group_by_list(BACKLOG)),
                         ["In Progress", "Sprint Backlog", "Done"])

    def test_counts_total_and_overdue_per_member(self):
        summary = summary_by_member(BACKLOG)
        self.assertEqual(summary["Ethan Guisama"], {"total": 1, "overdue": 1})
        self.assertEqual(summary["Justin Corpuz"], {"total": 1, "overdue": 0})

    def test_cards_without_a_member_go_under_unassigned(self):
        self.assertEqual(summary_by_member(BACKLOG)["Unassigned"],
                         {"total": 1, "overdue": 0})


if __name__ == "__main__":
    unittest.main()