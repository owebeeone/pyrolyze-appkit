"""Run the Grip demonstration using the current experimental AppKit backend."""

import argparse
from pathlib import Path
import sys
import weakref
from Foundation import NSBundle, NSProcessInfo

import pyrolyze  # Install the compiler hook before importing authored modules.
from pyrolyze.runtime import dirtyof
from grip_pyrolyze import use_grip
from grip_pyrolyze_demo.demo_runtime import DemoRuntime
from pyrolyze_appkit._native_proof import AppKit, AppHelper, NativeProof, NSObject

APPLICATION_NAME = 'AppKit Grip Demo'


class _WindowDelegate(NSObject):
    def quitDemo_(self, sender):
        host = self.owner()
        if host is not None:
            host.close()

    def windowWillClose_(self, notification):
        host = self.owner()
        if host is not None:
            host.close()


class GripAppKitDemo(NativeProof):
    def __init__(self, *, post=None, mock=False, runtime=None):
        source = Path(__file__).with_name('grip_appkit_ui.py').read_text()
        super().__init__(source=source, post=post, content_rect=((0, 0), (1240, 760)),
                         title='Grip + Pyrolyze - AppKit')
        self.runtime = runtime or DemoRuntime()
        self._stopped = False
        self._owns_event_loop = False
        self.boundary._report_error = lambda error: print(f'AppKit update error: {error}', file=sys.stderr)
        if mock:
            self.runtime.set_weather_provider('mock')
        self._window_delegate = _WindowDelegate.alloc().init()
        self._window_delegate.owner = weakref.ref(self)
        self.window.setDelegate_(self._window_delegate)
        self.poster = self.boundary.flush_poster()

        def post_flush(flush):
            def flush_and_publish():
                flush()
                self.publish_committed()
                self._layout_root()
            return self.poster(flush_and_publish)

        self.context.set_flush_poster(post_flush)
        self.boundary.run(self._mount)

    def read(self, grip, context):
        return self.boundary.wrap_store(use_grip(grip, context))

    def _mount(self):
        def render_root():
            self.form(self.context, dirtyof(), self.runtime, self.read, self.close)
        self.context.mount(render_root)
        self.publish_committed()
        self._layout_root()

    def _layout_root(self):
        root = self.node.mountable
        if root.subviews():
            content = root.subviews()[0]
            content.setFrame_(root.bounds())
            content.setAutoresizingMask_(AppKit.NSViewWidthSizable | AppKit.NSViewHeightSizable)
            content.setEdgeInsets_((24, 24, 24, 24))
            content.setAlignment_(AppKit.NSLayoutAttributeLeading if content.orientation() == AppKit.NSUserInterfaceLayoutOrientationVertical else AppKit.NSLayoutAttributeTop)
        self.window.contentView().layoutSubtreeIfNeeded()

    def start(self):
        self.window.center()
        self.window.makeKeyAndOrderFront_(None)
        app = AppKit.NSApplication.sharedApplication()
        menu = AppKit.NSMenu.alloc().initWithTitle_(APPLICATION_NAME)
        application_item = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(APPLICATION_NAME, None, '')
        application_menu = AppKit.NSMenu.alloc().initWithTitle_(APPLICATION_NAME)
        quit_item = AppKit.NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(f'Quit {APPLICATION_NAME}', 'quitDemo:', 'q')
        quit_item.setTarget_(self._window_delegate)
        application_menu.addItem_(quit_item)
        application_item.setSubmenu_(application_menu)
        menu.addItem_(application_item)
        app.setMainMenu_(menu)
        app.setActivationPolicy_(AppKit.NSApplicationActivationPolicyRegular)
        app.activateIgnoringOtherApps_(True)
        owner = weakref.ref(self)

        def tick():
            host = owner()
            if host is None or host._stopped:
                return
            def update():
                host.runtime.tick_clock(1)
                host.runtime.tick_weather(1)
            host.boundary.submit(update)
            AppHelper.callLater(1, tick)
        AppHelper.callLater(1, tick)

    def close(self):
        self._stopped = True
        super().close()

    def _dispose_host(self):
        # Retirement runs under the teardown guard, not in a cancelled queue item.
        for cleanup in (self.context.close_app_contexts, self.runtime.grok.close):
            try:
                cleanup()
            except Exception as error:
                self.boundary._report(error)
        super()._dispose_host()
        if self._owns_event_loop:
            AppHelper.stopEventLoop()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mock', action='store_true', help='Start with deterministic offline weather')
    args = parser.parse_args()
    # Set standalone identity before creating NSApplication or background workers.
    NSProcessInfo.processInfo().setProcessName_(APPLICATION_NAME)
    info = NSBundle.mainBundle().infoDictionary()
    if info is not None:
        info['CFBundleName'] = APPLICATION_NAME
        info['CFBundleDisplayName'] = APPLICATION_NAME
    host = GripAppKitDemo(mock=args.mock)
    host._owns_event_loop = True
    host.start()
    try:
        AppHelper.runEventLoop()
    finally:
        host.close()


if __name__ == '__main__':
    main()
