"""Native AppKit acceptance for declarative application and child windows."""

import os
import subprocess
import sys
import textwrap

import pytest


@pytest.mark.parametrize("mode", ["transactional", "direct"])
def test_managed_windows_and_close_requests(mode: str) -> None:
    pytest.importorskip("AppKit")
    script = """
        from Foundation import NSDate, NSRunLoop
        from pyrolyze.compiler import load_transformed_namespace
        from pyrolyze_appkit.native_host import mount_root

        source = '''
        #@pyrolyze
        from pyrolyze.api import mount, pyrolyze, use_state
        from pyrolyze.windows import Window, WindowRoot, child_windows
        from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK

        @pyrolyze
        def app(events, controls):
            editing, set_editing = use_state(True)
            confirming, set_confirming = use_state(False)
            center, set_center = use_state(True)
            title, set_title = use_state("Document")
            min_width, set_min_width = use_state(350)
            controls.update(set_center=set_center, set_title=set_title, set_min_width=set_min_width)

            def request_close():
                events.append("requested")
                set_confirming(True)

            with WindowRoot():
                if editing:
                    with Window(
                        title, width=410, height=230, min_width=min_width, min_height=200,
                        center=center, on_close_requested=request_close,
                    ):
                        AK.paragraph(value="Edits")
                        with mount(child_windows):
                            Window("Inspector")
                            if confirming:
                                with Window("Confirm", on_close_requested=lambda: set_confirming(False)):
                                    AK.button(title="Discard", on_click=lambda: set_editing(False))
                Window("Peer")

        @pyrolyze
        def standalone(events):
            with Window("Standalone", on_close_requested=lambda: events.append("standalone")):
                AK.paragraph(value="Content")
        '''
        import textwrap

        namespace = load_transformed_namespace(textwrap.dedent(source), module_name="appkit_windows")
        events = []
        controls = {}
        root = mount_root(namespace["app"], events, controls)

        def drain():
            NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.02))
            assert not root.host.boundary.errors, root.host.boundary.errors

        try:
            document, peer = root.windows
            assert root.host.window is document
            assert root.view is document.contentView()
            content = document.contentRectForFrameRect_(document.frame())
            assert (content.size.width, content.size.height) == (410, 230), content
            assert tuple(document.contentMinSize()) == (350, 200)
            assert document.parentWindow() is None and peer.parentWindow() is None
            assert not document.isVisible() and not peer.isVisible()

            root.show()
            (inspector,) = document.childWindows()
            assert inspector.parentWindow() is document
            assert document.isVisible() and inspector.isVisible() and peer.isVisible()
            origin = document.frame().origin
            document.center()
            assert document.frame().origin == origin
            document.setFrameOrigin_((origin.x - 40, origin.y - 60))
            moved = document.frame().origin
            controls["set_title"]("Edited Document")
            drain()
            assert document.frame().origin == moved
            controls["set_center"](False)
            drain()
            assert document.frame().origin == moved
            controls["set_center"](True)
            drain()
            assert document.frame().origin == origin
            controls["set_min_width"](490)
            drain()
            assert tuple(document.contentMinSize()) == (490, 200)
            assert tuple(document.contentRectForFrameRect_(document.frame()).size) == (490, 230)
            controls["set_min_width"](0)
            drain()
            assert tuple(document.contentMinSize()) == (0, 200)

            document.performClose_(None)
            assert document.isVisible() and events == []
            drain()
            assert events == ["requested"]
            assert root.windows == (document, peer)
            assert list(document.childWindows())[0] is inspector
            confirmation = next(window for window in document.childWindows() if window.title() == "Confirm")
            assert confirmation.isVisible()

            confirmation.performClose_(None)
            drain()
            assert document.isVisible() and not confirmation.isVisible()
            assert list(document.childWindows()) == [inspector]

            peer.performClose_(None)
            assert not peer.isVisible() and document.isVisible()
            assert events == ["requested"]

            document.performClose_(None)
            drain()
            confirmation = next(window for window in document.childWindows() if window.title() == "Confirm")
            confirmation.contentView().performClick_(None)
            drain()
            assert events == ["requested", "requested"]
            assert root.windows == (peer,)
            assert not any(window.isVisible() for window in (document, inspector, confirmation, peer))
        finally:
            root.close()

        assert root.windows == ()
        assert not root.host.engine.objects

        standalone = mount_root(namespace["standalone"], events)
        try:
            (window,) = standalone.windows
            assert standalone.view is window.contentView()
            assert not window.isVisible()
            standalone.show()
            assert window.isVisible()
            window.performClose_(None)
            assert window.isVisible()
        finally:
            standalone.close()
        drain()
        assert not window.isVisible()
        assert events == ["requested", "requested"]
    """
    env = {**os.environ, "PYROLYZE_RUNTIME_MODE": mode}
    result = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
