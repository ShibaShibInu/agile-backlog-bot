"""Rich tables and colors for the backlog bot."""
from datetime import datetime

from rich import box
from rich.console import Console
from rich.table import Table
from rich.text import Text

NA = "Not available"
use_color = True  # backlog_bot.py sets this to False for --no-color


def console(**options):
    if not use_color:
        options["color_system"] = None
    return Console(highlight=False, **options)


def color(text, *styles):
    """Return text with styles applied, ready for print()."""
    out = console()
    with out.capture() as captured:
        out.print(Text(str(text), style=" ".join(styles)), end="",
                  soft_wrap=True)
    return captured.get()


def error(message):
    console(stderr=True).print(Text(f"Error: {message}", style="red"))


def success(message):
    console().print(Text(message, style="green"))


def info(message):
    console().print(Text(message, style="dim"))


def format_due(due):
    if not due:
        return NA
    date = datetime.fromisoformat(due.replace("Z", "+00:00")).astimezone()
    return date.strftime("%b %d %H:%M")


def show_backlog(groups, numbers):
    """groups: {list name: cards}. numbers: {card id: number}."""
    if not groups:
        info("No cards to show.")
        return
    for list_name, cards in groups.items():
        table = Table(title=Text(f"{list_name or NA} ({len(cards)})",
                                 style="bold cyan"),
                      title_justify="left", box=box.ROUNDED, expand=True)
        table.add_column("#", justify="right", width=3)
        table.add_column("Card", ratio=3)
        table.add_column("Members", ratio=2)
        table.add_column("Due", ratio=2)
        for card in cards:
            due = format_due(card["due"])
            if card["overdue"]:
                due += " LATE"
            cells = [numbers[card["id"]], card["name"] or NA,
                     ", ".join(card["members"]) or "Unassigned", due]
            table.add_row(*(Text(str(c)) for c in cells),
                          style="red" if card["overdue"] else None)
        console().print(table)


def show_summary(summary):
    if not summary:
        info("No cards to summarize.")
        return
    table = Table(box=box.ROUNDED)
    table.add_column("Member")
    table.add_column("Cards", justify="right")
    table.add_column("Overdue", justify="right")
    for name, counts in summary.items():
        table.add_row(Text(name), str(counts["total"]),
                      str(counts["overdue"]),
                      style="yellow" if counts["overdue"] else None)
    console().print(table)


def show_preview(message):
    out = console()
    out.rule("Message preview")
    out.print(Text(message))
    out.rule()
