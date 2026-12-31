# Arete modernization roadmap

Arete is an existing, non-live Flask and PostgreSQL tutoring application. This plan prepares
it for agent-led development in small, independently verifiable changes. The first goal is to
protect a teacher's work from chat through editing, saving and assignment to the right student.
Establish a working baseline before changing the stack. Preserve the Russian interface, existing
material and ownership. Make AI providers configurable and protect drafts and student data.

## Section 1. How to deliver one step

**A step is one table row identified by its Step ID.** Sections group related work.
For example, “feature delivery on step 1” selects the uv baseline in
[Section 2](#section-2-foundations-and-acceptance-tests). It excludes step 1A and the browser suite in step 2.

- Read the [project instructions](../AGENTS.md) and follow [feature delivery](../.agents/skills/feature-delivery/SKILL.md).
  Find the exact ID. Read its prerequisites, completion evidence and any matching scope or decision notes.
- Use the [knowledge map](README.md) to check product intent, current behavior and applicable contracts.
  Check the [README](../README.md) for verified commands. Report unmet dependencies before starting.
- Deliver only the requested row. Keep its ID stable. Verify the result and update the status after closeout.
  When a decision is open, confirm it before implementing the affected behavior.

A step in **Planned** state needs work. **Ready for review** means the local checks passed.
Use **Done** after the user accepts the result. **Conditional** means the trigger must occur first.
**Covered by 0** retains the old 1A identifier without creating a separate work item.
The recommendations below are proposals. Confirm changes to user rights, visible behavior and paid services at their step.

### Suggested order

| Phase | Step IDs in recommended order |
| --- | --- |
| Review setup and establish the baseline | 0 → 1 → 2 → 3 → 4 |
| Agree on policies and protect assignments | 5 → 6 → 7 |
| Control schema changes and runtime upgrades | 19 → 20 → 23 |
| Check configuration and provider compatibility offline | 11 → 13 |
| Establish educational quality evidence before changing model behavior | 12 |
| Protect student data and drafts | 17 → 21 → 14 → 15 → 16 |
| Repair training, export and rendering | 8 → 9 → 10 → 22 → 18 |
| Reassess hosting and extensions when needed | 24–29 |

The log redaction part of step 17 can start after step 5. If a change can affect model
output, follow the [evidence requirements](#when-to-use-step-12) before delivering that change.

## Section 2. Foundations and acceptance tests

| Step ID | State | Goal and files | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 0 | Ready for review | Give agents one set of instructions, skills and specifications. See the [adoption record](#section-9-setup-inventory). | Approved scope | One root README. All active links and skill entry points resolve. Ignore rules preserve tracked inputs. Application files and data are unchanged. |
| 1 | Planned | Establish the first local environment with uv. Add `pyproject.toml`, `uv.lock`, `.python-version`, `.env.example` and isolated smoke fixtures. | 0 | A fresh locked sync can start Flask, render login and an authenticated page, and read and write disposable PostgreSQL. Record exact commands and observed defects in their owners. No external credentials or provider requests. |
| 1A | Covered by 0 | Identify committed historical files. See [data handling](contracts/data-handling.md). | Existing checkout | The original database and upload files match the recorded Git revision. No backup service or separate restore task. |
| 2 | Planned | Automate the [first workflow](contracts/collections.md#2-first-acceptance-scenario) in `tests/e2e/test_teacher_chat_assignment.py` with Playwright, PostgreSQL and a controlled model transport. | 1 | The run verifies the saved version, recipient, viewed state and denied access. Count writes. Reproduce duplicate or misleading saves separately from the acceptance expectation. |
| 3 | Planned | Add focused regression cases for the surrounding workflows. | 1 | Cover login and role changes, relationship removal, group membership, lesson charges, quiz submission, training review and foreign collection access. Capture a failing case for each confirmed defect before repair. |
| 4 | Planned | Add repeatable checks in `pyproject.toml` and `.github/workflows/ci.yml`. | 2, 3 | A clean worker uses the same lock as development. pytest, the browser scenario and scoped Ruff checks run with synthetic inputs. Check local documentation links and anchors. Track existing failures explicitly. An unexpected regression fails CI. |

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

### Step 4 documentation checks

Use a standard link checker in CI for maintained Markdown files, including hidden skill files.
[Lychee](https://lychee.cli.rs/guides/cli/) supports offline checks of local paths and heading
anchors. Verify it against a broken file link and a missing heading before enabling it.
Review roadmap IDs, dependencies and sequencing in the PR. Keep AI evaluation separate from
documentation checks.

## Section 3. Business behavior

| Step ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 5 | Planned | Resolve the assignment, tool access and training choices below. Update [access](contracts/access.md), [collections](contracts/collections.md) and [training](contracts/trainings.md). | 2, 3 | Each operation has an owner, permitted callers, error behavior and a tested example. Cover both modes, group membership changes and edits after sending. |
| 6 | Planned | Consolidate collection saving, recipient lookup and assignment across all callers. | 2, 5 | One handler per method and path. Check two recipients after an assignment edit. Verify direct and group sends, revoked links, overlapping selections, retries, deliberate reissue and rollback on a failed write. No false success. |
| 7 | Planned | Match server permissions with desktop and mobile menus. Resolve missing views and invalid denial redirects. | 3, 5 | Test permitted and denied page, form and JSON requests by role. Every affected link renders or has an agreed replacement. No denial causes a server error. |
| 8 | Planned | Repair training administration. | 3 | Open both training editor pages in a browser. Create, edit and reopen a series with its context intact. Generation accepts the submitted field. Publication round-trips the intended time across two time zones. |
| 9 | Planned | Repair student submissions, grading and human review. | 3, 5, 8, 12 | Distinguish retries from resubmissions. Test direct access and subscription changes. Preserve answers and attachments across a failed grade. Reject invalid scores. Test review requests, administrator responses and student visibility. |
| 10 | Planned | Repair exported collections. | 2 | Compare representative material in Markdown, HTML, print and draft print. Resolve placeholders and verify formulas, diagrams, images and filenames. |

### Step 5 decisions for step 6 — sending and editing material

A teacher selects three students. One has since left the class. Both handlers can still accept
a retained profile after the link ends. They differ in collection ownership checks, duplicate
handling and transaction boundaries. See the [assignment boundary](contracts/collections.md).

- **Recommended for small classes:** check all recipients and save all assignments in one transaction.
  If a student is unavailable, keep the collection and selection. Explain what to correct.
  One invalid recipient delays delivery to everyone. The teacher knows exactly who received work.
- **Alternative for large classes:** send to valid recipients immediately. Show the outcome per recipient.
  This saves teacher time but requires retrying just the failures and handling partially complete groups.
- Decide whether a new group member receives past work. Existing group records refer to groups.
  Do not convert them to individual sends without establishing equivalent access.
- Should sending unchanged material reuse the saved collection? Recommend reuse. Distinguish
  deliberate reissue from a repeated network request.

**Who should see an edit made from one student's assignment page?** The
[current editor](contracts/collections.md#4-editing-shared-material) can change the original
collection and the content seen by every recipient. Confirm the intended behavior with the reviewer.

- For individual changes, consider making a separate copy only when the teacher edits that
  student's material. This avoids copying every assignment but separates later corrections.
- For corrections meant for everyone, keep a shared collection. Make the affected audience
  clear before saving. Work already in progress can change.
- Add a version history only if teachers need to recover earlier material or preserve exactly
  what each student received. Confirm how edits to the original should affect existing assignments.

### Step 5 decision for step 7 — releasing teaching tools

A teacher can follow a shared link to a page that the menu hides. A tester can see different menus on
a phone and a laptop. The [access inventory](contracts/access.md) identifies the affected features.

- **Open all tools to teachers** for immediate use. This exposes unfinished authoring flows and expands support needs.
- **Restrict all experimental tools** to testers and administrators. This is simpler but may remove access to existing work.
- **Recommended:** release each tool when its acceptance tests pass. Start with normal teacher access
  to chat and assignment. Initially limit the prompt catalog, worksheet and quiz builders, and boards
  to testers and administrators. Preserve the ability to read owned and assigned materials.
  Check for affected owners before narrowing access. Retain board-specific permissions.
  This costs more policy tests. It permits independent release without confusing role and display mode.

### Step 5 decision — training access and retries

**Does a subscription control access or only the training list?** If it controls access,
former subscribers may lose access to material they used. If it only controls discovery,
a direct link may let a non-subscriber open published work. Confirm who can preview drafts
and scheduled work, read past answers, upload images and submit new answers. Decide each
permission before changing the [training routes](contracts/trainings.md#4-editor-access-and-repeated-submissions).

**What should happen when a student deliberately changes a graded answer?** Replacing the
answer and clearing its grade is simple. Keeping attempts lets teachers review earlier work
but requires more storage and a way to display it. Confirm whether that history is needed.
Distinguish a revised answer, a new attempt and a request to review an unchanged answer.
A retry after a lost response must preserve the existing assessment.

## Section 4. AI behavior, privacy and evaluation

| Step ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 11 | Planned | Implement [configuration](contracts/configuration.md) with Pydantic, `config/app.yaml` and `config/models/venice.yaml`. | 4, 5 | Verify catalog choices, saved IDs, missing credentials and unsupported settings. Compare effective requests before and after the move. Separate changes to runtime values from the configuration move. |
| 12 | Planned | Establish the [evaluation baseline](contracts/evaluation.md) in `evals/datasets/`, `evals/runner.py` and `evals/README.md`. | 2, 4 | A fixed synthetic dataset runs through the current workflow. Record scores, known failures and settings. Separate controlled tests from authorized live measurements. |
| 13 | Planned | Move Venice requests into `app/adapters/venice.py`. | 11 | Compare captured synthetic requests, tool calls, output, usage and errors with the original path. Test each supported capability and provider selection with a fake second adapter. |
| 14 | Planned | Extract `app/services/chat.py`. Keep Flask parsing and responses in routes. | 2, 13 | Drive the service without a Flask request context. Repeat the browser scenario and compare success responses and stored results. |
| 15 | Planned | Protect input and drafts. Implement [AI failure behavior](contracts/ai.md). | 14 | Inject timeout, invalid tool output, failed image and late completion. Verify the last good revision, input, retry bounds, no duplicate writes and clear user errors. |
| 16 | Planned | Isolate [knowledge retrieval](contracts/retrieval.md). | 12, 14 | Test rule and example selection, mixed requests, filtering, empty results and failed embeddings. Verify no unrequested method switch. |
| 17 | Planned | Limit context and operational logs per [data handling](contracts/data-handling.md). | 5 | Test log redaction independently with synthetic personal data. Verify allowed outbound fields separately. Use step 11 only for new settings. Apply the quality requirements below to changed model inputs. |
| 18 | Planned | Apply the same provider and failure rules to other AI callers. | 9, 13, 15, 17 | Separate tests exercise parsing, training creation and grading through the new interfaces. Compare evaluation results before changing defaults. |

### When to use step 12

Use the [evaluation contract](contracts/evaluation.md#1-evidence-levels) to choose the required
evidence for each change. Step 12 supplies the quality baseline. It is not a prerequisite for
moving configuration, extracting an adapter or removing sensitive log fields when the model
request and output handling stay equivalent.

For example, [chat](../app/routes/chat.py) currently sends 0.7 for a stored temperature of zero.
Capture that behavior in step 11. Test that the loader preserves zero. Review the change to
the outgoing value separately. Apply step 12 before changing generation behavior, including
the context sent in step 17. Deliver independent privacy fixes without waiting for a model trial.

Use synthetic inputs throughout development. Complete 17 and 21 before testing with real student information.
A second paid provider is optional.

## Section 5. Persistence, files and runtime

| Step ID | State | Goal | Requires | Completion evidence |
| --- | --- | --- | --- | --- |
| 19 | Planned | Introduce explicit PostgreSQL migrations in `migrations/`. Evaluate Alembic with explicit SQL. | 1, 4 | Compare a fresh migrated database with the existing initializer on a disposable database. Test a representative upgrade and a failed upgrade. Report unexpected schema differences. |
| 19A | Conditional | Import historical records only if requested. | 19 and selected sources | Work on copies. Account for records, files, missing owners and conflicting IDs. Compare counts, relationships and sample results. Rerunning the import makes no duplicates. |
| 20 | Planned | Remove schema writes from application startup. | 19 | Two workers can start with ordinary application permissions. A schema mismatch gives a clear error. Test the separate migration command before startup. |
| 21 | Planned | Introduce protected image references and private storage. | 5, 17, 19 | Verify owner, recipient, stranger and expired access for chat, submissions, print and export. Verify old references on fixtures. Keep originals. |
| 22 | Planned | Consolidate the [educational renderer](contracts/rendering.md). | 2, 10 | Inventory diagram formats and external requests before selecting a renderer. Compare fixtures across editor, student pages and print. Replace dynamic expression evaluation. Reject unsafe input. Check existing diagrams and geometry. |
| 23 | Planned | Upgrade Python and affected dependencies in small changes. | 4 | Compare the locked baseline and candidate with the same database, browser and numerical tests. Check wheels, clean build and hosting runtime before switching. |

Step 19A does not block development or a fresh database. If an external source becomes relevant,
establish what it contains before changing it. Keep it separate from automated tests.

### Onboarding after the main stack changes

After the runtime, dependency, configuration and database changes in steps 4, 11, 20 and 23,
verify the full developer workflow from a clean checkout. Keep a short quick start in the
[root README](../README.md) and link to detailed instructions as needed.

- List prerequisites, supported versions and installation commands.
- Show how to configure local settings, prepare disposable PostgreSQL, apply migrations
  and start the application. Include the local URL and a smoke check.
- Document local lint, unit, integration and browser tests with synthetic data.
  Explain how to diagnose setup failures and reset only the disposable environment.
- Document build inputs, deployment settings, migration order, startup checks and rollback.
  Mark unverified host steps clearly. Verify and update the deployment procedure in step 24
  if a pilot proceeds.

Ask a developer to follow the guide without prior setup knowledge. Correct missing instructions
before closing the stack work. Keep commands current as later deliveries change them.

## Section 6. Deployment decision

| Step ID | State | Goal | Requires | Completion evidence |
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

## Section 7. Optional replacements

| Step ID | State | Goal | Trigger and prerequisites | Completion evidence |
| --- | --- | --- | --- | --- |
| 25 | Conditional | Compare indexed retrieval such as pgvector. | 16 and measured search limits | Build a parallel index. Compare relevance, filters, latency and cost. Verify a switch back to the original search. |
| 26 | Conditional | Move long operations to durable jobs. | 15 and measured timeout or concurrency problems | Test progress, cancellation, restarts, bounded retries and one final write. Keep synchronous clients working during transition. |
| 27 | Conditional | Compare a second provider such as OpenRouter. | 11–17 and approved trial | Configure supported workflows without route edits. Verify actual routing, quality, cost, privacy and rollback to the original catalog. |
| 28 | Conditional | Trial FastAPI or a TypeScript UI on one workflow. | 2, 14 and a concrete client or interaction need | Run both implementations against the same contract tests. Compare sessions, errors, exports and browser behavior. Keep the existing entry point until accepted. |
| 29 | Conditional | Decide the future of collaborative boards. | 7 and product priority | Test drawing, erasure, reconnection, sharing and persistence on two devices. Preserve existing boards if the feature stays restricted. |

## Section 8. Review and handoff

For each delivery, link the owning contract and evidence to the reviewed diff. Update the state here.
Keep implementation rationale in developer notes. Keep the user decision with the relevant contract.
The plan alone does not authorize installations, external writes, migrations or releases.

## Section 9. Setup inventory

- [Root instructions](../AGENTS.md), [principles](../DEV_PHILOSOPHY.md) and [notes](../DEV_NOTES.md).
  [Directory instructions and the skills index](README.md#2-agent-entry-points) identify the local owners.
- [Root README](../README.md) for commands, [design](design.md) for product intent,
  [architecture](architecture/overview.md) for current structure and [contracts](contracts/README.md) for behavior.
  Retire duplicate root and folder readmes after transferring useful information.
- [Git exclusions](../.gitignore), [Cursor exclusions](../.cursorignore) and [editor settings](../.editorconfig).
  Keep dependency installation, lint hooks and CI changes with their respective delivery steps.
- Keep existing data, runtime resources and historical work. Keep application code and infrastructure unchanged. Flask serves static files publicly. Retiring the old static README changes the available documents.
