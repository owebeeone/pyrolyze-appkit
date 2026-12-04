# Pyrolyze AppKit

Native macOS AppKit backend for Pyrolyze, implemented through PyObjC.

Status: local split candidate with a public native host and compiled form.
The backend consumes Pyrolyze's existing UI descriptors, mountable engine,
lifecycle completion, and grouped native-library loading interfaces. Broad
catalog coverage and public release remain pending. See the [split candidate evidence](dev-docs/AppKitSplitCandidate.md).

The intended distribution is `pyrolyze-appkit`, with Python import package
`pyrolyze_appkit`. This repository owns AppKit adapters, native host, generated
definitions, examples, tests, and macOS-specific dependencies. Core Pyrolyze
must not depend on this backend or import AppKit during ordinary startup.

The native prototype covers retained controls, ordered child placement, text
editing, callbacks, and disposal. The Grip demo has live acceptance for counter,
calculator, weather provider switching, location edits, Close, Minimize, Exit,
and Command-Q. This is demo acceptance, not complete backend acceptance.

The design draft is in [developer documentation](dev-docs/AppKitNativeBackendPlan.md).

## Development

Build artifacts with `uv build`. Tests use `python -m pytest -q` in an environment
with pytest installed. The source-layout pytest configuration enables local
package imports without importing native frameworks.

Runtime dependency resolution requires access to the matching core Pyrolyze
distribution or a locally installed core checkout. This scaffold does not
assume that core Pyrolyze has been published to a public package index.

## Grip Demo

With this package, core Pyrolyze, Grip-Pyrolyze, Grip-Py-Demo, and its HTTP
dependencies installed in the workspace environment, run:

```sh
python examples/grip_appkit_demo.py --mock
```

Omit `--mock` to start with Meteo. Location selection currently uses text entry,
not a dropdown. The standalone runner installs an AppKit Grip Demo menu; Quit
and Command-Q use the same guarded cleanup as Exit and window-close.

## Standalone form

Run the compiler-authored form with an installed candidate core and this
backend wheel. Click the button to update its retained label.

```sh
python examples/run_native_form.py
```

`pyrolyze_appkit.generated_library.AppKitUiLibrary` is the native author API.
`pyrolyze_appkit.native_host.NativeAppKitHost` reconciles one committed view
root on the main thread. Applications that already own an AppKit event loop
can create the host, call `reconcile` and `show`, and keep their existing loop.
Native methods require macOS and Cocoa bindings.

The local split wheels use `0.0.0+backends.split`. This version and the exact
core pin identify a local candidate pair. Select publication versions and
test their compatibility as part of the release gate.
