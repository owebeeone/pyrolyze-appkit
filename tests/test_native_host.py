"""Exercise public host and generated author API against real Cocoa."""

from pathlib import Path
import sys

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="native AppKit")


def test_compiled_form_is_retained_and_clicks_use_latest_handler():
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze.runtime import RenderContext, dirtyof
    from pyrolyze_appkit.native_host import NativeAppKitHost

    source = Path("examples/native_form_source.py").read_text()
    form = load_transformed_namespace(source, module_name="appkit_native_form")["form"]._pyrolyze_meta._func
    host = NativeAppKitHost(post=lambda callback: callback())
    ctx = RenderContext()
    clicks = []
    try:
        form(ctx, dirtyof(value=True, click=True), "first", clicks.append)
        host.reconcile(ctx.committed_ui())
        root = host.window.contentView()
        button, label = root.arrangedSubviews()
        button.performClick_(None)
        assert label.stringValue() == "first"

        form(ctx, dirtyof(value=True, click=True), "second", clicks.append)
        host.reconcile(ctx.committed_ui())
        assert host.window.contentView() is root
        assert list(root.arrangedSubviews()) == [button, label]
        assert label.stringValue() == "second"
        button.performClick_(None)
        assert clicks == ["first", "second"]
    finally:
        host.close()


def test_native_callback_ingress_reports_payload_failures():
    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    errors = []
    host = NativeAppKitHost(post=lambda callback: callback(), report_error=errors.append)
    try:
        host.reconcile([UIElement("toggle", {"on_toggle": lambda _value: None})])
        target = host.window.contentView().target()
        target.activate_(None)
        assert len(errors) == 1
        assert isinstance(errors[0], AttributeError)
    finally:
        host.close()


def test_lifecycle_handlers_see_applied_widgets_and_run_before_disposal():
    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    calls = []

    def mounted(native):
        calls.append(("mount", native, native.title(), native.target() is not None, native.superview()))

    def column_mounted(native):
        calls.append(("column", native, list(native.arrangedSubviews())))

    def unmounted(native):
        calls.append(("unmount", native, native.superview(), id(native) in host.engine.objects,
                      native.target() is not None))

    def latest_unmounted(native):
        calls.append(("latest", native))
        unmounted(native)

    def tree(*buttons):
        return [UIElement("column", {"on_mount": column_mounted}, children=buttons)]

    def button(title, on_unmount):
        return UIElement("button", {"title": title, "on_click": lambda: None, "on_mount": mounted,
                                    "on_unmount": on_unmount}, slot_id="button")

    host = NativeAppKitHost(post=lambda callback: callback())
    try:
        host.reconcile(tree(button("first", unmounted)))
        column = host.window.contentView()
        native, = column.arrangedSubviews()
        assert calls == [
            ("mount", native, "first", True, None),
            ("column", column, [native]),
        ]

        calls.clear()
        host.reconcile(tree(button("second", latest_unmounted)))
        assert calls == []
        assert native.title() == "second"

        host.reconcile(tree())
        assert calls == [("latest", native), ("unmount", native, column, True, True)]
        assert id(native) not in host.engine.objects
        assert native.superview() is None
    finally:
        host.close()


def test_frame_remount_unmounts_old_button_before_mounting_its_placed_replacement():
    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    calls = []

    def tree(frame):
        return [UIElement("column", {}, children=(
            UIElement("button", {"frame": frame, "title": "only",
                                 "on_mount": lambda native: calls.append(("mount", native, native.superview())),
                                 "on_unmount": lambda native: calls.append(("unmount", native, native.superview()))},
                      slot_id="button"),
        ))]

    host = NativeAppKitHost(post=lambda callback: callback())
    try:
        host.reconcile(tree(((0, 0), (100, 30))))
        column = host.window.contentView()
        old, = column.arrangedSubviews()
        calls.clear()

        host.reconcile(tree(((0, 0), (120, 30))))
        new, = column.arrangedSubviews()
        assert new is not old
        assert calls == [("unmount", old, column), ("mount", new, column)]
        assert old.superview() is None
    finally:
        host.close()


def test_host_teardown_unmounts_the_mounted_tree_parent_first_before_disposal():
    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    calls = []

    def recorder(name):
        def unmounted(native):
            attached = native.superview() is not None or native is host.window.contentView()
            calls.append((name, attached, id(native) in host.engine.objects))
        return unmounted

    def tree():
        return [UIElement("column", {"on_unmount": recorder("column")}, children=(
            UIElement("button", {"title": "a", "on_unmount": recorder("a")}, slot_id="a"),
            UIElement("button", {"title": "b", "on_unmount": recorder("b")}, slot_id="b"),
        ))]

    host = NativeAppKitHost(post=lambda callback: callback())
    host.reconcile(tree())
    host.boundary.run(lambda: host._publish([], allow_empty=True))
    assert calls == [("column", True, True), ("a", True, True), ("b", True, True)]
    assert host.engine.objects == {}

    calls.clear()
    host.reconcile(tree())
    host.close()
    assert calls == [("column", True, True), ("a", True, True), ("b", True, True)]
    assert host.engine.objects == {}


def test_engine_unmount_keeps_the_core_contract_and_disposes_the_subtree():
    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    calls = []
    host = NativeAppKitHost(post=lambda callback: callback())
    try:
        host.reconcile([UIElement("column", {"on_unmount": lambda native: calls.append(
            ("column", id(native) in host.engine.objects))}, children=(
            UIElement("button", {"title": "a", "on_unmount": lambda native: calls.append(
                ("a", id(native) in host.engine.objects))}, slot_id="a"),
        ))])
        node, host.node = host.node, None
        host.boundary.run(lambda: host.engine.unmount(node))
        assert calls == [("column", True), ("a", True)]
        assert host.engine.objects == {}
    finally:
        host.close()
    assert calls == [("column", True), ("a", True)]


def test_raising_lifecycle_handler_leaves_the_committed_tree_mounted():
    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    calls = []

    def fail(native):
        raise ValueError("handler bug")

    def button(title, **lifecycle):
        return UIElement("button", {"title": title, **lifecycle}, slot_id=title)

    def tree(*buttons):
        return [UIElement("column", {}, children=buttons)]

    host = NativeAppKitHost(post=lambda callback: callback())
    try:
        with pytest.raises(ValueError, match="handler bug"):
            host.reconcile(tree(button("a", on_mount=fail,
                                       on_unmount=lambda native: calls.append(("unmount a", native)))))
        column = host.window.contentView()
        a, = column.arrangedSubviews()
        assert host.node is not None and host.node.mountable is column
        assert host.accepted is not None

        with pytest.raises(ValueError, match="handler bug"):
            host.reconcile(tree(button("a", on_unmount=lambda native: calls.append(("unmount a", native))),
                                button("b", on_mount=fail)))
        assert host.window.contentView() is column
        assert column.arrangedSubviews()[0] is a
        assert len(column.arrangedSubviews()) == 2
        assert calls == []
    finally:
        host.close()
    assert calls == [("unmount a", a)]
