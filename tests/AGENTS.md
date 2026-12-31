# Test instructions

- Use synthetic fixtures, a disposable PostgreSQL database and controlled
  external services. Check database isolation before importing the app.
  Never load deployment credentials or change the tracked databases.
- For a browser workflow, drive the real route, service and persistence
  path. Substitute the external transport. Check saved state as each actor.
  Cover denied access from a second account.
- See the [first scenario](../specs/contracts/collections.md#2-first-acceptance-scenario)
  and [evaluation contract](../specs/contracts/evaluation.md). Keep live
  quality measurements separate from deterministic tests.

- Follow the [test principles](../DEV_PHILOSOPHY.md#tests). Justify each
  test with a requirement or regression risk. Cover success, boundaries, and
  required errors.
- Mirror source packages in the test layout. Replace the service dependency
  for API tests. Test workflow decisions and fail-fast behavior at the service
  boundary.
- Use fixtures for setup, cleanup, and mutable state. Use constants for shared
  immutable inputs and helpers for case variations. Use the test runner to
  create temporary files and directories.
- Use named cases for several inputs that exercise the same behavior. Scope
  settings fixtures to one test. Control settings paths and environment values,
  and restore shared state, caches, clocks, and test doubles after each test.
- Match exact wording in prompts, tool or schema descriptions, and model
  instructions only when it is contractual. Measure coverage for the
  application package and exclude manual scripts.

## Gallery and browser isolation

Apply the [isolation rules](../specs/contracts/data-handling.md#5-local-gallery-and-browser-requests)
before the first gallery operation or page load. A fake AI provider alone does not isolate a browser.
