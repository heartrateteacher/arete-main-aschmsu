# Educational content and export

## 1. Material formats

Preserve Russian text, Markdown, HTML task cards, inline and display LaTeX, SVG and JSON diagrams.
[Shared JavaScript](../../static/scripts.js) and page scripts use marked, MathJax and JSXGraph.
Collections use `.task-card` for tasks and `data-jsxgraph` for diagram data. Training responses
can attach images to tasks. Preserve task order, associations and labels.

Keep «Редактор» and preview consistent. Check line breaks, escaping, numbers, formulas,
overlapping diagrams and print page breaks. Render dates from typed values.
Use approved image references from [data handling](data-handling.md).

## 2. Print and export

| Action | Interface |
| --- | --- |
| Print an unsaved draft | `POST /chat/<id>/print` with the current title and content |
| Print saved work | `GET /my/collections/<id>/print` using the [print layout](../../templates/print_collection.html) |
| Export | `GET /my/collections/<id>/export/md` or `GET /my/collections/<id>/export/html` |

The [HTML exporter](../../app/routes/collections.py) contains a raw string with unresolved
placeholders. Verify actual downloaded files, Unicode filenames and math rendering. Check remote
script availability before claiming offline support.

## 3. Required checks

Use shared examples in chat, preview, saved work, the student view and print.
Test malformed attributes and disallowed executable content. Current graph code evaluates
expressions dynamically. Replace it with a restricted math parser after recording supported
expressions. Retain the original material if a diagram cannot be rendered safely.

## 4. External diagrams

[Shared JavaScript](../../static/scripts.js) builds an image request to
`latex2image.swiftlatex.com` with the encoded TikZ document in the `content` query parameter.
Loading the image can transmit the full source. Encoding does not conceal it.
The same file contains a CodeCogs URL builder in `renderTikZBlocks`. Its use is unconfirmed.
Trace callers and inventory the formats in use before choosing local rendering or an approved
external service.
Follow the [browser isolation rules](data-handling.md#5-local-gallery-and-browser-requests).
Test with a synthetic diagram and an intercepted image response. Verify that no request leaves
the browser test environment. Require approval before sending real material outside the app.
