# Jinja and page instructions

Read the [root instructions](../AGENTS.md) and [rendering contract](../specs/contracts/rendering.md).
These rules also cover inline JavaScript.

- Trace the route, context, controls and resulting request together. Check the
  HTTP status and the expected payload before showing success.
- Keep shared navigation in [base.html](base.html). Check both menu variants
  and direct access against the [access contract](../specs/contracts/access.md).
- Preserve Russian labels, keyboard access, focus and small-screen layouts.
  Keep the mode switch usable on a phone. Give each status one visible owner.
- Keep user edits on failure. Check normal, empty, loading, failure and retry
  states in the browser. Confirm what the next page or user can see.
- Escape plain text. Review each place that inserts formatted content.
  Check preview, student view and print with the same representative input.
- For shared styles or scripts, see the [browser notes](../DEV_NOTES.md#browser-assets).
