"""Run the standalone AppKit form against an installed Pyrolyze backend."""

from pathlib import Path

from AppKit import NSApplication, NSApplicationActivationPolicyRegular
from Foundation import NSObject
from PyObjCTools import AppHelper

from pyrolyze.compiler import load_transformed_namespace
from pyrolyze.runtime import RenderContext, dirtyof
from pyrolyze_appkit.native_host import NativeAppKitHost


class WindowDelegate(NSObject):
    def windowWillClose_(self, _notification):
        AppHelper.stopEventLoop()


def main() -> None:
    source = Path(__file__).with_name("native_form_source.py").read_text(encoding="utf-8")
    form = load_transformed_namespace(source, module_name="appkit_native_form")["form"]._pyrolyze_meta._func
    host = NativeAppKitHost(title="Pyrolyze AppKit")
    context = RenderContext()
    count = 0

    def paint() -> None:
        form(context, dirtyof(value=True, click=True), str(count), clicked)
        host.reconcile(context.committed_ui())

    def clicked(_value: str) -> None:
        nonlocal count
        count += 1
        AppHelper.callAfter(paint)

    app = NSApplication.sharedApplication()
    if app.isRunning():
        raise RuntimeError("use NativeAppKitHost directly when joining an existing AppKit event loop")
    app.setActivationPolicy_(NSApplicationActivationPolicyRegular)
    delegate = WindowDelegate.alloc().init()
    host.window.setDelegate_(delegate)
    paint()
    host.show()
    app.activateIgnoringOtherApps_(True)
    try:
        AppHelper.runEventLoop()
    finally:
        host.window.setDelegate_(None)
        host.close()
        context.close_app_contexts()


if __name__ == "__main__":
    main()
