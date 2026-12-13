# Pyrolyze AppKit

Native macOS AppKit backend for Pyrolyze, implemented through [PyObjC].

Install the stable backend on macOS with Python 3.12 or later.

```sh
python -m pip install pyrolyze-appkit
```

Import the package as `pyrolyze_appkit`. The native host renders Pyrolyze
components using AppKit controls. It supports retained controls, stack
layouts, text editing, callbacks and window lifecycles. The catalog covers
a subset of AppKit. Importing the package alone leaves Cocoa unloaded.

Use Pyrolyze's `Window` to declare a main window and `mount(child_windows)`
for an owned inspector. A `WindowRoot` can group multiple independent
windows. For a state-driven close, handle `on_close_requested` by clearing
the state that renders the window. Native UI work runs on the main thread.

## Development

Build artifacts with `uv build`. Tests use `python -m pytest -q` in an environment
with pytest installed. The source-layout pytest configuration enables local
package imports without importing native frameworks.

The backend requires a compatible Pyrolyze 0.1 release starting at 0.1.4.
You can use the published distribution or a compatible local checkout.

See the [developer documentation] for the native backend design and the
[split candidate evidence] for the original packaging checks.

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

Run the compiler-authored form with core Pyrolyze and this backend
installed. Click the button to update its retained label.

```sh
python examples/run_native_form.py
```

`pyrolyze_appkit.generated_library.AppKitUiLibrary` is the native author API.
`pyrolyze_appkit.native_host.NativeAppKitHost` reconciles one committed view
root on the main thread. Applications that already own an AppKit event loop
can create the host, call `reconcile` and `show`, and keep their existing loop.
Native methods require macOS and Cocoa bindings.

[PyObjC]: https://pyobjc.readthedocs.io/en/latest/
[split candidate evidence]: https://github.com/owebeeone/pyrolyze-appkit/blob/main/dev-docs/AppKitSplitCandidate.md
[developer documentation]: https://github.com/owebeeone/pyrolyze-appkit/blob/main/dev-docs/AppKitNativeBackendPlan.md
