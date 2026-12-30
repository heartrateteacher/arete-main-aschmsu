# Arete

Arete helps tutors prepare educational materials, assign work and follow student progress.
The first workflow to verify is [teacher chat → save → assign to a student](specs/contracts/collections.md#2-first-acceptance-scenario).

| Start here | Use it for |
| --- | --- |
| [Roadmap](specs/roadmap.md) | Delivery order, trade-offs and completion checks |
| [Knowledge map](specs/README.md) | Document owners and shared skills |
| [Agent instructions](AGENTS.md) | How to work in this repository |
| [Product design](specs/design.md) | Users, outcomes and scope |
| [Application overview](specs/architecture/overview.md) | Current architecture and source entry points |
| [Contracts](specs/contracts/README.md) | Existing interfaces, required behavior and gaps |

## Development status

This checkout has no verified local setup yet. The initial inspection did not start the service.
The first implementation step is [the uv baseline](specs/roadmap.md#step-1-scope).
The current tree has [direct requirements](requirements.txt) and no project lockfile.
Use uv from the first environment. Wait for the manifest and lock before using a frozen sync.
See [runtime compatibility](specs/architecture/decisions.md#3-compatibility-evidence) before choosing Python.

**Database warning.** Importing [run.py](run.py) can change the configured PostgreSQL schema.
Use only an isolated development database. The committed SQLite files are historical.
Read [startup notes](DEV_NOTES.md) and [data handling](specs/contracts/data-handling.md) first.

## Current entry points

These commands describe the existing source and deployment file. They have not been verified in
a fresh environment. Set the [environment inputs](specs/contracts/configuration.md#1-current-inputs)
in the process before startup. Do not copy deployment credentials into local tests.

| Task | Current entry point |
| --- | --- |
| Local server | `python run.py` inside the prepared environment. This starts Flask in debug mode. |
| Frontend | Flask serves Jinja pages and static files. No separate frontend build is configured. |
| Hosted build | [render.yaml](render.yaml) still declares `pip install -r requirements.txt`. This is the existing host command only. |
| Hosted start | `gunicorn run:app`. See the [deployment constraints](specs/contracts/deployment.md). |
| Tests, lint and AI evaluation | No verified commands yet. Add them here with the corresponding tools. |

## Checks that need no installation

From the repository root, inspect the worktree and check whitespace in tracked changes.

```sh
git status --short --branch
git diff --check
git diff --cached --check
```

Check the shared skill links and list the available workflows.

```sh
test "$(readlink .claude/skills)" = ../.agents/skills
test "$(readlink .cursor/skills)" = ../.agents/skills
ls .agents/skills/*/SKILL.md
```

## Agent handoff

For a numbered task, use [feature delivery](.agents/skills/feature-delivery/SKILL.md).
Read the next open step in the [roadmap](specs/roadmap.md). Keep a completed local
change available for review before starting a separate task.
