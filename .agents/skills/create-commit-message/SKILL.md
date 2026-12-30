---
name: create-commit-message
description: Draft a Git commit message or create the commit when the user asks.
---

# Create a commit message

Use the repository's commit format when it has one. Otherwise, write
`type: brief action`. Start the subject after the colon with a lowercase
imperative verb. Leave off the final period.

Write one message for the whole change.

- Use one short body bullet per distinct change. Put important changes first.
- Start each bullet with a capital imperative verb. Leave off the period.
- Group related files and omit details already in the subject.
- List a generated file only when it has significance of its own.

## Draft or commit

Ask if the intent to commit is unclear. Create a commit only on explicit
authorization. Get separate authorization before pushing. If unrelated edits
are present, exclude them and tell the user.

## 1. Read the change

Run these read-only checks in parallel when practical:

- `git status --short --branch`
- `git diff --cached`
- `git diff`

Describe the staged changes. If nothing is staged, describe the intended
unstaged changes and say so.

## 2. Secrets

Check paths and diff text before drafting or staging. Look for:

- Local environment and credential files
- Private keys, key stores, and certificate stores
- Actual access keys, passwords, tokens, or connection strings with credentials

Treat examples with clear placeholders as templates.

If you find a possible secret, pause and report the path and reason without
its value. Ask the user to confirm safety or remove it. Exclude it from staging
and commits until the concern is resolved.

## 3. Type

Choose one type for the main change:

- `feature` for a new capability
- `fix` for a bug fix
- `chore` for maintenance, tooling, or configuration
- `docs` for documentation
- `refactor` for changes that preserve behavior
- `test` for tests
- `style` for formatting
- `performance` for speed or resource use
- `build` for builds or dependencies
- `cicd` for CI and deployment automation

## 4. Show the draft

Show the complete message in a code block. Continue only if the user
authorized the commit.

## 5. Create the commit

1. Stage intended paths by name. Check the staged diff and resolve unrelated
   staged changes before committing.
2. Keep Git settings intact and hooks enabled. Skip an empty commit. Create a
   new commit unless the user authorized an amend.
3. Use a message file or quoted here-document to preserve line breaks and
   literal characters. If a hook fails, fix the problem within scope, stage
   the fix, and retry.
4. Run `git status` after the commit.
