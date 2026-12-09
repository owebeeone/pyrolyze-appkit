"""Direct Mode integration tests for pyrolyze-appkit (isolated subprocesses)."""

from __future__ import annotations

import os
import subprocess
import sys
import textwrap

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="AppKit backend is macOS-only")


def _run_direct(script: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    proc = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Direct Mode AppKit subprocess failed (rc={proc.returncode})\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )


def test_appkit_direct_mode_contract_with_stub_cocoa() -> None:
    """Exercise real _AppKitEngine, AppKitRoot, and mount_root without requiring PyObjC."""
    _run_direct(
        """
        import sys
        import types

        # Install minimal Cocoa stubs before importing pyrolyze_appkit.native_host.
        appkit = types.ModuleType("AppKit")
        foundation = types.ModuleType("Foundation")
        pyobjctools = types.ModuleType("PyObjCTools")
        apphelper = types.ModuleType("PyObjCTools.AppHelper")

        appkit.NSWindowStyleMaskTitled = 1
        appkit.NSWindowStyleMaskResizable = 2
        appkit.NSWindowStyleMaskClosable = 4
        appkit.NSWindowStyleMaskMiniaturizable = 8
        appkit.NSBackingStoreBuffered = 2
        appkit.NSUserInterfaceLayoutOrientationHorizontal = 0
        appkit.NSUserInterfaceLayoutOrientationVertical = 1
        appkit.NSButtonTypeMomentaryPushIn = 7
        appkit.NSButtonTypeSwitch = 3
        appkit.NSControlStateValueOff = 0
        appkit.NSControlStateValueOn = 1
        appkit.NSViewWidthSizable = 2
        appkit.NSViewHeightSizable = 16

        class _NSObject:
            @classmethod
            def alloc(cls):
                return cls()
            def init(self):
                return self

        class _NSView(_NSObject):
            def __init__(self, frame=((0, 0), (100, 30))):
                self._frame = frame
                self._superview = None
                self._autoresizing = 0
                self._hidden = False
                self._alpha = 1.0
                self._tooltip = ""
            def frame(self): return self._frame
            def superview(self): return self._superview
            def setAutoresizingMask_(self, mask): self._autoresizing = mask
            def setHidden_(self, v): self._hidden = bool(v)
            def setAlphaValue_(self, v): self._alpha = float(v)
            def setToolTip_(self, v): self._tooltip = v
            def removeFromSuperview(self):
                parent = self._superview
                if parent is not None and isinstance(parent, _NSStackView):
                    if self in parent._arranged:
                        parent._arranged.remove(self)
                self._superview = None

        class _NSStackView(_NSView):
            def __init__(self, frame=((0, 0), (100, 30))):
                super().__init__(frame=frame)
                self._orientation = 0
                self._arranged = []
                self._spacing = 0.0
            def setOrientation_(self, o): self._orientation = o
            def orientation(self): return self._orientation
            def setSpacing_(self, s): self._spacing = float(s)
            def arrangedSubviews(self): return list(self._arranged)
            def addArrangedSubview_(self, v):
                if v not in self._arranged:
                    self._arranged.append(v)
                v._superview = self
            def insertArrangedSubview_atIndex_(self, v, idx):
                if v in self._arranged:
                    self._arranged.remove(v)
                self._arranged.insert(idx, v)
                v._superview = self
            def removeArrangedSubview_(self, v):
                if v in self._arranged:
                    self._arranged.remove(v)
                v._superview = None

        class _NSButton(_NSView):
            def __init__(self, frame=((0, 0), (100, 30))):
                super().__init__(frame=frame)
                self._title = ""
                self._state = 0
                self._enabled = True
                self._target = None
                self._action = None
            def setButtonType_(self, t): self._btype = t
            def setAllowsMixedState_(self, v): self._mixed = v
            def setTitle_(self, t): self._title = t
            def title(self): return self._title
            def setState_(self, s): self._state = s
            def state(self): return self._state
            def setEnabled_(self, e): self._enabled = bool(e)
            def setTarget_(self, t): self._target = t
            def target(self): return self._target
            def setAction_(self, a): self._action = a
            def action(self): return self._action
            def performClick_(self, _sender):
                if self._target is not None:
                    self._target.activate_(self)

        class _NSTextField(_NSView):
            def __init__(self, frame=((0, 0), (100, 30))):
                super().__init__(frame=frame)
                self._string = ""
                self._editable = False
                self._enabled = True
                self._delegate = None
                self._placeholder = ""
            def setEditable_(self, e): self._editable = bool(e)
            def isEditable(self): return self._editable
            def setSelectable_(self, v): self._selectable = v
            def setBezeled_(self, v): self._bezeled = v
            def setDrawsBackground_(self, v): self._draws_bg = v
            def setUsesSingleLineMode_(self, v): self._single_line = v
            def setStringValue_(self, s): self._string = str(s)
            def stringValue(self): return self._string
            def setPlaceholderString_(self, s): self._placeholder = s
            def setEnabled_(self, e): self._enabled = bool(e)
            def setDelegate_(self, d): self._delegate = d
            def delegate(self): return self._delegate
            def currentEditor(self): return None

        class _NSWindow(_NSObject):
            def __init__(self, **kwargs):
                self._content_view = None
                self._title = ""
                self._closed = False
                self._shown = False
            def setReleasedWhenClosed_(self, v): pass
            def setTitle_(self, t): self._title = t
            def setContentView_(self, v): self._content_view = v
            def contentView(self): return self._content_view
            def makeKeyAndOrderFront_(self, _): self._shown = True
            def orderOut_(self, _): self._shown = False
            def close(self): self._closed = True

        class _NSApplication:
            @classmethod
            def sharedApplication(cls): return cls()

        appkit.NSApplication = _NSApplication
        appkit.NSWindow = _NSWindow
        appkit.NSView = _NSView
        appkit.NSStackView = _NSStackView
        appkit.NSButton = _NSButton
        appkit.NSTextField = _NSTextField
        foundation.NSObject = _NSObject
        apphelper.callAfter = lambda fn: fn()
        pyobjctools.AppHelper = apphelper

        sys.modules["AppKit"] = appkit
        sys.modules["Foundation"] = foundation
        sys.modules["PyObjCTools"] = pyobjctools
        sys.modules["PyObjCTools.AppHelper"] = apphelper

        from pyrolyze.compiler import load_transformed_namespace
        from pyrolyze.runtime import DirectRenderContext
        from pyrolyze_appkit.native_host import mount_root

        SOURCE = '''
        #@pyrolyze
        from pyrolyze.api import pyrolyze, use_state
        from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

        @pyrolyze
        def locked_controls():
            Ak.toggle(title="Flag", checked=False)
            Ak.text(value="app-text")

        @pyrolyze
        def app(ctrl):
            count, set_count = use_state(0)
            swapped, set_swapped = use_state(False)
            ctrl["set_swapped"] = set_swapped
            if swapped:
                Ak.label(value=f"Swapped:{count}")
            else:
                with Ak.column():
                    Ak.label(value=f"Count:{count}")
                    Ak.button(title="Inc", on_click=lambda: set_count(lambda c: c + 1))
                    locked_controls()
        '''

        ns = load_transformed_namespace(
            SOURCE,
            module_name="tests.appkit_direct_stub",
            filename="/virtual/tests/appkit_direct_stub.py",
        )
        ctrl = {}
        root = mount_root(ns["app"], ctrl, post=lambda cb: cb(), title="Direct AppKit")
        try:
            assert isinstance(root.context, DirectRenderContext)
            col = root.view
            assert isinstance(col, _NSStackView)
            assert col.orientation() == appkit.NSUserInterfaceLayoutOrientationVertical
            label, btn, toggle, text = col.arrangedSubviews()
            assert label.stringValue() == "Count:0"
            assert toggle.state() == appkit.NSControlStateValueOff
            assert text.stringValue() == "app-text"

            # Simulate native user edits on skipped child's controlled toggle & text,
            # then click Inc to re-render parent (skipping locked_controls): both restore!
            toggle.setState_(appkit.NSControlStateValueOn)
            text.setStringValue_("user-edit")
            btn.performClick_(None)

            assert root.view is col
            assert col.arrangedSubviews() == [label, btn, toggle, text]
            assert label.stringValue() == "Count:1"
            assert toggle.state() == appkit.NSControlStateValueOff
            assert text.stringValue() == "app-text"

            # Replace root view kind (column -> label) via on_root_replaced.
            ctrl["set_swapped"](True)
            assert isinstance(root.view, _NSTextField)
            assert root.view is root.host.window.contentView()
            assert root.view.stringValue() == "Swapped:1"
        finally:
            root.close()

        assert root.closed
        assert root.host.node is None
        assert root.host.engine.objects == {}
        assert root.host.engine.connections == {}
        assert root.host.window._closed
        """
    )


def test_appkit_direct_mode_live_cocoa() -> None:
    pytest.importorskip("AppKit")
    _run_direct(
        """
        from pyrolyze.compiler import load_transformed_namespace
        from pyrolyze.runtime import DirectRenderContext
        from pyrolyze_appkit.native_host import mount_root

        SOURCE = '''
        #@pyrolyze
        from pyrolyze.api import pyrolyze, use_state
        from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

        @pyrolyze
        def counter_app():
            count, set_count = use_state(0)
            with Ak.column():
                Ak.label(value=f"Count:{count}")
                Ak.button(title="Inc", on_click=lambda: set_count(lambda c: c + 1))
        '''

        ns = load_transformed_namespace(
            SOURCE,
            module_name="tests.appkit_direct_live",
            filename="/virtual/tests/appkit_direct_live.py",
        )
        root = mount_root(ns["counter_app"], post=lambda cb: cb(), title="Live Direct AppKit")
        try:
            assert isinstance(root.context, DirectRenderContext)
            col = root.view
            label, btn = col.arrangedSubviews()
            assert label.stringValue() == "Count:0"
            btn.performClick_(None)
            assert root.view is col
            assert list(col.arrangedSubviews()) == [label, btn]
            assert label.stringValue() == "Count:1"
        finally:
            root.close()
        assert root.closed
        assert root.host.node is None
        assert root.host.engine.objects == {}
        """
    )
