# Visualization bundle contract

## Layout

```text
bundle/
  manifest.json
  architecture.json
  experiments.json          # optional
  samples/<id>/trace.json   # optional
  tensors/<id>.npz          # optional
  assets/                   # optional local images and Archify HTML
```

Read `bundle-schema.json`, `trace-schema.json`, and `experiments-schema.json` for field definitions.

## Invariants

- Store only relative POSIX-style paths in a manifest.
- Reject `..`, absolute paths, drive-qualified paths, or symlink escapes.
- Hash files with lowercase SHA-256.
- Keep raw tensors in NPZ and compact display data in trace JSON.
- Record shape and dtype beside every tensor reference.
- Keep experiment rows long-form; aggregate during rendering.
- Omit unsupported sections through `capabilities`; do not create empty placeholder data.
- Use `schema_version: 1` for all v1 files.

## Project scope

`project.kind` may describe a neural model, classical algorithm, iterative solver, search process, data pipeline, or hybrid system. `project.framework` is free text; PyTorch is not required for rendering an existing bundle.

## Capability names

Use: `architecture`, `architecture_diagram`, `experiments`, `samples`, `stages`, `layers`, `iterations`, `decisions`, `attention`, `vectors`, `text`, `adapter`, `alignment`, `faithfulness`, `provenance`.

When an Archify diagram is available, add `architecture_diagram.path`, `format: archify-html`, and its evidence state. The website embeds it in a sandboxed iframe and keeps `architecture.json` as the compact evidence fallback.

## Evidence coverage

Manifest coverage reports counts for `measured`, `derived`, `schematic`, and `unavailable`. Validation recomputes coverage from architecture nodes, experiment rows, trace stages, visualizations, and limitations.
