"""L2.3: size props as backend-owned constraints.

Each scenario drives a real compiled component and reads the live AppKit
constraints and frames. A size prop becomes a required width or height
constraint only while its view is arranged in a ``row`` or ``column``; on the
window root or the child of a plain ``view`` it is recorded and has no effect.
Transactional scenarios run in this process; Direct ones run the same
scenario in a subprocess with ``PYROLYZE_RUNTIME_MODE=direct``.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="native AppKit")


SOURCE = '''
#@pyrolyze
from pyrolyze.api import keyed, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    container, items = state
    if container == "row":
        with Ak.row():
            for name, text, size in keyed(items, key=lambda item: item[0]):
                Ak.label(value=text, **size)
    elif container == "column":
        with Ak.column():
            for name, text, size in keyed(items, key=lambda item: item[0]):
                Ak.label(value=text, **size)
    elif container == "view":
        with Ak.view():
            for name, text, size in keyed(items, key=lambda item: item[0]):
                Ak.label(value=text, **size)
    else:
        for name, text, size in keyed(items, key=lambda item: item[0]):
            Ak.label(value=text, **size)
'''

_PREFIX = "pyrolyze.size."
# NSLayoutRelation and NSLayoutAttribute values.
_GREATER_OR_EQUAL, _LESS_OR_EQUAL = 1, -1
_WIDTH, _HEIGHT = 7, 8
_SHAPE = {
    "min_width": (_WIDTH, _GREATER_OR_EQUAL),
    "max_width": (_WIDTH, _LESS_OR_EQUAL),
    "min_height": (_HEIGHT, _GREATER_OR_EQUAL),
    "max_height": (_HEIGHT, _LESS_OR_EQUAL),
}
# Frames are laid out on the backing scale; tolerate sub-point rounding.
_TOLERANCE = 0.5


def _mount(path_name, ctrl):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(
        SOURCE,
        module_name=f"tests.layout_mounts_size_props_{path_name}",
        filename=f"layout_mounts_size_props_{path_name}.py",
    )
    errors = []
    root = mount_root(namespace["app"], ctrl, post=lambda callback: callback(), report_error=errors.append)
    return root, errors


def _check_mode(root, direct):
    from pyrolyze.runtime import DirectRenderContext, RenderContext

    assert isinstance(root.context, DirectRenderContext if direct else RenderContext)


def _active_size_constraints(view):
    """The active ``pyrolyze.size.*`` constraints on ``view``, by identifier."""
    found = {}
    for constraint in view.constraints():
        identifier = constraint.identifier()
        if identifier is not None and str(identifier).startswith(_PREFIX):
            assert constraint.isActive()
            found[str(identifier)[len(_PREFIX):]] = constraint
    return found


def _views_by_text(stack):
    return {str(view.stringValue()): view for view in stack.arrangedSubviews()}


def _width(view):
    return view.frame().size.width


def _height(view):
    return view.frame().size.height


def _check_constraints(engine, view, values):
    """``view`` has exactly the size constraints ``values`` asks for, all active."""
    record = engine.size_layouts.record(view)
    assert record is not None and record.view is view
    assert record.values == {name: float(value) for name, value in values.items()}
    active = _active_size_constraints(view)
    assert set(active) == set(values)
    for name, value in values.items():
        constraint = active[name]
        attribute, relation = _SHAPE[name]
        assert record.constraints[name] is constraint  # held by reference
        assert constraint.firstItem() is view
        assert constraint.firstAttribute() == attribute
        assert constraint.secondItem() is None
        assert constraint.relation() == relation
        assert constraint.constant() == float(value)
        assert constraint.priority() == 1000.0
    return active


def run_stack_lifecycle(stack_kind: str, direct: bool) -> None:
    """Constraints while arranged: applied, updated, dropped on None and on removal."""
    def items(b_size, names="abc"):
        sizes = {"a": {}, "b": b_size, "c": {}}
        return (stack_kind, tuple((name, name, sizes[name]) for name in names))

    ctrl = {"initial": items({})}
    root, errors = _mount(f"lifecycle_{stack_kind}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        layouts = engine.size_layouts
        stack = root.view
        views = _views_by_text(stack)
        a, b, c = views["a"], views["b"], views["c"]
        # The stack owns this flag; the backend never changes it.
        flag = b.translatesAutoresizingMaskIntoConstraints()
        assert flag is False
        assert len(layouts) == 0

        def render(b_size, names="abc"):
            ctrl["set"](items(b_size, names))
            assert errors == []
            assert list(stack.arrangedSubviews()) == [views[name] for name in names]
            stack.layoutSubtreeIfNeeded()

        def check_siblings():
            for view in (a, c):
                assert layouts.record(view) is None
                assert _active_size_constraints(view) == {}

        # Applied.
        render({"min_width": 80, "max_width": 200})
        first = _check_constraints(engine, b, {"min_width": 80, "max_width": 200})
        assert 80 - _TOLERANCE <= _width(b) <= 200 + _TOLERANCE
        check_siblings()

        # Updated sparsely: the omitted min_width keeps its value and its
        # constraint, max_width changes in place, min_height is created.
        render({"max_width": 90, "min_height": 30})
        updated = _check_constraints(engine, b, {"min_width": 80, "max_width": 90, "min_height": 30})
        assert updated["min_width"] is first["min_width"]
        assert updated["max_width"] is first["max_width"]
        assert 80 - _TOLERANCE <= _width(b) <= 90 + _TOLERANCE
        assert _height(b) >= 30 - _TOLERANCE
        check_siblings()

        # Set to None: that constraint is deactivated and dropped.
        render({"min_width": None})
        _check_constraints(engine, b, {"max_width": 90, "min_height": 30})
        assert not first["min_width"].isActive()
        render({"max_width": None, "min_height": None})
        assert layouts.record(b) is None
        assert _active_size_constraints(b) == {}
        assert not updated["max_width"].isActive()
        assert not updated["min_height"].isActive()
        assert len(layouts) == 0

        # Set again, then the child removed: nothing stays active on it.
        render({"min_width": 120})
        held = _check_constraints(engine, b, {"min_width": 120})["min_width"]
        assert _width(b) >= 120 - _TOLERANCE
        assert b.translatesAutoresizingMaskIntoConstraints() is flag
        render({}, names="ac")
        assert b.superview() is None
        assert not held.isActive()
        assert _active_size_constraints(b) == {}
        assert layouts.record(b) is None
        assert len(layouts) == 0
        check_siblings()
    finally:
        root.close()
    assert errors == []
    assert len(engine.size_layouts) == 0


def run_sparse_update_rejected(direct: bool) -> None:
    """min_width=50, max_width=100, then only min_width=150: raises before anything changes."""
    ctrl = {"initial": ("row", (("b", "x", {"min_width": 50, "max_width": 100}),))}
    root, errors = _mount("sparse", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        stack = root.view
        b, = stack.arrangedSubviews()
        held = _check_constraints(engine, b, {"min_width": 50, "max_width": 100})

        apply_changed = engine._apply_changed_props
        failures = []

        def spy(native, spec, props):
            try:
                return apply_changed(native, spec, props)
            except ValueError as error:
                record = engine.size_layouts.record(native)
                failures.append((
                    native,
                    dict(props),
                    str(error),
                    str(native.stringValue()),
                    None if record is None else dict(record.values),
                    {name: (c.constant(), c.isActive()) for name, c in held.items()},
                ))
                raise

        engine._apply_changed_props = spy
        raised = []
        try:
            # Only the text and min_width change, so the update is sparse.
            ctrl["set"](("row", (("b", "y", {"min_width": 150}),)))
        except Exception as error:
            raised.append(error)

        reported = [error for error in [*raised, *errors] if isinstance(error, ValueError)]
        assert reported, (raised, errors)
        message = "size prop 'min_width' (150.0) must not be greater than 'max_width' (100.0)"
        assert all(str(error) == message for error in reported), reported
        assert len(failures) == 1, failures
        native, props, text, value, values, constraints = failures[0]
        assert native is b
        assert props == {"value": "y", "min_width": 150}
        assert text == message
        # Nothing of the view changed when the error was raised.
        assert value == "x"
        assert values == {"min_width": 50.0, "max_width": 100.0}
        assert constraints == {"min_width": (50.0, True), "max_width": (100.0, True)}
        assert str(b.stringValue()) == "x"
        if direct:
            assert root.context.retired_on_fault
        else:
            # NativeAppKitHost._publish clears the native tree.
            assert root.host.node is None
            assert engine.objects == {}
    finally:
        root.close()
    assert _active_size_constraints(b) == {}
    assert not any(constraint.isActive() for constraint in held.values())
    assert len(engine.size_layouts) == 0


def run_unarranged(container: str, direct: bool) -> None:
    """On the window root or a plain view child: recorded, no constraint, frame follows."""
    import AppKit

    def items(size):
        return (container, (("a", "a", size),))

    size = {"min_width": 50, "max_width": 100, "min_height": 5, "max_height": 10}
    ctrl = {"initial": items(size)}
    root, errors = _mount(f"unarranged_{container}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        window = root.host.window
        if container == "root":
            outer = window.contentView()
            view = root.view
            assert outer is view
        else:
            outer = root.view
            view, = outer.subviews()
            # The plain view places its child by frame; give it a mask so the
            # frame follows the container.
            view.setFrame_(outer.bounds())
            view.setAutoresizingMask_(AppKit.NSViewWidthSizable | AppKit.NSViewHeightSizable)
        flag = view.translatesAutoresizingMaskIntoConstraints()
        assert flag is True

        def check(values, content_size):
            record = engine.size_layouts.record(view)
            if values:
                assert record is not None and record.view is view
                assert record.values == {name: float(value) for name, value in values.items()}
                assert record.constraints == {}
            else:
                assert record is None
            assert _active_size_constraints(view) == {}
            assert view.translatesAutoresizingMaskIntoConstraints() is flag
            window.setContentSize_(content_size)
            window.contentView().layoutSubtreeIfNeeded()
            width, height = content_size
            assert abs(_width(view) - width) <= _TOLERANCE, (view.frame(), content_size)
            assert abs(_height(view) - height) <= _TOLERANCE, (view.frame(), content_size)

        check(size, (600, 300))

        # A change is recorded and still creates no constraint.
        ctrl["set"](items({"min_width": None, "max_width": 70}))
        assert errors == []
        check({"max_width": 70, "min_height": 5, "max_height": 10}, (500, 250))

        ctrl["set"](items({"max_width": None, "min_height": None, "max_height": None}))
        assert errors == []
        check({}, (420, 200))
    finally:
        root.close()
    assert errors == []
    assert len(engine.size_layouts) == 0


def run_disposal(stack_kind: str, direct: bool) -> None:
    """Replacement and teardown leave no size constraint active and no record."""
    size = {"min_width": 40, "max_height": 60}
    items = tuple((name, name, size) for name in "abc")
    ctrl = {"initial": (stack_kind, items)}
    root, errors = _mount(f"disposal_{stack_kind}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        layouts = engine.size_layouts
        stack = root.view
        old_views = list(stack.arrangedSubviews())
        old_held = [c for view in old_views for c in _check_constraints(engine, view, size).values()]
        assert len(layouts) == 3

        # The other stack kind replaces the stack and its children, so
        # dispose(native) runs for each of them.
        other = "column" if stack_kind == "row" else "row"
        ctrl["set"]((other, items))
        assert errors == []
        replacement = root.view
        assert replacement is not stack
        for view in old_views:
            assert layouts.record(view) is None
            assert _active_size_constraints(view) == {}
        assert not any(constraint.isActive() for constraint in old_held)
        new_views = list(replacement.arrangedSubviews())
        new_held = [c for view in new_views for c in _check_constraints(engine, view, size).values()]
        assert len(layouts) == 3

        # One disposal fails before it drops its record: dispose_all still
        # clears every record.
        dispose = engine.dispose
        failing = new_views[1]

        def fail_once(native):
            if native is failing:
                raise RuntimeError("dispose failed")
            dispose(native)

        engine.dispose = fail_once
    finally:
        root.close()
    assert any("dispose failed" in repr(error) for error in errors), errors
    assert len(engine.size_layouts) == 0
    for view in [*old_views, *new_views]:
        if view is not failing:
            assert _active_size_constraints(view) == {}
    for constraint in [*old_held, *new_held]:
        if constraint.firstItem() is not failing:
            assert not constraint.isActive()


def run_teardown(stack_kind: str, direct: bool) -> None:
    """Host teardown deactivates the size constraints of every mounted view."""
    items = (
        ("a", "a", {"min_width": 30}),
        ("b", "b", {"max_width": 300, "min_height": 12}),
        ("c", "c", {}),
    )
    ctrl = {"initial": (stack_kind, items)}
    root, errors = _mount(f"teardown_{stack_kind}", ctrl)
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        views = list(root.view.arrangedSubviews())
        held = [
            *_check_constraints(engine, views[0], {"min_width": 30}).values(),
            *_check_constraints(engine, views[1], {"max_width": 300, "min_height": 12}).values(),
        ]
        assert engine.size_layouts.record(views[2]) is None
    finally:
        root.close()
    assert errors == []
    assert len(engine.size_layouts) == 0
    for view in views:
        assert _active_size_constraints(view) == {}
    assert not any(constraint.isActive() for constraint in held)


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_size_props as scenarios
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
def test_transactional_size_constraints_follow_the_props_while_arranged(stack_kind):
    run_stack_lifecycle(stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_size_constraints_follow_the_props_while_arranged(stack_kind):
    _run_direct(f"run_stack_lifecycle({stack_kind!r}, direct=True)")


def test_transactional_sparse_update_is_rejected_before_anything_changes():
    run_sparse_update_rejected(direct=False)


def test_direct_sparse_update_is_rejected_before_anything_changes():
    _run_direct("run_sparse_update_rejected(direct=True)")


@pytest.mark.parametrize("container", ["root", "view"])
def test_transactional_size_props_outside_a_stack_create_no_constraint(container):
    run_unarranged(container, direct=False)


@pytest.mark.parametrize("container", ["root", "view"])
def test_direct_size_props_outside_a_stack_create_no_constraint(container):
    _run_direct(f"run_unarranged({container!r}, direct=True)")


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_transactional_replacement_and_disposal_drop_size_constraints(stack_kind):
    run_disposal(stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_replacement_and_disposal_drop_size_constraints(stack_kind):
    _run_direct(f"run_disposal({stack_kind!r}, direct=True)")


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_transactional_teardown_leaves_no_size_constraint(stack_kind):
    run_teardown(stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_teardown_leaves_no_size_constraint(stack_kind):
    _run_direct(f"run_teardown({stack_kind!r}, direct=True)")
