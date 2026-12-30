# Browser assets

Use the [root instructions](../AGENTS.md) and [rendering contract](../specs/contracts/rendering.md).

- Check shared script callers in [templates](../templates/) and inline code
  before changing a public function, selector, event or data attribute.
- Keep reusable styles in the shared stylesheet. Extend existing responsive
  rules. Check focus, hover, active and disabled states where applicable.
- Treat model, stored and user content as untrusted. Keep expressions out of
  executable browser code. Check saved examples before changing parsers.
- Follow the [data rules](../specs/contracts/data-handling.md) for diagnostics
  and images. Keep uploads separate from source assets.
- Verify affected pages at phone and desktop sizes. For frequent events,
  check repeated actions and delayed responses. Restore browser state in tests.
