"""L2.2: stack records and apply steps 1 to 4 for ``row`` and ``column``.

Each scenario drives a real compiled component and reads the live AppKit
values: axis hugging and compression on the child, custom spacing and
visibility priority on the stack. Transactional scenarios run in this
process; Direct ones run the same scenario in a subprocess with
``PYROLYZE_RUNTIME_MODE=direct``.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="native AppKit")


SOURCE = '''
#@pyrolyze
from pyrolyze.api import keyed, mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    stack_kind, items = state
    if stack_kind == "row":
        with Ak.row():
            for name, values in keyed(items, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**values)):
                    Ak.label(value=name)
    else:
        with Ak.column():
            for name, values in keyed(items, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**values)):
                    Ak.label(value=name)
'''

# Parameter -> (first value, changed value).
_VALUES = {
    "hugging": (700, 20.5),
    "compression": (900, 100),
    "spacing_after": (12.5, 0),
    "visibility": (900, 500),
}


def _axis(stack):
    # NSUserInterfaceLayoutOrientation and NSLayoutConstraintOrientation share
    # their values: 0 horizontal, 1 vertical.
    return stack.orientation()


def _read(stack, view, param, axis=None):
    axis = _axis(stack) if axis is None else axis
    if param == "hugging":
        return view.contentHuggingPriorityForOrientation_(axis)
    if param == "compression":
        return view.contentCompressionResistancePriorityForOrientation_(axis)
    if param == "spacing_after":
        return stack.customSpacingAfterView_(view)
    return stack.visibilityPriorityForView_(view)


def _write(stack, view, param, value):
    if param == "hugging":
        view.setContentHuggingPriority_forOrientation_(value, _axis(stack))
    elif param == "compression":
        view.setContentCompressionResistancePriority_forOrientation_(value, _axis(stack))
    else:
        raise AssertionError(param)


def _close(actual, expected):
    return math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6)


def _mount(path_name, ctrl):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(
        SOURCE,
        module_name=f"tests.layout_mounts_stack_values_{path_name}",
        filename=f"layout_mounts_stack_values_{path_name}.py",
    )
    errors = []
    root = mount_root(namespace["app"], ctrl, post=lambda callback: callback(), report_error=errors.append)
    return root, errors


def _check_mode(root, direct):
    from pyrolyze.runtime import DirectRenderContext, RenderContext

    assert isinstance(root.context, DirectRenderContext if direct else RenderContext)


def _views_by_name(stack):
    return {view.stringValue(): view for view in stack.arrangedSubviews()}


def run_parameter_lifecycle(param: str, stack_kind: str, direct: bool) -> None:
    """Apply, change, unset (restore) and remove for one parameter."""
    first, changed = _VALUES[param]
    ctrl = {"initial": (stack_kind, (("a", {}), ("b", {}), ("c", {})))}
    root, errors = _mount(f"{param}_{stack_kind}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        layouts = engine.stack_layouts
        stack = root.view
        views = _views_by_name(stack)
        a, b, c = views["a"], views["b"], views["c"]
        other_axis = 1 - _axis(stack)

        # A child value the application set before the backend managed it: the
        # backend must record it and restore it, not AppKit's default.
        if param in ("hugging", "compression"):
            _write(stack, b, param, 333)
            original = 333.0
        elif param == "spacing_after":
            original = _read(stack, b, param)
            assert original > 1e37  # NSStackViewSpacingUseDefault
        else:
            original = _read(stack, b, param)
            assert original == 1000.0  # MustHold
        siblings = {view: _read(stack, view, param) for view in (a, c)}
        cross = _read(stack, b, param, other_axis) if param in ("hugging", "compression") else None
        assert layouts.child_record(b) is None

        def render(b_values, names=("a", "b", "c")):
            values = {"a": {}, "b": b_values, "c": {}}
            ctrl["set"]((stack_kind, tuple((name, values[name]) for name in names)))
            assert errors == []
            assert list(stack.arrangedSubviews()) == [views[name] for name in names]

        def check_unmanaged_siblings():
            for view, value in siblings.items():
                assert _close(_read(stack, view, param), value)
                assert layouts.child_record(view) is None
            if cross is not None:
                # Only the stack's axis is managed.
                assert _close(_read(stack, b, param, other_axis), cross)

        # Applied.
        render({param: first})
        assert _close(_read(stack, b, param), first)
        record = layouts.child_record(b)
        assert record is not None and record.view is b
        assert record.applied == {param: float(first)}
        if param in ("hugging", "compression"):
            assert getattr(record, f"original_{param}") == original
        check_unmanaged_siblings()

        # Changed: the same record, the original kept.
        render({param: changed})
        assert _close(_read(stack, b, param), changed)
        assert layouts.child_record(b) is record
        assert record.applied == {param: float(changed)}
        if param in ("hugging", "compression"):
            assert getattr(record, f"original_{param}") == original
        check_unmanaged_siblings()

        # Set back to None while the child stays: the original is restored.
        render({param: None})
        assert _close(_read(stack, b, param), original)
        assert layouts.child_record(b) is None
        check_unmanaged_siblings()

        # Managed again, then the child removed: its record is dropped.
        render({param: first})
        assert _close(_read(stack, b, param), first)
        assert layouts.child_record(b) is not None
        render({}, names=("a", "c"))
        assert b.superview() is None
        assert layouts.child_record(b) is None
        record = layouts.stack_record(stack)
        assert record is None or record.children == {}
        check_unmanaged_siblings()
    finally:
        root.close()
    assert errors == []
    # Host teardown clears every record.
    assert len(engine.stack_layouts) == 0


def run_late_arrival_removal(direct: bool) -> None:
    """Parameters that arrive after the app changed the native values, then leave.

    Hugging and compression restore the value recorded on arrival (the app's).
    Spacing and visibility have no recorded original: removal restores AppKit's
    defaults, overwriting the app's values (design: Records).
    """
    ctrl = {"initial": ("row", (("a", {}), ("b", {})))}
    root, errors = _mount("late_arrival", ctrl)
    try:
        _check_mode(root, direct)
        layouts = root.host.engine.stack_layouts
        stack = root.view
        a = _views_by_name(stack)["a"]
        a.setContentHuggingPriority_forOrientation_(300.0, _axis(stack))
        a.setContentCompressionResistancePriority_forOrientation_(600.0, _axis(stack))
        stack.setCustomSpacing_afterView_(20.0, a)
        stack.setVisibilityPriority_forView_(600.0, a)

        managed = {"hugging": 100.0, "compression": 900.0, "spacing_after": 10.0, "visibility": 900.0}
        ctrl["set"](("row", (("a", managed), ("b", {}))))
        assert errors == []
        assert all(_close(_read(stack, a, param), value) for param, value in managed.items())

        ctrl["set"](("row", (("a", {}), ("b", {}))))
        assert errors == []
        assert _close(_read(stack, a, "hugging"), 300.0)
        assert _close(_read(stack, a, "compression"), 600.0)
        assert _read(stack, a, "spacing_after") > 1e37  # NSStackViewSpacingUseDefault, not the app's 20
        assert _close(_read(stack, a, "visibility"), 1000.0)  # MustHold, not the app's 600
        assert layouts.child_record(a) is None
    finally:
        root.close()
    assert errors == []


# Child -> (spacing_after, visibility).
_REORDER_VALUES = {"a": (4.0, 900.0), "b": (8.0, 800.0), "c": (16.0, 700.0)}


def run_keyed_reorder(stack_kind: str, direct: bool) -> None:
    """[A, B, C] to [B, C, A] and back, both values held on every child."""
    def items(order):
        return tuple(
            (name, {"spacing_after": _REORDER_VALUES[name][0], "visibility": _REORDER_VALUES[name][1]})
            for name in order
        )

    ctrl = {"initial": (stack_kind, items("abc"))}
    root, errors = _mount(f"reorder_{stack_kind}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        stack = root.view
        views = _views_by_name(stack)

        def check(order):
            assert list(stack.arrangedSubviews()) == [views[name] for name in order]
            for name in order:
                spacing, visibility = _REORDER_VALUES[name]
                view = views[name]
                assert _close(stack.customSpacingAfterView_(view), spacing), (order, name)
                assert _close(stack.visibilityPriorityForView_(view), visibility), (order, name)
                record = engine.stack_layouts.child_record(view)
                assert record is not None and record.view is view
                assert record.applied == {"spacing_after": spacing, "visibility": visibility}

        check("abc")
        for order in ("bca", "abc", "bca", "abc"):
            ctrl["set"]((stack_kind, items(order)))
            assert errors == []
            check(order)
    finally:
        root.close()
    assert errors == []
    assert len(engine.stack_layouts) == 0


def run_disposal(stack_kind: str, direct: bool) -> None:
    """A replaced stack's records are dropped; teardown clears the rest even after a failure."""
    values = {"spacing_after": 6.0, "hugging": 600}
    items = tuple((name, values) for name in "abc")
    ctrl = {"initial": (stack_kind, items)}
    root, errors = _mount(f"disposal_{stack_kind}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        layouts = engine.stack_layouts
        stack = root.view
        old_views = list(stack.arrangedSubviews())
        assert layouts.stack_record(stack) is not None
        assert all(layouts.child_record(view) is not None for view in old_views)

        # The other stack kind replaces the root stack and its children, so
        # dispose(native) runs for each of them.
        other = "column" if stack_kind == "row" else "row"
        ctrl["set"]((other, items))
        assert errors == []
        replacement = root.view
        assert replacement is not stack
        assert layouts.stack_record(stack) is None
        assert all(layouts.child_record(view) is None for view in old_views)
        new_views = list(replacement.arrangedSubviews())
        assert len(layouts) == 1 + len(new_views)
        for view in new_views:
            assert layouts.child_record(view).applied == {"spacing_after": 6.0, "hugging": 600.0}
            assert _close(view.contentHuggingPriorityForOrientation_(_axis(replacement)), 600)

        # The stack's disposal fails before it drops its record: dispose_all
        # still clears every record.
        dispose = engine.dispose
        failing = replacement

        def fail_once(native):
            if native is failing:
                raise RuntimeError("dispose failed")
            dispose(native)

        engine.dispose = fail_once
    finally:
        root.close()
    assert any("dispose failed" in repr(error) for error in errors), errors
    assert len(engine.stack_layouts) == 0


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_stack_values as scenarios
        scenarios.{call}
    """
    proc = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Direct Mode subprocess failed (rc={proc.returncode})\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )


@pytest.mark.parametrize("stack_kind", ["row", "column"])
@pytest.mark.parametrize("param", list(_VALUES))
def test_transactional_parameter_applied_changed_restored_and_dropped(param, stack_kind):
    run_parameter_lifecycle(param, stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
@pytest.mark.parametrize("param", list(_VALUES))
def test_direct_parameter_applied_changed_restored_and_dropped(param, stack_kind):
    _run_direct(f"run_parameter_lifecycle({param!r}, {stack_kind!r}, direct=True)")


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_transactional_keyed_reorder_keeps_spacing_and_visibility(stack_kind):
    run_keyed_reorder(stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_keyed_reorder_keeps_spacing_and_visibility(stack_kind):
    _run_direct(f"run_keyed_reorder({stack_kind!r}, direct=True)")


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_transactional_disposal_drops_records(stack_kind):
    run_disposal(stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_disposal_drops_records(stack_kind):
    _run_direct(f"run_disposal({stack_kind!r}, direct=True)")


def test_transactional_late_arrival_removal_restores():
    run_late_arrival_removal(direct=False)


def test_direct_late_arrival_removal_restores():
    _run_direct("run_late_arrival_removal(direct=True)")
