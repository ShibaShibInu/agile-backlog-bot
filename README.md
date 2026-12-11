# agile-backlog-bot

A Python command-line tool that syncs a Trello backlog with a Webex team space. It reads the team's board through the Trello REST API and posts stand-up reminders and task updates to Webex through a bot.

Built for **IT26210 System Integration** at the University of Santo Tomas. Project paper: *Automated Agile Workflow Synchronization Using a Python-Based REST API Integration and Webex Chat Bot*.

## What it does

- Reads lists, cards, and members from a Trello board over HTTPS (read-only).
- Shows the backlog as tables grouped by list, with due dates and a `LATE` marker on overdue cards.
- Summarizes how many cards, and how many overdue cards, each member has.
- Builds a stand-up reminder (what is in progress, what is overdue, who owns what) and posts it to a Webex space.
- Posts an update about a single card to the same space.
- Previews every message and asks for confirmation before posting (skip with `--yes`).
- Can post the stand-up automatically every day through Windows Task Scheduler.
- Handles timeouts, bad credentials, rate limits, and empty boards with short error messages. Keys and tokens are never printed.

## How it works

```
Trello board --(REST API, GET)--> trello_client.py --> backlog_bot.py (CLI) --> display.py (tables)
                                                              |
                                                              v
                                          webex_client.py --(REST API, POST)--> Webex space
```

The project does not touch any network devices. All requests use a timeout.

## Requirements

- Python 3 with pip (the tests were verified on Python 3.12)
- A Trello account with an API key, an API token, and a board
- A Webex bot (access token) and a Webex space the bot has been added to
- Windows PowerShell for the optional daily scheduler

## Setup

**1. Clone the repository and install the packages**

Windows PowerShell:

```powershell
git clone https://github.com/ShibaShibInu/agile-backlog-bot.git
cd agile-backlog-bot
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS or Linux:

```bash
git clone https://github.com/ShibaShibInu/agile-backlog-bot.git
cd agile-backlog-bot
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**2. Create your `.env` file**

Copy the template and fill in the five values:

```powershell
Copy-Item .env.template .env      # macOS/Linux: cp .env.template .env
```

| Variable | What it is |
|---|---|
| `TRELLO_KEY` | Your Trello API key |
| `TRELLO_TOKEN` | A Trello API token for your account |
| `TRELLO_BOARD_ID` | The short ID in the board's URL: `https://trello.com/b/<BOARD_ID>/board-name` |
| `WEBEX_BOT_TOKEN` | The access token of your Webex bot |
| `WEBEX_ROOM_ID` | The ID of the Webex space the bot posts to |

Where to get them:

- Trello key and token: see the [Trello REST API documentation](https://developer.atlassian.com/cloud/trello/rest/).
- Webex bot: create a bot at [developer.webex.com](https://developer.webex.com), copy its access token, and add the bot to your space. You can find the space's room ID by listing the bot's rooms with the Webex Rooms API.

> **Never commit `.env`.** It is already listed in `.gitignore`. Do not share these values or put them in screenshots.

## Usage

Try it first with sample data. This needs no `.env` and posts nothing:

```powershell
python backlog_bot.py --sample backlog
```

| Command | What it does |
|---|---|
| `python backlog_bot.py` | Opens a numbered menu (view backlog, member summary, post stand-up, post task update) |
| `python backlog_bot.py backlog` | Shows cards by list. Filters: `--list "In Progress"` and `--overdue` |
| `python backlog_bot.py summary` | Shows cards and overdue cards per member |
| `python backlog_bot.py standup` | Previews the stand-up reminder, then posts it to Webex after you confirm |
| `python backlog_bot.py update <card>` | Previews and posts an update about one card. `<card>` is the `#` from the backlog table or part of the card name |

Options (`--sample` and `--no-color` work before or after the command; `--yes` goes after `standup` or `update`):

| Option | Meaning |
|---|---|
| `--sample` | Use built-in sample data and post nothing |
| `--no-color` | Plain text output |
| `--yes` | With `standup` or `update`: post without asking for confirmation |

Examples:

```powershell
python backlog_bot.py backlog --overdue
python backlog_bot.py standup
python backlog_bot.py update 3
python backlog_bot.py update "Unit tests" --yes
```

Example output (sample data, shortened):

```
In Progress (1)
+-----+-------------------------------------------+-----------------------+----------------------+
| #   | Card                                      | Members               | Due                  |
+-----+-------------------------------------------+-----------------------+----------------------+
| 2   | Trello client                             | Aaron                 | Dec 08 16:00 LATE    |
+-----+-------------------------------------------+-----------------------+----------------------+

Sprint Backlog (2)
+-----+-------------------------------------------+-----------------------+----------------------+
| #   | Card                                      | Members               | Due                  |
+-----+-------------------------------------------+-----------------------+----------------------+
| 4   | Unit tests                                | Justin                | Not available        |
| 5   | Demo script                               | Unassigned            | Not available        |
+-----+-------------------------------------------+-----------------------+----------------------+
```

Missing values are shown as `Not available`, and cards with no member are listed as `Unassigned`.

## Daily stand-up on Windows

`setup_scheduler.ps1` registers a Windows Task Scheduler job that posts the stand-up every day. Create the `.venv`, install the packages, and create your `.env` first. Then, from the repository folder:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup_scheduler.ps1                 # every day at 09:00
powershell -ExecutionPolicy Bypass -File .\setup_scheduler.ps1 -Time "08:30"   # choose another time
Start-ScheduledTask -TaskName AgileBacklogBotStandup                           # test it now
powershell -ExecutionPolicy Bypass -File .\setup_scheduler.ps1 -Remove         # remove the job
```

The task runs only while you are signed in to Windows. If the computer was off at the scheduled time, the stand-up is posted the next time it is on.

## Tests

```powershell
python -m unittest discover -s tests -t . -v
```

The suite has 31 tests. They use Python's `unittest` with `unittest.mock`: the Trello and Webex requests are replaced with fake responses and settings come from fake environment variables, so the tests need no `.env`, no internet connection, and send no messages.

| Test file | Covers |
|---|---|
| `tests/test_config.py` | Loading settings, naming missing variables, importing without a `.env` |
| `tests/test_trello_client.py` | Card data, overdue logic, grouping, member summary, timeouts, HTTP errors, unreadable replies, no secrets in errors |
| `tests/test_webex_client.py` | Message formatting, the Webex request, error handling, no secrets in errors |
| `tests/test_smoke.py` | Checks that the test setup runs |

## Continuous integration

The `Jenkinsfile` defines a Jenkins pipeline with three stages: **Checkout**, **Install** (a virtual environment and `requirements.txt`), and **Test** (the same `unittest` command as above). Jenkins checks the repository about every two minutes and builds when it finds a new commit. A failing test fails the build.

## Project structure

```
backlog_bot.py        Command-line interface (commands, menu, preview and post flow)
display.py            Tables, colors, and messages for the terminal
trello_client.py      Trello requests: get_backlog(), group_by_list(), summary_by_member()
webex_client.py       format_standup(), format_task_update(), post_message()
config.py             load_settings(): reads the five values from .env
setup_scheduler.ps1   Registers the daily Windows stand-up job
Jenkinsfile           CI pipeline
requirements.txt      Python packages
.env.template         Template for your .env file
tests/                Unit tests
LICENSE               MIT license
```

## Troubleshooting

| Message | What to check |
|---|---|
| `Missing environment variables: ...` | Fill in the named variables in `.env` |
| `Trello returned HTTP 401` | The Trello key or token is wrong or expired |
| `Trello returned HTTP 404` | `TRELLO_BOARD_ID` is wrong |
| `Trello returned HTTP 429` | Too many requests; wait a moment and try again |
| `Webex returned HTTP 401` or `404` | The bot token is wrong, or the room ID is wrong or the bot is not in the space |
| Old credentials keep being used | Values already set in your terminal session win over `.env`. Clear any old `TRELLO_*` and `WEBEX_*` variables and run again |

## Limitations

- One Trello board and one Webex space.
- Command-line only; there is no graphical interface.
- Trello access is read-only. The bot posts to Webex but does not read replies.
- The daily scheduler is for Windows only.
- Credentials are kept in a local `.env` file, which is suitable for a class project but not for production use.

## Team

| Member | Role | Main work |
|---|---|---|
| Cris Justine Laguardia | Scrum Leader | Repository, branches, Jenkins, pull request reviews |
| Aaron Jacob Yumul | Recorder | `config.py`, `trello_client.py`, `webex_client.py` |
| Ethan Joshua Guisama | UI/UX Developer | `backlog_bot.py`, `display.py` |
| Justin Curt Corpuz | QA Tester | Unit tests, test cases, evidence, appendices |

Work follows a simple Git flow: branch from `develop`, open a pull request with one reviewer, and merge through the team lead.

## License

Released under the [MIT License](LICENSE).
