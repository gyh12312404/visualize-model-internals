# Offline web contract

## Required behavior

- Produce one self-contained `index.html` with inline CSS, JavaScript, and JSON payload.
- Make no `fetch`, XHR, WebSocket, CDN, font, analytics, or telemetry requests.
- Support light, dark, and system themes.
- Use semantic headings, labels, native controls, and `aria-live` for changing sample details.
- Hide sections not declared in capabilities.
- Present the Archify global structure first when available, then material readiness, results, one sample/case trace, layers/steps/iterations, optional alignment, validation, and provenance.
- Display evidence state beside every section.
- Preserve long names with wrapping rather than clipping.

## Visual checks

Inspect at 1024px, 736px, and 360px. Verify both light and dark themes, the sandboxed Archify iframe, keyboard controls, chart marks, step slider, sample selection, no horizontal page overflow, and no console errors.

## Quantitative views

- Draw experiment means from individual seed rows.
- Show uncertainty when at least two seeds exist.
- Label the metric and units.
- Distinguish reproduced and reference values by both line style and text.
- Never use color as the only encoding.
