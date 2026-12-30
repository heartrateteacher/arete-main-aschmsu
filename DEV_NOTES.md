# Developer notes

## Startup

Creating the application can change a database. Even importing the entry point
constructs the app. Check the [startup path](specs/architecture/overview.md#1-runtime)
and the destination before any smoke test. Use static inspection when isolation
is unavailable. A failed initialization can leave the cause hidden behind an
earlier database error.

Local PostgreSQL can require explicit SSL settings. The current URL builder
appends a question mark even if another query parameter exists. Check the final
connection options without printing credentials. See [configuration](specs/contracts/configuration.md).

## Legacy material

- The original Russian project descriptions and folder inventories are available
  at Git revision `a26a047`. Consult them for history. Use the
  [knowledge map](specs/README.md) for maintained instructions.
- [Historical work](misc/) includes old prompts, example tasks and previous
  implementation instructions. Verify any example against current code before
  reuse. Treat these files as reference material.
- PostgreSQL returns date and time objects. Format these values explicitly.
  The original training UI assumed UTC when it read timestamps. Check a
  timezone round trip before changing the stored interpretation.
- Earlier whiteboard trials reported delayed strokes, eraser changes that
  failed to reach the other client and false touches during pen input.
  Curve smoothing caused jumps on redraw. Reproduce these reports on two
  devices before choosing a replacement for polling.
