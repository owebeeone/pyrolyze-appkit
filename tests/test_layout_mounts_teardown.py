"""L3.2: leak and teardown checks for layout mounts.

After a child is removed, a child is replaced (a remount forced by a
create-only ``frame`` change), a stack is disposed with its children, and the
host is torn down, no constraint whose identifier starts with ``pyrolyze.`` is
active on any formerly mounted view, and the engine holds no stack, child or
size record for it. The checks read the views' constraints, their former
superviews' constraints and the constraint objects the records held before the
change.

Narrow tests close the coverage gaps the L2 checkers listed: step 6's
deactivation on its own, ``dispose`` deactivating a stack's weight constraints
while its children are still arranged, the effective hugging of 1 for a
weighted child, ``dispose_all`` after a failed ``dispose``, and a weighted
child disposed outside an apply.

Transactional scenarios run in this process; Direct ones run the same
scenario in a subprocess with ``PYROLYZE_RUNTIME_MODE=direct``.
"""

from __future__ import annotations

import math
import os
from pathlib import Path
import subprocess
import sys
import textwrap
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="native AppKit")


SOURCE = '''
#@pyrolyze
from pyrolyze.api import keyed, mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

@pyrolyze
def leaf(text, frame, size):
    Ak.label(value=text, frame=frame, **size)

@pyrolyze
def child(kind, text, frame, size, sub):
    if kind == "row":
        with Ak.row(frame=frame, **size):
            for key, sub_frame, sub_values, sub_size in keyed(sub, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**sub_values)):
                    leaf(key, sub_frame, sub_size)
    else:
        Ak.label(value=text, frame=frame, **size)

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    with Ak.column():
        for key, kind, frame, values, size, sub in keyed(state, key=lambda item: item[0]):
            with mount(Ak.mounts.views(**values)):
                child(kind, key, frame, size, sub)
'''

_PREFIX = "pyrolyze."
_FRAMES = (((0, 0), (100, 20)), ((0, 0), (120, 24)))
# NSUserInterfaceLayoutOrientation / NSLayoutConstraintOrientation.
_HORIZONTAL, _VERTICAL = 0, 1


def _label(key, values=None, size=None, frame=_FRAMES[0]):
    """A column item: a label keyed and titled ``key``."""
    return (key, "label", frame, dict(values or {}), dict(size or {}), ())


def _sub(key, values=None, size=None, frame=_FRAMES[0]):
    """A row item: a label keyed and titled ``key``."""
    return (key, frame, dict(values or {}), dict(size or {}))


def _row(key, subs, values=None, size=None, frame=_FRAMES[0]):
    """A column item: a row holding ``subs``."""
    return (key, "row", frame, dict(values or {}), dict(size or {}), tuple(subs))


def _mount(path_name, items, direct):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze.runtime import DirectRenderContext, RenderContext
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(
        SOURCE,
        module_name=f"tests.layout_mounts_teardown_{path_name}",
        filename=f"layout_mounts_teardown_{path_name}.py",
    )
    ctrl = {"initial": tuple(items)}
    errors = []
    root = mount_root(namespace["app"], ctrl, post=lambda callback: callback(), report_error=errors.append)
    assert isinstance(root.context, DirectRenderContext if direct else RenderContext)
    return _Scene(root, ctrl, errors)


class _Scene:
    def __init__(self, root, ctrl, errors):
        self.root = root
        self.ctrl = ctrl
        self.errors = errors
        self.engine = root.host.engine

    @property
    def column(self):
        return self.root.view

    def render(self, items):
        self.ctrl["set"](tuple(items))
        assert self.errors == []
        self.layout()

    def layout(self):
        assert self.errors == []
        self.root.host.window.setContentSize_((400, 400))
        self.root.host.window.contentView().layoutSubtreeIfNeeded()

    def views(self, stack, keys):
        """The arranged views of ``stack`` by key, in arranged order."""
        arranged = list(stack.arrangedSubviews())
        assert len(arranged) == len(keys), (keys, arranged)
        return dict(zip(keys, arranged, strict=True))

    def close(self):
        self.root.close()
        assert self.errors == []


def _is_pyrolyze(constraint):
    identifier = constraint.identifier()
    return identifier is not None and str(identifier).startswith(_PREFIX)


def _involves(constraint, views):
    first, second = constraint.firstItem(), constraint.secondItem()
    return any(first is view or second is view for view in views)


def _active_pyrolyze(holder, views):
    """Active ``pyrolyze.`` constraints installed on ``holder`` that involve ``views``."""
    return [
        constraint
        for constraint in holder.constraints()
        if _is_pyrolyze(constraint) and constraint.isActive() and _involves(constraint, views)
    ]


def _unique(objects):
    seen = []
    for item in objects:
        if not any(item is known for known in seen):
            seen.append(item)
    return seen


class _Snapshot:
    """The views about to leave, their superviews and the constraints the records hold."""

    def __init__(self, engine, views):
        self.views = list(views)
        self.superviews = [view.superview() for view in self.views if view.superview() is not None]
        self.refs = []
        for view in self.views:
            size = engine.size_layouts.record(view)
            if size is not None:
                self.refs += list(size.constraints.values())
            stack = engine.stack_layouts.stack_record(view)
            if stack is not None:
                self.refs += list(stack.stretch_constraints)
        for parent in self.superviews:
            stack = engine.stack_layouts.stack_record(parent)
            if stack is not None:
                self.refs += [c for c in stack.stretch_constraints if _involves(c, self.views)]
        # A view's superview, and a constraint, may be reached more than once.
        self.superviews = _unique(self.superviews)
        self.refs = _unique(self.refs)
        # The scenario must hold something to leak, or it proves nothing.
        assert self.refs, "snapshot holds no pyrolyze constraint"
        assert all(constraint.isActive() for constraint in self.refs)
        assert all(_is_pyrolyze(constraint) for constraint in self.refs)

    def check_gone(self, engine):
        for view in self.views:
            assert engine.size_layouts.record(view) is None, view
            assert engine.stack_layouts.child_record(view) is None, view
            assert engine.stack_layouts.stack_record(view) is None, view
        assert [c for c in self.refs if c.isActive()] == []
        for holder in [*self.views, *self.superviews]:
            assert _active_pyrolyze(holder, self.views) == [], holder


def _no_record_held(engine, views):
    """No record in the engine holds any of ``views`` by reference."""
    stacks = engine.stack_layouts
    for layout in stacks._stacks.values():
        assert not any(layout.stack is view for view in views)
        for record in layout.children.values():
            assert not any(record.view is view for view in views)
        for pair_view, _weight in layout.stretch:
            assert not any(pair_view is view for view in views)
    for record in engine.size_layouts._records.values():
        assert not any(record.view is view for view in views)


# --- Scenarios through the real render path -------------------------------


def run_child_removal(direct: bool) -> None:
    """A weighted, sized child removed from a column with two weighted siblings."""
    items = [
        _label("a", {"stretch": 1}, {"min_width": 40}),
        _label("b", {"stretch": 2, "spacing_after": 7}, {"min_width": 50, "max_height": 60}),
        _label("c", {"stretch": 1}),
    ]
    scene = _mount("removal", items, direct)
    try:
        scene.layout()
        views = scene.views(scene.column, "abc")
        b = views["b"]
        snapshot = _Snapshot(scene.engine, [b])
        # b's size constraints and its weight constraint against a.
        assert len(snapshot.refs) == 3

        scene.render([items[0], items[2]])
        assert scene.views(scene.column, "ac") == {"a": views["a"], "c": views["c"]}
        assert b.superview() is None
        snapshot.check_gone(scene.engine)
        _no_record_held(scene.engine, [b])
        # The survivors still have their weight constraint.
        record = scene.engine.stack_layouts.stack_record(scene.column)
        assert record is not None and len(record.stretch_constraints) == 1
        assert record.stretch_constraints[0].isActive()
    finally:
        scene.close()


def run_child_replacement(direct: bool) -> None:
    """A create-only ``frame`` change replaces a weighted, sized child."""
    items = [
        _label("a", {"stretch": 1}),
        _label("b", {"stretch": 2}, {"min_width": 50}),
    ]
    scene = _mount("replacement", items, direct)
    try:
        scene.layout()
        views = scene.views(scene.column, "ab")
        old = views["b"]
        snapshot = _Snapshot(scene.engine, [old])
        assert len(snapshot.refs) == 2

        scene.render([items[0], _label("b", {"stretch": 2}, {"min_width": 50}, frame=_FRAMES[1])])
        new = scene.views(scene.column, "ab")["b"]
        # The design's invariant: the leaving child is never re-parented.
        assert new is not old
        assert old.superview() is None
        snapshot.check_gone(scene.engine)
        _no_record_held(scene.engine, [old])
        # The replacement carries the same values on new constraints.
        size = scene.engine.size_layouts.record(new)
        assert size is not None and size.view is new
        assert all(constraint.isActive() for constraint in size.constraints.values())
        assert not any(c is r for c in size.constraints.values() for r in snapshot.refs)
        child = scene.engine.stack_layouts.child_record(new)
        assert child is not None and child.applied["stretch"] == 2
    finally:
        scene.close()


def run_stack_disposal(direct: bool) -> None:
    """A weighted, sized row removed from its column with its weighted, sized children."""
    row = _row(
        "r",
        [_sub("x", {"stretch": 1}, {"min_width": 30}), _sub("y", {"stretch": 2}), _sub("z", {}, {"max_height": 40})],
        values={"stretch": 1},
        size={"min_height": 20},
    )
    items = [row, _label("s", {"stretch": 1})]
    scene = _mount("stack_disposal", items, direct)
    try:
        scene.layout()
        views = scene.views(scene.column, "rs")
        stack = views["r"]
        subs = scene.views(stack, "xyz")
        assert scene.engine.stack_layouts.stack_record(stack) is not None
        leaving = [stack, *subs.values()]
        snapshot = _Snapshot(scene.engine, leaving)
        # Size: r, x, z. Weights: x-y inside r, r-s in the column.
        assert len(snapshot.refs) == 5

        scene.render([items[1]])
        assert scene.views(scene.column, "s")["s"] is views["s"]
        snapshot.check_gone(scene.engine)
        _no_record_held(scene.engine, leaving)
        record = scene.engine.stack_layouts.stack_record(scene.column)
        if record is not None:
            assert record.stretch_constraints == ()
    finally:
        scene.close()


def run_host_teardown(direct: bool) -> None:
    """Closing the root leaves nothing active and no record."""
    row = _row(
        "r",
        [_sub("x", {"stretch": 1}, {"min_width": 30}), _sub("y", {"stretch": 2, "hugging": 300})],
        values={"stretch": 1},
        size={"min_height": 20},
    )
    items = [row, _label("s", {"stretch": 1, "spacing_after": 4}, {"max_width": 200})]
    scene = _mount("host_teardown", items, direct)
    scene.layout()
    column = scene.column
    views = scene.views(column, "rs")
    subs = scene.views(views["r"], "xy")
    every = [column, *views.values(), *subs.values()]
    snapshot = _Snapshot(scene.engine, every)
    scene.close()
    engine = scene.engine
    snapshot.check_gone(engine)
    assert len(engine.stack_layouts) == 0
    assert len(engine.size_layouts) == 0
    assert engine.objects == {}
    assert scene.root.host.node is None


def run_reparent_is_new_object(direct: bool) -> None:
    """A keyed child moved from one row to another arrives as a new native object."""
    items = [
        _row("p", [_sub("m", {"stretch": 1}, {"min_width": 30}), _sub("n", {"stretch": 1})]),
        _row("q", [_sub("o", {"stretch": 1})]),
    ]
    scene = _mount("reparent", items, direct)
    try:
        scene.layout()
        rows = scene.views(scene.column, "pq")
        old = scene.views(rows["p"], "mn")["m"]
        snapshot = _Snapshot(scene.engine, [old])

        scene.render([
            _row("p", [_sub("n", {"stretch": 1})]),
            _row("q", [_sub("o", {"stretch": 1}), _sub("m", {"stretch": 1}, {"min_width": 30})]),
        ])
        rows_after = scene.views(scene.column, "pq")
        assert rows_after["p"] is rows["p"] and rows_after["q"] is rows["q"]
        new = scene.views(rows["q"], "om")["m"]
        assert new is not old
        assert old.superview() is None
        snapshot.check_gone(scene.engine)
        _no_record_held(scene.engine, [old])
        size = scene.engine.size_layouts.record(new)
        assert size is not None and all(c.isActive() for c in size.constraints.values())
    finally:
        scene.close()


# --- Narrow tests for the coverage gaps -----------------------------------


def run_step6_deactivates_without_disposal(direct: bool) -> None:
    """Step 6 deactivates a removed view's size constraints; disposal does not run.

    Step 1 (``_place_stack_children``) and steps 2 to 6
    (``_apply_stack_values``) are called directly, so the removed label is
    never disposed. AppKit keeps a single-view constraint active after its
    view leaves the superview, so the constraint is still active between the
    two steps and only step 6 can deactivate it. The record stays until
    disposal.
    """
    items = [_label("a", {}, {"min_width": 40}), _label("b", {}, {"min_width": 50}), _label("c")]
    scene = _mount("step6", items, direct)
    try:
        engine = scene.engine
        views = scene.views(scene.column, "abc")
        a, b, c = views["a"], views["b"], views["c"]
        size_b = engine.size_layouts.record(b)
        held = list(size_b.constraints.values())
        assert len(held) == 1 and held[0].isActive()

        removed = engine._place_stack_children(scene.column, [a, c])
        assert removed is not None and len(removed) == 1 and removed[0] is b
        assert b.superview() is None
        # Not yet: AppKit left the single-view constraint active.
        assert held[0].isActive()

        children = [SimpleNamespace(mountable=a), SimpleNamespace(mountable=c)]
        engine._apply_stack_values(scene.column, children, {}, removed)
        assert not held[0].isActive()
        assert engine.size_layouts.record(b) is size_b  # records stay until disposal
        assert engine.size_layouts.record(a).constraints["min_width"].isActive()

        # Arranged again, the same record's constraint comes back.
        assert engine._place_stack_children(scene.column, [a, b, c]) == []
        engine._apply_stack_values(scene.column, [SimpleNamespace(mountable=v) for v in (a, b, c)], {}, [])
        assert held[0].isActive()
    finally:
        scene.close()


def run_step6_spy_on_render(direct: bool) -> None:
    """On a real removal, step 6 deactivates the removed view's size constraints.

    A spy on ``size_layouts.apply_stack`` records what step 6 was given and
    whether the removed view's size record was still held when it ran. In
    both modes step 6 runs before the removed view is disposed, so the
    deactivation seen right after step 6 is step 6's own, not disposal's.
    """
    items = [_label("a", {}, {"min_width": 40}), _label("b", {}, {"min_width": 50})]
    scene = _mount("step6_spy", items, direct)
    try:
        engine = scene.engine
        b = scene.views(scene.column, "ab")["b"]
        held = list(engine.size_layouts.record(b).constraints.values())
        assert len(held) == 1
        calls = []
        original = engine.size_layouts.apply_stack

        def spy(arranged, removed):
            arranged, removed = list(arranged), None if removed is None else list(removed)
            before = engine.size_layouts.record(b) is not None
            active_before = [c.isActive() for c in held]
            original(arranged, removed)
            calls.append((removed, before, active_before, [c.isActive() for c in held]))

        engine.size_layouts.apply_stack = spy
        try:
            scene.render([items[0]])
        finally:
            del engine.size_layouts.apply_stack
        with_b = [call for call in calls if call[0] and any(view is b for view in call[0])]
        assert len(with_b) == 1, calls
        _removed, record_held, active_before, active_after = with_b[0]
        assert record_held  # not yet disposed
        assert active_before == [True]  # AppKit left it active when b left
        assert active_after == [False]  # step 6 deactivated it
        assert engine.size_layouts.record(b) is None  # disposal then dropped the record
    finally:
        scene.close()


def _hand_built_stack_keeps_constraints_on_removal():
    """Control: AppKit leaves a stack's internal constraints active when the stack leaves its superview."""
    import AppKit

    holder = AppKit.NSView.alloc().initWithFrame_(((0, 0), (200, 100)))
    stack = AppKit.NSStackView.alloc().initWithFrame_(((0, 0), (200, 100)))
    first = AppKit.NSView.alloc().initWithFrame_(((0, 0), (10, 10)))
    second = AppKit.NSView.alloc().initWithFrame_(((0, 0), (10, 10)))
    holder.addSubview_(stack)
    stack.addArrangedSubview_(first)
    stack.addArrangedSubview_(second)
    constraint = second.widthAnchor().constraintEqualToAnchor_(first.widthAnchor())
    constraint.setActive_(True)
    stack.removeFromSuperview()
    return constraint.isActive()


def run_dispose_stack_with_children_arranged(direct: bool) -> None:
    """``dispose`` of a stack deactivates its weight constraints; its children are still arranged."""
    row = _row("r", [_sub("x", {"stretch": 1}), _sub("y", {"stretch": 2})])
    scene = _mount("dispose_stack", [row, _label("s")], direct)
    try:
        engine = scene.engine
        stack = scene.views(scene.column, "rs")["r"]
        subs = scene.views(stack, "xy")
        layout = engine.stack_layouts.stack_record(stack)
        held = list(layout.stretch_constraints)
        assert len(held) == 1 and held[0].isActive()
        # Without the backend, AppKit would keep such a constraint active.
        assert _hand_built_stack_keeps_constraints_on_removal()

        engine.dispose(stack)
        # The children never left the stack, so AppKit did not deactivate it.
        assert list(stack.arrangedSubviews()) == [subs["x"], subs["y"]]
        assert not held[0].isActive()
        assert layout.stretch_constraints == ()
        assert engine.stack_layouts.stack_record(stack) is None
        assert engine.stack_layouts.child_record(subs["x"]) is None
        assert engine.stack_layouts.child_record(subs["y"]) is None
        _no_record_held(engine, [stack, *subs.values()])
    finally:
        scene.close()


def run_stretch_hugging_one(direct: bool) -> None:
    """``stretch > 0`` with ``hugging`` unset: live axis hugging 1, restored when removed."""
    scene = _mount("hugging_one", [_label("a"), _label("b")], direct)
    try:
        engine = scene.engine
        column = scene.column
        a = scene.views(column, "ab")["a"]
        axis, cross = _VERTICAL, _HORIZONTAL
        original = a.contentHuggingPriorityForOrientation_(axis)
        original_cross = a.contentHuggingPriorityForOrientation_(cross)
        assert original != 1.0

        def live():
            return a.contentHuggingPriorityForOrientation_(axis)

        scene.render([_label("a", {"stretch": 1}), _label("b")])
        assert live() == 1.0
        assert a.contentHuggingPriorityForOrientation_(cross) == original_cross
        record = engine.stack_layouts.child_record(a)
        assert record.applied["hugging"] == 1.0
        assert math.isclose(record.original_hugging, original, rel_tol=1e-6)

        # An explicit hugging wins over the stretch default; removing it returns to 1.
        scene.render([_label("a", {"stretch": 1, "hugging": 300}), _label("b")])
        assert math.isclose(live(), 300.0, rel_tol=1e-6)
        scene.render([_label("a", {"stretch": 1}), _label("b")])
        assert live() == 1.0

        # stretch=0 is unweighted: the original comes back and nothing is recorded.
        scene.render([_label("a", {"stretch": 0}), _label("b")])
        assert math.isclose(live(), original, rel_tol=1e-6)
        assert engine.stack_layouts.child_record(a) is None

        scene.render([_label("a", {"stretch": 2}), _label("b")])
        assert live() == 1.0
        scene.render([_label("a"), _label("b")])
        assert math.isclose(live(), original, rel_tol=1e-6)
        assert engine.stack_layouts.child_record(a) is None
        assert scene.views(column, "ab")["a"] is a
    finally:
        scene.close()


def run_dispose_all_after_failed_dispose(direct: bool) -> None:
    """``dispose_all`` clears every record even when one ``dispose`` raises.

    The design requires only that records are cleared. The failing view's
    size constraint is not deactivated, because ``dispose`` raised before it
    reached the size record; this pins that documented limitation.
    """
    items = [_label("a", {"stretch": 1}, {"min_width": 40}), _label("b", {"stretch": 1}, {"min_width": 50})]
    scene = _mount("dispose_all_failure", items, direct)
    engine = scene.engine
    views = scene.views(scene.column, "ab")
    a, b = views["a"], views["b"]
    held_a = list(engine.size_layouts.record(a).constraints.values())
    held_b = list(engine.size_layouts.record(b).constraints.values())
    original = engine.dispose

    def failing(native):
        if native is b:
            raise RuntimeError("injected dispose failure")
        original(native)

    engine.dispose = failing
    try:
        with pytest.raises(BaseExceptionGroup) as caught:
            engine.dispose_all()
    finally:
        del engine.dispose
    assert any(isinstance(error, RuntimeError) for error in caught.value.exceptions)
    # The design's requirement: no record survives.
    assert len(engine.stack_layouts) == 0
    assert len(engine.size_layouts) == 0
    # The other views were disposed normally.
    assert not any(c.isActive() for c in held_a)
    # The limitation: b's constraint stays active and nothing references it.
    assert all(c.isActive() for c in held_b)
    scene.close()
    assert len(engine.stack_layouts) == 0
    assert len(engine.size_layouts) == 0


def run_weighted_child_disposed_outside_apply(direct: bool) -> None:
    """A weighted child disposed outside an apply leaves its stack record dirty until the next apply."""
    items = [_label("a", {"stretch": 1}), _label("b", {"stretch": 1}), _label("c", {"stretch": 1})]
    scene = _mount("dispose_outside_apply", items, direct)
    try:
        engine = scene.engine
        column = scene.column
        views = scene.views(column, "abc")
        a, b, c = views["a"], views["b"], views["c"]
        layout = engine.stack_layouts.stack_record(column)
        held = list(layout.stretch_constraints)
        assert len(held) == 2 and all(x.isActive() for x in held)
        assert not layout.stretch_dirty

        engine.dispose(b)
        assert engine.stack_layouts.child_record(b) is None
        assert engine.stack_layouts.stack_record(column) is layout
        assert layout.stretch_dirty
        # AppKit deactivated b's weight constraint when b left; a-c stays.
        involving_b = [x for x in held if _involves(x, [b])]
        assert len(involving_b) == 1 and not involving_b[0].isActive()
        assert _active_pyrolyze(column, [b]) == []

        # The next apply (the render that drops b) rebuilds the set and clears the mark.
        scene.render([items[0], items[2]])
        assert scene.views(column, "ac") == {"a": a, "c": c}
        layout = engine.stack_layouts.stack_record(column)
        assert layout is not None and not layout.stretch_dirty
        assert len(layout.stretch_constraints) == 1 and layout.stretch_constraints[0].isActive()
        assert not any(x.isActive() for x in held if x is not layout.stretch_constraints[0])
        _no_record_held(engine, [b])
    finally:
        scene.close()


# --- Runners ---------------------------------------------------------------


_SCENARIOS = [
    "run_child_removal",
    "run_child_replacement",
    "run_stack_disposal",
    "run_host_teardown",
    "run_reparent_is_new_object",
    "run_step6_deactivates_without_disposal",
    "run_step6_spy_on_render",
    "run_dispose_stack_with_children_arranged",
    "run_stretch_hugging_one",
    "run_dispose_all_after_failed_dispose",
    "run_weighted_child_disposed_outside_apply",
]


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_teardown as scenarios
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


@pytest.mark.parametrize("scenario", _SCENARIOS)
def test_transactional_teardown(scenario):
    globals()[scenario](direct=False)


@pytest.mark.parametrize("scenario", _SCENARIOS)
def test_direct_teardown(scenario):
    _run_direct(f"{scenario}(direct=True)")
