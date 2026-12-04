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
