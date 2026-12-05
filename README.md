# DoorLedger

A local admission desk for free workshops. Staff create capacity-limited events, issue tickets, cancel unused seats, check in arrivals and reconcile the roster. This project implements idea 9, Event Planning and Ticketing System.

## Setup

Install Python 3.10 or later with its standard sqlite3 module. Open a terminal in the repository root. No package installation, keys or configuration file are needed. If your interpreter command is python3 or py, use it in place of python below.

```
python --version
python -m src --help
python verify.py
```

The default database is doorledger.sqlite3 in the current directory. To choose another location, put --db before the command. The parent directory must exist and be writable. The first command initializes the file. Use a new filename for a fresh demo.

## Run a two-seat workshop

These commands assume an empty demo.sqlite3, where the first event and first two tickets receive IDs 1, 1 and 2. With an existing file, substitute the IDs returned by create and issue.

```
python -m src --db demo.sqlite3 create "Open studio" 2
python -m src --db demo.sqlite3 issue 1 H-0001
python -m src --db demo.sqlite3 issue 1 H-0002
python -m src --db demo.sqlite3 cancel 1 2
python -m src --db demo.sqlite3 admit 1 1
python -m src --db demo.sqlite3 roster 1
```

The final roster has active = 1, admitted = 1 and available = 1. It contains both the admitted and cancelled ticket. Run the admit command a second time for ticket 1. It returns REPEAT, allow_entry false and the original time. Use allow_entry for the door decision. Only true permits entry. A rejected operation returns a JSON error. Help is available with each command, for example python -m src admit --help.

| Command | Arguments | Result |
| --- | --- | --- |
| create | title capacity | Event ID, trimmed title and fixed capacity |
| issue | event_id holder | New ticket ID and ISSUED, or a rule error |
| cancel | event_id ticket_id | CANCELLED when the ticket was unused |
| admit | event_id ticket_id | ADMIT on first entry, REPEAT and the original time on later checks |
| roster | event_id | Event totals and all its ticket rows in ID order |

Successful commands emit one JSON object on stdout and exit 0. Domain errors emit a JSON object on stderr and exit 2. Argument syntax errors use argparse usage text and exit 2. File or SQLite errors emit STORAGE_ERROR and exit 3. Numeric ticket IDs are desk lookup keys. Identity is checked by staff outside the application.

## Test

```
python verify.py
python verify.py --output build/verification.json
python -m unittest discover -v
```

The first command runs all registered tests and the coverage check. The second also writes machine-readable evidence. The third runs the assertions once in verbose mode. Tests use temporary databases and synthetic holder references.

## Project records

- [Requirements and existing systems](docs/requirements.md)
- [Design, use cases and decisions](docs/design.md) and [exported diagrams](docs/models.pdf)
- [Verification plan](docs/test-plan.md) and [case register](docs/test-cases.csv)
- [Task board](docs/process/board.md) and [defect log](docs/process/defects.md)
- [Test report](docs/test-report.md) and [case-by-case results](docs/test-results.csv)
- [Requirements traceability](docs/traceability.md)
- [Change request and impact analysis](docs/process/change-01.md)
- [Completed code review](docs/process/review.md)
- [Project reflection](docs/reflection.md)

The main branch contains the release. The dev branch preserves the working history. The step-1 through step-4 tags mark the scope, design, original working system and verified change. To inspect the change in isolation, run git diff step-3..step-4 -- src.
