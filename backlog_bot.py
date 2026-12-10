"""Command line interface for the Agile backlog bot."""
import argparse
import sys

import display


def sample_card(num, name, list_name, members, due=None, overdue=False):
    return {"id": f"s{num}", "name": name, "list": list_name,
            "members": members, "due": due, "overdue": overdue,
            "labels": [], "url": None}


SAMPLE_CARDS = [
    sample_card(1, "Write project charter", "Done", ["Cris"]),
    sample_card(2, "Trello client", "In Progress", ["Aaron"],
                "2026-12-08T16:00:00.000Z", True),
    sample_card(3, "CLI tables and colors", "In Review", ["Ethan"],
                "2026-12-12T16:00:00.000Z"),
    sample_card(4, "Unit tests", "Sprint Backlog", ["Justin"]),
    sample_card(5, "Demo script", "Sprint Backlog", []),
]


class BotError(Exception):
    """A problem with a message that is safe to show."""


def load_cards(sample):
    if sample:
        display.info("Using sample data.")
        return SAMPLE_CARDS
    try:
        import trello_client
    except ImportError:
        raise BotError("Cannot load trello_client. Check your install, "
                       "or try --sample.")
    try:
        return trello_client.get_backlog()
    except (trello_client.TrelloError, ValueError) as exc:
        raise BotError(str(exc))


def group_cards(cards):
    try:
        from trello_client import group_by_list
    except ImportError:
        groups = {}
        for card in cards:
            groups.setdefault(card["list"], []).append(card)
        return groups
    return group_by_list(cards)


def count_by_member(cards):
    try:
        from trello_client import summary_by_member
    except ImportError:
        summary = {}
        for card in cards:
            for name in card["members"] or ["Unassigned"]:
                row = summary.setdefault(name, {"total": 0, "overdue": 0})
                row["total"] += 1
                row["overdue"] += int(card["overdue"])
        return summary
    return summary_by_member(cards)


def show_backlog(cards, list_name=None, overdue=False):
    numbers = {card["id"]: i for i, card in enumerate(cards, 1)}
    if list_name:
        cards = [c for c in cards
                 if (c["list"] or "").lower() == list_name.lower()]
    if overdue:
        cards = [c for c in cards if c["overdue"]]
    display.show_backlog(group_cards(cards), numbers)


def find_card(cards, query):
    """Find a card by its table number or part of its name."""
    if query.isdecimal() and 1 <= int(query) <= len(cards):
        return cards[int(query) - 1]
    matches = [c for c in cards
               if query and query.lower() in (c["name"] or "").lower()]
    if len(matches) == 1:
        return matches[0]
    reason = "More than one card matches" if matches else "No card matches"
    raise BotError(f"{reason} '{query}'. Use the # from the backlog table.")


def send(cards, sample, yes, query=None):
    """Preview a stand-up (or one card update), then post it."""
    card = None if query is None else find_card(cards, query)
    try:
        import webex_client
    except ImportError:
        raise BotError("webex_client is not ready yet.")
    if card is None:
        message = webex_client.format_standup(cards)
    else:
        message = webex_client.format_task_update(card)
    display.show_preview(message)
    if sample:
        display.info("Sample mode: nothing was posted.")
        return
    if not yes and input("Post to Webex? [y/N] ").strip().lower() != "y":
        display.info("Cancelled.")
        return
    try:
        webex_client.post_message(message)
    except (webex_client.WebexError, ValueError) as exc:
        raise BotError(str(exc))
    display.success("Posted to Webex.")


def menu(sample):
    while True:
        print()
        print(display.color("Team Backlog Bot", "bold", "cyan"))
        print("  1) View backlog\n  2) Member summary\n"
              "  3) Post stand-up\n  4) Post task update\n  q) Quit")
        choice = input("Choose: ").strip().lower()
        if choice == "q":
            return
        if choice not in ("1", "2", "3", "4"):
            display.error("Pick 1, 2, 3, 4 or q.")
            continue
        try:
            cards = load_cards(sample)
            if choice == "1":
                show_backlog(cards)
            elif choice == "2":
                display.show_summary(count_by_member(cards))
            elif choice == "3":
                send(cards, sample, False)
            else:
                show_backlog(cards)
                send(cards, sample, False, input("Card #: ").strip())
        except BotError as exc:
            display.error(exc)


def build_parser():
    common = argparse.ArgumentParser(add_help=False,
                                     argument_default=argparse.SUPPRESS)
    common.add_argument("--sample", action="store_true",
                        help="use sample data, post nothing")
    common.add_argument("--no-color", action="store_true",
                        help="plain text output")
    parser = argparse.ArgumentParser(
        description="Team backlog bot. Run with no command for a menu.",
        parents=[common])
    commands = parser.add_subparsers(dest="command")

    def add(name, text):
        return commands.add_parser(name, help=text, parents=[common])

    backlog = add("backlog", "show cards by list")
    backlog.add_argument("--list", help="only this list")
    backlog.add_argument("--overdue", action="store_true")
    add("summary", "cards per member")
    standup = add("standup", "post a stand-up reminder")
    update = add("update", "post an update about one card")
    update.add_argument("card", help="card # or part of its name")
    for command in (standup, update):
        command.add_argument("--yes", action="store_true",
                             help="post without asking")
    return parser


def main(argv=None):
    sys.stdout.reconfigure(errors="replace")
    args = build_parser().parse_args(argv)
    sample = getattr(args, "sample", False)
    if getattr(args, "no_color", False):
        display.use_color = False
    try:
        if args.command is None:
            menu(sample)
            return 0
        cards = load_cards(sample)
        if args.command == "backlog":
            show_backlog(cards, args.list, args.overdue)
        elif args.command == "summary":
            display.show_summary(count_by_member(cards))
        else:
            send(cards, sample, args.yes, getattr(args, "card", None))
    except BotError as exc:
        display.error(exc)
        return 1
    except (KeyboardInterrupt, EOFError):
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
