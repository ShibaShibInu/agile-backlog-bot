"""Tables and colors for the backlog bot."""
import os
import shutil
import sys
from datetime import datetime

NA = "Not available"
CODES = {"bold": "1", "dim": "2", "red": "31", "green": "32",
         "yellow": "33", "cyan": "36"}
use_color = sys.stdout.isatty() and "NO_COLOR" not in os.environ
if use_color and os.name == "nt":
    os.system("")  # turns on ANSI colors in Windows terminals


def color(text, *styles):
    if not use_color or not styles:
        return text
    codes = ";".join(CODES[s] for s in styles)
    return f"\033[{codes}m{text}\033[0m"


def error(message):
    print(color(f"Error: {message}", "red"), file=sys.stderr)


def success(message):
    print(color(message, "green"))


def info(message):
    print(color(message, "dim"))


def fit(text, width):
    text = " ".join(str(text).split())
    if len(text) > width:
        text = text[:width - 3] + "..."
    return text.ljust(width)


def format_due(due):
    if not due:
        return NA
    date = datetime.fromisoformat(due.replace("Z", "+00:00")).astimezone()
    return date.strftime("%b %d %H:%M")


def table(headers, rows, widths, styles=None):
    line = "+" + "+".join("-" * (w + 2) for w in widths) + "+"

    def row(cells, style):
        padded = (color(fit(c, w), *style) for c, w in zip(cells, widths))
        return "| " + " | ".join(padded) + " |"

    print(line)
    print(row(headers, ("bold",)))
    print(line)
    for i, cells in enumerate(rows):
        print(row(cells, styles[i] if styles else ()))
    print(line)


def show_backlog(groups, numbers):
    """groups: {list name: cards}. numbers: {card id: number}."""
    if not groups:
        info("No cards to show.")
        return
    space = max(shutil.get_terminal_size((100, 24)).columns - 38, 36)
    name_w = min(space * 2 // 3, 48)
    member_w = min(space - name_w, 24)
    widths = [3, name_w, member_w, 20]
    for list_name, cards in groups.items():
        print()
        print(color(f"{list_name or NA} ({len(cards)})", "bold", "cyan"))
        rows, styles = [], []
        for card in cards:
            due = format_due(card["due"])
            if card["overdue"]:
                due += " LATE"
            rows.append([numbers[card["id"]], card["name"] or NA,
                         ", ".join(card["members"]) or "Unassigned", due])
            styles.append(("red",) if card["overdue"] else ())
        table(["#", "Card", "Members", "Due"], rows, widths, styles)


def show_summary(summary):
    if not summary:
        info("No cards to summarize.")
        return
    rows, styles = [], []
    for name, counts in summary.items():
        rows.append([name, counts["total"], counts["overdue"]])
        styles.append(("yellow",) if counts["overdue"] else ())
    print()
    table(["Member", "Cards", "Overdue"], rows, [28, 5, 7], styles)


def show_preview(message):
    print()
    print(color("--- Message preview ---", "bold"))
    print(message)
    print(color("-----------------------", "bold"))
