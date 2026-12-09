"""L2.5: a remounted stack child's hugging arrives after its ``on_mount``.

A create-only prop change (``frame``) replaces a child's native object. Its
``on_mount`` may set the view's hugging; both runtime modes must record that
value as the original, apply the effective value, and restore the handler's
value when the parameter is removed. Transactional scenarios run in this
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
from pyrolyze.api import mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    stack_kind, frame, values = state
    if stack_kind == "row":
        with Ak.row():
            with mount(Ak.mounts.views(**values)):
                Ak.label(value="a", frame=frame, on_mount=ctrl["on_mount"])
            Ak.label(value="b")
    else:
        with Ak.column():
            with mount(Ak.mounts.views(**values)):
                Ak.label(value="a", frame=frame, on_mount=ctrl["on_mount"])
            Ak.label(value="b")

@pyrolyze
def nested(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    frame, values = state
    with Ak.column():
        with mount(Ak.mounts.views(**values)):
            with Ak.row(frame=frame, on_mount=ctrl["row_mount"]):
                with mount(Ak.mounts.views(**values)):
                    Ak.label(value="inner", frame=frame, on_mount=ctrl["inner_mount"])
                Ak.label(value="sibling")
        Ak.label(value="outer sibling")
'''

_FRAMES = (((0, 0), (100, 20)), ((0, 0), (120, 24)))


def _axis(stack_kind):
    # NSUserInterfaceLayoutOrientation and NSLayoutConstraintOrientation share
    # their values: 0 horizontal, 1 vertical.
    return 0 if stack_kind == "row" else 1


def _close(actual, expected):
    return math.isclose(actual, expected, rel_tol=1e-6, abs_tol=1e-6)


def _mount(component, path_name, ctrl):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(
        SOURCE,
        module_name=f"tests.layout_mounts_remount_{path_name}",
        filename=f"layout_mounts_remount_{path_name}.py",
    )
    errors = []
    root = mount_root(namespace[component], ctrl, post=lambda callback: callback(), report_error=errors.append)
    return root, errors


def _check_mode(root, direct):
    from pyrolyze.runtime import DirectRenderContext, RenderContext

    assert isinstance(root.context, DirectRenderContext if direct else RenderContext)


def _child(stack, value):
    views = [view for view in stack.arrangedSubviews() if view.stringValue() == value]
    assert len(views) == 1, list(stack.arrangedSubviews())
    return views[0]


def _hugging(view, axis):
    return view.contentHuggingPriorityForOrientation_(axis)


def run_on_mount_value(stack_kind: str, handler_value: float, values: dict, direct: bool) -> None:
    """``on_mount`` sets ``handler_value``; ``values`` are the child's parameters.

    After the first mount and after a forced remount the effective value is
    live; after the parameters are removed, the handler's value is back.
    """
    axis = _axis(stack_kind)
    effective = float(values.get("hugging", 1.0))
    mounted = []

    def on_mount(view):
        view.setContentHuggingPriority_forOrientation_(handler_value, axis)
        mounted.append(view)

    ctrl = {"initial": (stack_kind, _FRAMES[0], values), "on_mount": on_mount}
    root, errors = _mount("app", f"{stack_kind}_{int(handler_value)}_{len(values)}", ctrl)
    try:
        _check_mode(root, direct)
        layouts = root.host.engine.stack_layouts
        stack = root.view

        def check_applied(view):
            assert _close(_hugging(view, axis), effective), _hugging(view, axis)
            record = layouts.child_record(view)
            assert record is not None and record.view is view
            assert record.applied["hugging"] == effective
            assert _close(record.original_hugging, handler_value), record.original_hugging

        first = _child(stack, "a")
        assert mounted == [first]
        check_applied(first)

        # A create-only prop change replaces the native label.
        ctrl["set"]((stack_kind, _FRAMES[1], values))
        assert errors == []
        second = _child(stack, "a")
        assert second is not first
        assert mounted == [first, second]
        assert layouts.child_record(first) is None
        check_applied(second)

        # The parameters removed: the handler's value is restored.
        ctrl["set"]((stack_kind, _FRAMES[1], {}))
        assert errors == []
        assert _child(stack, "a") is second
        assert _close(_hugging(second, axis), handler_value), _hugging(second, axis)
        assert layouts.child_record(second) is None
    finally:
        root.close()
    assert errors == []
    assert len(root.host.engine.stack_layouts) == 0


_ROW_HANDLER = 400.0
_INNER_HANDLER = 300.0


def run_nested_remount(direct: bool) -> None:
    """A weighted row and its weighted child remounted in one render.

    In Direct Mode the child's remount nests inside the row's ``after_swap``.
    Each view's ``on_mount`` sets a distinctive hugging on its stack axis; the
    inner remount must not clear the row's mark, so both handler values are
    recorded as originals and come back when the stretch is removed.
    """
    row_mounted = []
    inner_mounted = []

    def row_mount(view):
        view.setContentHuggingPriority_forOrientation_(_ROW_HANDLER, 1)
        row_mounted.append(view)

    def inner_mount(view):
        view.setContentHuggingPriority_forOrientation_(_INNER_HANDLER, 0)
        inner_mounted.append(view)

    ctrl = {"initial": (_FRAMES[0], {}), "row_mount": row_mount, "inner_mount": inner_mount}
    root, errors = _mount("nested", "nested", ctrl)
    try:
        _check_mode(root, direct)
        layouts = root.host.engine.stack_layouts
        column = root.view
        row = column.arrangedSubviews()[0]
        inner = _child(row, "inner")
        assert row_mounted == [row] and inner_mounted == [inner]
        assert _close(_hugging(row, 1), _ROW_HANDLER)
        assert _close(_hugging(inner, 0), _INNER_HANDLER)

        ctrl["set"]((_FRAMES[0], {"stretch": 1}))
        assert errors == []
        assert column.arrangedSubviews()[0] is row
        assert _close(_hugging(row, 1), 1.0)
        assert _close(_hugging(inner, 0), 1.0)

        # Both frames change in one render: the row and its child are remounted.
        ctrl["set"]((_FRAMES[1], {"stretch": 1}))
        assert errors == []
        new_row = column.arrangedSubviews()[0]
        new_inner = _child(new_row, "inner")
        assert new_row is not row and new_inner is not inner
        # Core may mount the inner label more than once in this render; the
        # live views are the ones whose on_mount ran last.
        assert row_mounted[-1] is new_row and inner_mounted[-1] is new_inner
        assert _close(_hugging(new_row, 1), 1.0), _hugging(new_row, 1)
        assert _close(_hugging(new_inner, 0), 1.0), _hugging(new_inner, 0)
        row_record = layouts.child_record(new_row)
        inner_record = layouts.child_record(new_inner)
        assert row_record is not None and inner_record is not None
        assert _close(row_record.original_hugging, _ROW_HANDLER), row_record.original_hugging
        assert _close(inner_record.original_hugging, _INNER_HANDLER), inner_record.original_hugging

        # The stretch removed: each on_mount value comes back, not 1.
        ctrl["set"]((_FRAMES[1], {}))
        assert errors == []
        assert column.arrangedSubviews()[0] is new_row
        assert _child(new_row, "inner") is new_inner
        assert _close(_hugging(new_row, 1), _ROW_HANDLER), _hugging(new_row, 1)
        assert _close(_hugging(new_inner, 0), _INNER_HANDLER), _hugging(new_inner, 0)
        assert len(layouts) == 0
    finally:
        root.close()
    assert errors == []


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_remount as scenarios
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


# (on_mount hugging, child parameters): a value the backend overrides, and
# handlers that set the value the backend applies.
_CASES = {
    "handler_500_stretch": (500.0, {"stretch": 1}),
    "handler_1_stretch": (1.0, {"stretch": 1}),
    "handler_750_hugging_750": (750.0, {"hugging": 750}),
}


@pytest.mark.parametrize("stack_kind", ["row", "column"])
@pytest.mark.parametrize("case", list(_CASES))
def test_transactional_remount_records_on_mount_hugging(case, stack_kind):
    handler_value, values = _CASES[case]
    run_on_mount_value(stack_kind, handler_value, values, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
@pytest.mark.parametrize("case", list(_CASES))
def test_direct_remount_records_on_mount_hugging(case, stack_kind):
    handler_value, values = _CASES[case]
    _run_direct(f"run_on_mount_value({stack_kind!r}, {handler_value!r}, {values!r}, direct=True)")


def test_direct_nested_remount_restores_on_mount_hugging():
    _run_direct("run_nested_remount(direct=True)")
