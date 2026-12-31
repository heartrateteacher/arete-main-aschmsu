# Arete

Arete helps tutors prepare educational materials, assign work and follow student progress.
Teachers can use AI chat to prepare worksheets, edit and save them, then assign them to students.

| Start here | Use it for |
| --- | --- |
| [Roadmap](specs/roadmap.md) | Delivery order, trade-offs and completion checks |
| [Knowledge map](specs/README.md) | Document owners and shared skills |
| [Agent instructions](AGENTS.md) | How to work in this repository |
| [Product design](specs/design.md) | Users, outcomes and scope |
| [Application overview](specs/architecture/overview.md) | Current architecture and source entry points |
| [Contracts](specs/contracts/README.md) | Existing interfaces, required behavior and gaps |

## Development status

Arete uses Flask, Jinja and PostgreSQL. Local setup has not yet been verified.
The [development plan](specs/roadmap.md#step-1-scope) uses uv from the first environment.

**Before starting the app**, read the [startup notes](DEV_NOTES.md#startup).
Importing [run.py](run.py) can change the configured database. Use an isolated
development database. The committed SQLite files are [historical material](specs/contracts/data-handling.md).
