# AGENTS

This repository owns the optional AppKit backend, not core Pyrolyze semantics.
Follow the owning GWZ workspace instructions and read `dev-docs/README.md`
before implementation.

- Use a `src/pyrolyze_appkit` package layout and pure-Python Hatchling builds.
- Do not add Rust, Objective-C source, native build hooks, or cibuildwheel.
- Keep ordinary package imports independent of AppKit and `NSApplication`.
- Native runtime entry points must validate macOS and optional dependencies.
- Reuse existing Pyrolyze descriptors, mount engine, and lazy-loading interfaces.
- Keep author callables, registration metadata, and runtime helpers separate.
- Use red/green/refactor; prefer canonical generated fixtures for end-to-end
  success behavior and narrow tests for mechanics and failures.
- Do not change shared lifecycle or compiler semantics without consultation.
- Keep committed paths relative to this repository; never embed local paths.
