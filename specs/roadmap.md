# Arete modernization roadmap

## 1. Start here

The first milestone is a repeatable teacher-to-student workflow on an isolated development system.
See the [product design](design.md), [current application](architecture/overview.md) and [contracts](contracts/README.md).
The [decision record](architecture/decisions.md) explains the stack options and migration costs.

**Next delivery after setup review** — `Use feature-delivery for roadmap step 1.`
The [step 1 scope](#step-1-scope) defines the first environment and its checks.

Keep the IDs stable. Each row is a separate review. Read the dependencies before starting a row.
A step in **Planned** state needs work. **Ready for review** means the local checks passed.
Use **Done** after the user accepts the result. **Conditional** means the trigger must occur first.
**Covered by 0** retains the old 1A identifier without creating a separate work item.
The recommendations below are proposals. Confirm changes to user rights, visible behavior and paid services at their step.

Suggested sequence, subject to the dependencies below:

1. Review step 0. Deliver 1, 2, 3 and 4.
2. Agree on the policies in 5. Repair the primary workflow in 6 and 7.
3. Bring 19, 20 and 23 forward once their tests exist. Each can proceed independently of the AI refactor.
4. Implement 11, 12, 17 and 21 early. Use 13–16 to separate the AI workflow.
5. Repair 8–10 and 22 as their tests permit. Complete 18 before a hosted pilot.
6. Reassess deployment and optional replacements with evidence in 24–29.

## 2. Foundations and acceptance tests

| ID | State | Goal and files | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 0 | Ready for review | Give agents one set of instructions, skills and specifications. See the [adoption record](#9-setup-inventory). | Approved scope | One root README. All active links and skill entry points resolve. Ignore rules preserve tracked inputs. Application files and data are unchanged. |
| 1 | Planned | Establish the first local environment with uv. Add `pyproject.toml`, `uv.lock`, `.python-version`, `.env.example` and isolated smoke fixtures. | 0 | A fresh locked sync can start Flask, render login and an authenticated page, and read and write disposable PostgreSQL. Record exact commands and observed defects in their owners. No external credentials or provider requests. |
| 1A | Covered by 0 | Identify committed historical files. See [data handling](contracts/data-handling.md). | Existing checkout | The original database and upload files match the recorded Git revision. No backup service or separate restore task. |
| 2 | Planned | Automate the [first workflow](contracts/collections.md#2-first-acceptance-scenario) in `tests/e2e/test_teacher_chat_assignment.py` with Playwright, PostgreSQL and a controlled model transport. | 1 | The run verifies the saved version, recipient, viewed state and denied access. Count writes. Reproduce duplicate or misleading saves separately from the acceptance expectation. |
| 3 | Planned | Add focused regression cases for the surrounding workflows. | 1 | Cover login and role changes, relationship removal, group membership, lesson charges, quiz submission, training review and foreign collection access. Capture a failing case for each confirmed defect before repair. |
| 4 | Planned | Add repeatable checks in `pyproject.toml` and `.github/workflows/ci.yml`. | 2, 3 | A clean worker uses the same lock as development. pytest, the browser scenario and scoped Ruff checks run with synthetic inputs. Track existing failures explicitly. An unexpected regression fails CI. |

### Step 1 scope

- Start from the direct requirements in [requirements.txt](../requirements.txt). Attempt the compatible Python 3.13 baseline first.
  Resolve only the retained runtime and test dependencies. Do not create a temporary pip environment.
- Verify the database is disposable before importing [run.py](../run.py). Let the existing
  initializer run there only. Use synthetic records. Never connect tests to a shared database.
  Solve any local SSL or startup issue with the smallest isolated change. Keep host settings explicit.
- In a clean checkout, repeat the frozen sync. Check the redirect from `/` when signed out,
  log in at `/login` with a synthetic account, load the dashboard, then sign out.
  Verify a database write through a new connection. Document how to repeat the checks.
- Keep the existing deployment usable. When adding the lock, derive any required compatibility export
  from it or switch the build to a tested frozen uv install in the same change.
  Check the build inputs together. Do not maintain two independent dependency lists.
- Record verified commands in the [root README](../README.md). Leave application redesign, actual
  provider calls, historical imports and production infrastructure outside this step.

## 3. Business behavior

| ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 5 | Planned | Resolve the assignment and access choices below. Update [access](contracts/access.md) and [collections](contracts/collections.md). | 2, 3 | Each operation has an owner, permitted callers, error behavior and a tested example. Cover both modes, group membership changes and edits after sending. |
| 6 | Planned | Consolidate collection saving, recipient lookup and assignment across all callers. | 2, 5 | One handler per method and path. Verify direct and group sends, revoked links, overlapping selections, retries, deliberate reissue and rollback on a failed write. No false success. |
| 7 | Planned | Match server permissions with desktop and mobile menus. Resolve missing views and invalid denial redirects. | 3, 5 | Test permitted and denied page, form and JSON requests by role. Every affected link renders or has an agreed replacement. No denial causes a server error. |
| 8 | Planned | Repair training administration. | 3 | Create, edit and reopen a series with its context intact. Generation accepts the submitted field. Publication round-trips the intended time across two time zones. |
| 9 | Planned | Repair student submissions, grading and human review. | 3, 8, 12 | Preserve answers and attachments across a failed grade. Reject invalid scores. Test review requests, administrator responses and student visibility. |
| 10 | Planned | Repair exported collections. | 2 | Compare representative material in Markdown, HTML, print and draft print. Resolve placeholders and verify formulas, diagrams, images and filenames. |

### Step 6 decision — sending to a class

A teacher selects three students. One has since left the class. Today the two handlers can give
different results for the same request. See the [assignment boundary](contracts/collections.md).

- **Recommended for small classes:** check all recipients and save all assignments in one transaction.
  If a student is unavailable, keep the collection and selection. Explain what to correct.
  One invalid recipient delays delivery to everyone. The teacher knows exactly who received work.
- **Alternative for large classes:** send to valid recipients immediately. Show the outcome per recipient.
  This saves teacher time but requires retrying just the failures and handling partially complete groups.
- Decide whether a new group member receives past work. Existing group records refer to groups.
  Do not convert them to individual sends without establishing equivalent access.
- Recommend reusing the saved version on send. Preserve the version a student received when the
  teacher edits again. This costs storage and needs version links. A live link is simpler but changes
  work already in progress. Test deliberate updates separately from repeated network submissions.

### Step 7 decision — releasing teaching tools

A teacher can follow a shared link to a page that the menu hides. A tester can see different menus on
a phone and a laptop. The [access inventory](contracts/access.md) identifies the affected features.

- **Open all tools to teachers** for immediate use. This exposes unfinished authoring flows and expands support needs.
- **Restrict all experimental tools** to testers and administrators. This is simpler but may remove access to existing work.
- **Recommended:** release each tool when its acceptance tests pass. Start with normal teacher access
  to chat and assignment. Initially limit the prompt catalog, worksheet and quiz builders, and boards
  to testers and administrators. Preserve the ability to read owned and assigned materials.
  Check for affected owners before narrowing access. Retain board-specific permissions.
  This costs more policy tests. It permits independent release without confusing role and display mode.

## 4. AI behavior, privacy and evaluation

| ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 11 | Planned | Implement [configuration](contracts/configuration.md) with Pydantic, `config/app.yaml` and `config/models/venice.yaml`. | 4, 5 | A catalog edit changes the choices in chat. Startup rejects unsupported combinations. Tests cover saved model IDs, missing credentials and valid zero settings. |
| 12 | Planned | Establish the [evaluation baseline](contracts/evaluation.md) in `evals/datasets/`, `evals/runner.py` and `evals/README.md`. | 2, 4 | A fixed synthetic dataset runs through the current workflow. Record scores, known failures and settings. Separate controlled tests from authorized live measurements. |
| 13 | Planned | Move Venice requests into `app/adapters/venice.py`. | 11, 12 | Compare captured synthetic requests, tool calls, output, usage and errors with the original path. Test each supported capability and provider selection with a fake second adapter. |
| 14 | Planned | Extract `app/services/chat.py`. Keep Flask parsing and responses in routes. | 2, 13 | Drive the service without a Flask request context. Repeat the browser scenario and compare success responses and stored results. |
| 15 | Planned | Protect input and drafts. Implement [AI failure behavior](contracts/ai.md). | 14 | Inject timeout, invalid tool output, failed image and late completion. Verify the last good revision, input, retry bounds, no duplicate writes and clear user errors. |
| 16 | Planned | Isolate [knowledge retrieval](contracts/retrieval.md). | 12, 14 | Test rule and example selection, mixed requests, filtering, empty results and failed embeddings. Verify no unrequested method switch. |
| 17 | Planned | Limit context and operational logs per [data handling](contracts/data-handling.md). | 5, 11 | Check outgoing requests, browser and server logs, log views and evaluation records with sentinel personal data. No prohibited fields escape. |
| 18 | Planned | Apply the same provider and failure rules to other AI callers. | 9, 13, 15, 17 | Separate tests exercise parsing, training creation and grading through the new interfaces. Compare evaluation results before changing defaults. |

Use synthetic inputs throughout development. Complete 17 and 21 before testing with real student information.
Provider changes also require the applicable evaluation evidence. A second paid provider is optional.

## 5. Persistence, files and runtime

| ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 19 | Planned | Introduce explicit PostgreSQL migrations in `migrations/`. Evaluate Alembic with explicit SQL. | 1, 4 | Compare a fresh migrated database with the existing initializer on a disposable database. Test a representative upgrade and a failed upgrade. Report unexpected schema differences. |
| 19A | Conditional | Import historical records only if requested. | 19 and selected sources | Work on copies. Account for records, files, missing owners and conflicting IDs. Compare counts, relationships and sample results. Rerunning the import makes no duplicates. |
| 20 | Planned | Remove schema writes from application startup. | 19 | Two workers can start with ordinary application permissions. A schema mismatch gives a clear error. Test the separate migration command before startup. |
| 21 | Planned | Introduce protected image references and private storage. | 5, 17, 19 | Verify owner, recipient, stranger and expired access for chat, submissions, print and export. Verify old references on fixtures. Keep originals. |
| 22 | Planned | Consolidate the [educational renderer](contracts/rendering.md). | 2, 10 | Compare common fixtures across editor, student pages and print. Replace dynamic expression evaluation. Reject unsafe input. Check existing diagrams and geometry. |
| 23 | Planned | Upgrade Python and affected dependencies in small changes. | 4 | Compare the locked baseline and candidate with the same database, browser and numerical tests. Check wheels, clean build and hosting runtime before switching. |

Step 19A does not block development or a fresh database. If an external source becomes relevant,
establish what it contains before changing it. Keep it separate from automated tests.

## 6. Deployment decision

| ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 24 | Conditional | Select and verify a hosted pilot if one is needed. | 6–11, 13–18, 20–23 and a pilot request | Compare measured cost, latency, request timeouts, region and operations. Verify login, assignment, private storage, deploy, schema check and rollback in an isolated environment. |

**Recommendation today:** run locally. A paid host adds little to the first acceptance test.

| Option for a pilot | Benefit | Cost or limitation |
| --- | --- | --- |
| Render with Supabase | Reuse existing deployment and storage integration. Managed infrastructure. | Two services to configure. Check region latency, startup delays, paid capacity and storage cost. |
| Managed container with PostgreSQL | More control over the runtime and portability. | Requires image builds, a registry and release procedures. |
| Self-managed server | Flexible resource allocation. | Someone must maintain patches, monitoring, recovery and availability. |

Start the comparison with Render and Supabase. Use expected concurrent classes, model calls, image volume,
monthly budget and measured high-percentile latency. Confirm any external API consumers and retention
needs before changing the public interface. Set an application deadline within worker and proxy limits.
If the deadline is routinely insufficient, evaluate 26. Record the chosen commands in the README and
the host requirements in the [deployment contract](contracts/deployment.md).

## 7. Optional replacements

| ID | State | Goal | Trigger and prerequisites | Completion evidence |
| --- | --- | --- | --- | --- |
| 25 | Conditional | Compare indexed retrieval such as pgvector. | 16 and measured search limits | Build a parallel index. Compare relevance, filters, latency and cost. Verify a switch back to the original search. |
| 26 | Conditional | Move long operations to durable jobs. | 15 and measured timeout or concurrency problems | Test progress, cancellation, restarts, bounded retries and one final write. Keep synchronous clients working during transition. |
| 27 | Conditional | Compare a second provider such as OpenRouter. | 11–17 and approved trial | Configure supported workflows without route edits. Verify actual routing, quality, cost, privacy and rollback to the original catalog. |
| 28 | Conditional | Trial FastAPI or a TypeScript UI on one workflow. | 2, 14 and a concrete client or interaction need | Run both implementations against the same contract tests. Compare sessions, errors, exports and browser behavior. Keep the existing entry point until accepted. |
| 29 | Conditional | Decide the future of collaborative boards. | 7 and product priority | Test drawing, erasure, reconnection, sharing and persistence on two devices. Preserve existing boards if the feature stays restricted. |

## 8. Review and handoff

For each delivery, link the owning contract and evidence to the reviewed diff. Update the state here.
Keep implementation rationale in developer notes. Keep the user decision with the relevant contract.
The plan alone does not authorize installations, external writes, migrations or releases.

## 9. Setup inventory

- [Root instructions](../AGENTS.md), [principles](../DEV_PHILOSOPHY.md) and [notes](../DEV_NOTES.md).
  [Directory instructions and the skills index](README.md#2-agent-entry-points) identify the local owners.
- [Root README](../README.md) for commands, [design](design.md) for product intent,
  [architecture](architecture/overview.md) for current structure and [contracts](contracts/README.md) for behavior.
  Retire duplicate root and folder readmes after transferring useful information.
- [Git exclusions](../.gitignore), [Cursor exclusions](../.cursorignore) and [editor settings](../.editorconfig).
  Keep dependency installation, lint hooks and CI changes with their respective delivery steps.
- Keep existing data, runtime resources and historical work. No changes to application code or infrastructure.
