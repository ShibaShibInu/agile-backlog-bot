import os
import unittest
from datetime import datetime, timezone
from unittest.mock import patch

import requests

from tests.helpers import BACKLOG, FAKE_ENV, make_response
from webex_client import (
    WebexError, format_standup, format_task_update, post_message,
)


class TestFormatting(unittest.TestCase):
    """TC-06: message formatting."""

    def test_standup_mentions_progress_overdue_and_owners(self):
        text = format_standup(BACKLOG)
        self.assertIn("Build CLI tables", text)
        self.assertIn("Ethan Guisama", text)
        self.assertIn("Justin Corpuz", text)

    def test_standup_with_empty_backlog_does_not_crash(self):
        self.assertIsInstance(format_standup([]), str)

    def test_standup_shows_sprint_progress(self):
        text = format_standup(BACKLOG)
        self.assertIn("1/4 cards done (25%)", text)

    def test_standup_counts_completed_cards_per_member(self):
        text = format_standup(BACKLOG)
        self.assertIn("**Cris Laguardia**: 1 done", text)
        self.assertIn("**Justin Corpuz**: 0 done", text)

    def test_standup_flags_cards_due_soon(self):
        now = datetime(2026, 12, 11, tzinfo=timezone.utc)
        card = dict(BACKLOG[1], due="2026-12-12T08:00:00.000Z")
        text = format_standup([card], now=now)
        self.assertIn("Due soon: Write tests", text)

    def test_done_cards_are_not_flagged_as_overdue(self):
        card = dict(BACKLOG[2], overdue=True)
        text = format_standup([card])
        self.assertNotIn("Overdue: Set up repo", text)
        self.assertIn("1/1 cards done (100%)", text)

    def test_task_update_shows_not_available_for_missing_values(self):
        text = format_task_update(BACKLOG[3])
        self.assertIn("No owner, no date", text)
        self.assertIn("Not available", text)


@patch.dict(os.environ, FAKE_ENV)
@patch("webex_client.requests.post")
class TestPostMessage(unittest.TestCase):
    """TC-05: posting messages. TC-07: no secrets in errors."""

    def test_returns_the_new_message_id(self, mock_post):
        mock_post.return_value = make_response(200, {"id": "msg-1"})
        self.assertEqual(post_message("hello"), "msg-1")

    def test_sends_the_documented_request(self, mock_post):
        mock_post.return_value = make_response(200, {"id": "msg-1"})
        post_message("hello **team**")
        call = mock_post.call_args
        url = call.args[0] if call.args else call.kwargs.get("url")
        self.assertEqual(url, "https://webexapis.com/v1/messages")
        self.assertEqual(call.kwargs["headers"]["Authorization"],
                         "Bearer fake-bot-token")
        self.assertEqual(call.kwargs["json"],
                         {"roomId": "fake-room", "markdown": "hello **team**"})
        self.assertIsNotNone(call.kwargs.get("timeout"))

    def test_timeout_raises_webex_error(self, mock_post):
        mock_post.side_effect = requests.exceptions.Timeout()
        with self.assertRaises(WebexError):
            post_message("hello")

    def test_http_errors_raise_webex_error_with_the_status(self, mock_post):
        for status in (400, 401, 403, 404, 429, 500):
            with self.subTest(status=status):
                mock_post.return_value = make_response(status, {})
                with self.assertRaises(WebexError) as ctx:
                    post_message("hello")
                self.assertIn(str(status), str(ctx.exception))

    def test_unexpected_json_raises_webex_error(self, mock_post):
        mock_post.return_value = make_response(200, [])
        with self.assertRaises(WebexError):
            post_message("hello")

    def test_errors_never_leak_the_bot_token(self, mock_post):
        mock_post.side_effect = requests.exceptions.ConnectionError(
            "failed, header Bearer " + FAKE_ENV["WEBEX_BOT_TOKEN"])
        with self.assertRaises(WebexError) as ctx:
            post_message("hello")
        self.assertNotIn(FAKE_ENV["WEBEX_BOT_TOKEN"], str(ctx.exception))
        self.assertIsNone(ctx.exception.__cause__)
        self.assertTrue(ctx.exception.__context__ is None
                        or ctx.exception.__suppress_context__)


if __name__ == "__main__":
    unittest.main()