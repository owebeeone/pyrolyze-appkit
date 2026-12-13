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

## Motion

Use a core checkout that includes `pyrolyze.motion`. Motion is opt-in.
For example, inside a transformed component, give each child a stable key.

```python
from pyrolyze.api import keyed, pyrolyze
from pyrolyze.motion import ButtonMotion, Curve, LayoutMotion
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


@pyrolyze
def tiles(names):
    with AK.grid(columns=3, spacing=8., motion=LayoutMotion(Curve.SPRING)):
        for name in keyed(names, key=lambda value: value):
            AK.button(title=name, motion=ButtonMotion())
```

Rows, columns and grids take their targets from native AppKit layout.
Grid children fill rows in declaration order, with two columns by default.
Stack-specific size and placement parameters stay specific to rows and columns.
Removed controls leave immediately. Retained controls move and resize in
place. Animated grid changes can end native field editing when cells detach.

All generated views accept a layer `background` in #RRGGBB or #RRGGBBAA
and `motion=BackgroundMotion()`. Use `None` to clear the colour. Opaque
native drawing can cover the layer. Buttons, toggles and switches support
pointer and keyboard feedback. AppKit retains its own focus rings and actions.

To animate Magic Tabs and layouts throughout an application, pass a store
configuration function to `mount_root(..., configure_store=configure)`.

```python
from pyrolyze.motion import MOTION_POLICY, MotionPolicy, BackgroundMotion


def configure(store):
    store.provide(MOTION_POLICY, MotionPolicy(
        layout=LayoutMotion(duration_ms=180), button=ButtonMotion(),
        background=BackgroundMotion(),
    ))
```

Omit `motion` to inherit the nearest policy, or specify `Motion.DEFAULT`
or `Motion.OFF`. Use `app_context_override[MOTION_POLICY](policy)` for a
subtree. macOS Reduce Motion or `Mode.REDUCED` settles geometry immediately.
`Mode.INSTANT` also settles colour and button effects. Magic Tabs requires
transactional authored mounts. Its segmented control supplies the destination
accessibility rectangles. The painted header and pointer targets share
intermediate bounds. Ordinary segmented controls retain native behaviour.

## Development

Build artifacts with `uv build`. Tests use `python -m pytest -q` in an environment
with pytest installed. The source-layout pytest configuration enables local
package imports without importing native frameworks.

This branch needs a Pyrolyze build with the motion API. Older 0.1.4
builds without that module are incompatible.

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
