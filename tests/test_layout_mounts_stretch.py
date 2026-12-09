"""L2.4: stretch weights as backend-owned constraints on ``row`` and ``column``.

Each scenario drives a real compiled component and reads the live AppKit
frames and constraints. The weighted children of a stack, c1 to ck in arranged
order, are tied by ``ci.dim == c1.dim * (wi / w1)`` at priority 490, with the
identifier ``pyrolyze.stack.stretch``; a weighted child without an explicit
``hugging`` gets axis hugging 1. Transactional scenarios run in this process;
Direct ones run the same scenario in a subprocess with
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
def child(kind, text, size):
    if kind == "view":
        Ak.view(**size)
    elif kind == "label":
        Ak.label(value=text, **size)
    elif kind == "text":
        Ak.text(value=text, **size)
    else:
        Ak.button(title=text, **size)

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    stack_kind, spacing, items = state
    if stack_kind == "row":
        with Ak.row(spacing=spacing):
            for key, kind, text, values, size in keyed(items, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**values)):
                    child(kind, text, size)
    else:
        with Ak.column(spacing=spacing):
            for key, kind, text, values, size in keyed(items, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**values)):
                    child(kind, text, size)
'''

_IDENTIFIER = "pyrolyze.stack.stretch"
_PRIORITY = 490.0
# NSLayoutAttribute and NSLayoutRelation values.
_WIDTH, _HEIGHT = 7, 8
_EQUAL = 0
# Frames are laid out on the backing scale; tolerate sub-point rounding.
_TOLERANCE = 0.5
# The stack's length along its axis, and the fixed gutter between children.
_LENGTH = 600.0
_GUTTER = 46.0
# NSView's default content hugging priority.
_VIEW_HUGGING = 250.0


def _mount(path_name, ctrl):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(
        SOURCE,
        module_name=f"tests.layout_mounts_stretch_{path_name}",
        filename=f"layout_mounts_stretch_{path_name}.py",
    )
    errors = []
    root = mount_root(namespace["app"], ctrl, post=lambda callback: callback(), report_error=errors.append)
    return root, errors


def _check_mode(root, direct):
    from pyrolyze.runtime import DirectRenderContext, RenderContext

    assert isinstance(root.context, DirectRenderContext if direct else RenderContext)


def _view(key, stretch=None, **values):
    """A plain view child with the given ``views`` parameters."""
    if stretch is not None:
        values["stretch"] = stretch
    return (key, "view", "", values, {})


def _gutter(stack_kind):
    """A plain view held at ``_GUTTER`` points along the stack axis by size props."""
    if stack_kind == "row":
        size = {"min_width": _GUTTER, "max_width": _GUTTER}
    else:
        size = {"min_height": _GUTTER, "max_height": _GUTTER}
    return ("g", "view", "", {}, size)


def _length(stack, view):
    """The view's frame length along the stack's axis."""
    size = view.frame().size
    return size.width if stack.orientation() == 0 else size.height


def _hugging(stack, view):
    return view.contentHuggingPriorityForOrientation_(stack.orientation())


def _stretch_constraints(view):
    """The ``pyrolyze.stack.stretch`` constraints installed on ``view``."""
    return [
        constraint
        for constraint in view.constraints()
        if constraint.identifier() is not None and str(constraint.identifier()) == _IDENTIFIER
    ]


class _Scene:
    """One mounted stack scenario: render, lay out and look up children by key."""

    def __init__(self, root, ctrl, errors, stack_kind, spacing=0.0):
        self.root = root
        self.ctrl = ctrl
        self.errors = errors
        self.stack_kind = stack_kind
        self.spacing = spacing
        self.engine = root.host.engine
        self.stack = root.view
        self.views = {}
        self.layout()

    def render(self, items):
        self.ctrl["set"]((self.stack_kind, self.spacing, tuple(items)))
        assert self.errors == []
        self.stack = self.root.view
        self.layout()

    def layout(self):
        assert self.errors == []
        window = self.root.host.window
        if self.stack_kind == "row":
            window.setContentSize_((_LENGTH, 120))
        else:
            window.setContentSize_((120, _LENGTH))
        window.contentView().layoutSubtreeIfNeeded()
        self.stack.layoutSubtreeIfNeeded()

    def bind(self, keys):
        """Remember the arranged views by key; known keys must keep their view."""
        arranged = list(self.stack.arrangedSubviews())
        assert len(arranged) == len(keys)
        for key, view in zip(keys, arranged, strict=True):
            known = self.views.setdefault(key, view)
            assert known is view, key

    def check_order(self, keys):
        assert list(self.stack.arrangedSubviews()) == [self.views[key] for key in keys]

    def lengths(self, keys):
        return [_length(self.stack, self.views[key]) for key in keys]

    def check_lengths(self, keys, expected):
        actual = self.lengths(keys)
        assert all(
            abs(got - want) <= _TOLERANCE for got, want in zip(actual, expected, strict=True)
        ), (keys, actual, expected)

    def check_weights(self, keys, weights):
        """The free space is shared by ``weights`` between the weighted ``keys``."""
        free = _LENGTH - _GUTTER
        total = sum(weights)
        self.check_lengths(keys, [free * weight / total for weight in weights])

    def check_stretch(self, pairs):
        """Exactly the weight constraints for ``pairs`` are active and recorded.

        ``pairs`` holds (key, weight) for the weighted children in arranged order.
        """
        stack = self.stack
        installed = _stretch_constraints(stack)
        assert all(constraint.isActive() for constraint in installed)
        record = self.engine.stack_layouts.stack_record(stack)
        views = [(self.views[key], weight) for key, weight in pairs]
        if len(views) < 2:
            assert installed == []
            if record is not None:
                assert record.stretch_constraints == ()
            return []
        assert record is not None and record.stack is stack
        assert [(view, weight) for view, weight in record.stretch] == views
        assert all(a is b for (a, _), (b, _) in zip(record.stretch, views, strict=True))
        held = list(record.stretch_constraints)
        assert len(held) == len(views) - 1
        assert {id(constraint) for constraint in installed} == {id(constraint) for constraint in held}
        attribute = _WIDTH if stack.orientation() == 0 else _HEIGHT
        (anchor, anchor_weight), rest = views[0], views[1:]
        for constraint, (view, weight) in zip(held, rest, strict=True):
            assert constraint.isActive()
            assert str(constraint.identifier()) == _IDENTIFIER
            assert constraint.priority() == _PRIORITY
            assert constraint.firstItem() is view
            assert constraint.secondItem() is anchor
            assert constraint.firstAttribute() == attribute
            assert constraint.secondAttribute() == attribute
            assert constraint.relation() == _EQUAL
            assert math.isclose(constraint.multiplier(), weight / anchor_weight, rel_tol=1e-6)
            assert constraint.constant() == 0
        return held


def _open(path_name, stack_kind, items, direct, spacing=0.0):
    ctrl = {"initial": (stack_kind, spacing, tuple(items))}
    root, errors = _mount(path_name, ctrl)
    _check_mode(root, direct)
    return _Scene(root, ctrl, errors, stack_kind, spacing)


def _close_scene(scene, held):
    scene.root.close()
    assert scene.errors == []
    assert len(scene.engine.stack_layouts) == 0
    assert not any(constraint.isActive() for constraint in held)


def run_ratios(stack_kind: str, direct: bool) -> None:
    """1:1 and 1:2 around a 46-point gutter, then reweights."""
    gutter = _gutter(stack_kind)
    scene = _open(f"ratios_{stack_kind}", stack_kind, [_view("a", 1), gutter, _view("b", 1)], direct)
    held = []
    try:
        keys = ("a", "g", "b")
        scene.bind(keys)
        stack = scene.stack
        a, g, b = (scene.views[key] for key in keys)

        # 1:1: 277, 46, 277.
        first = scene.check_stretch([("a", 1), ("b", 1)])
        held += first
        scene.check_lengths(keys, [277, _GUTTER, 277])
        scene.check_weights(("a", "b"), (1, 1))
        # A weighted child without an explicit hugging gets axis hugging 1;
        # the cross axis and the unweighted gutter are left alone.
        assert _hugging(stack, a) == 1.0 and _hugging(stack, b) == 1.0
        assert _hugging(stack, g) == _VIEW_HUGGING
        assert a.contentHuggingPriorityForOrientation_(1 - stack.orientation()) == _VIEW_HUGGING

        # A render that leaves the weighted pairs alone keeps the same constraint.
        scene.render([_view("a", 1), ("g", *gutter[1:3], {"compression": 800}, gutter[4]), _view("b", 1)])
        assert scene.check_stretch([("a", 1), ("b", 1)]) == first
        assert all(x is y for x, y in zip(scene.check_stretch([("a", 1), ("b", 1)]), first, strict=True))

        # 1:2: 185, 46, 369. The set is rebuilt; the old constraint is inactive.
        scene.render([_view("a", 1), gutter, _view("b", 2)])
        second = scene.check_stretch([("a", 1), ("b", 2)])
        held += second
        assert not any(constraint.isActive() for constraint in first)
        scene.check_lengths(keys, [185, _GUTTER, 369])
        scene.check_weights(("a", "b"), (1, 2))

        # Reweight the anchor: 3:2.
        scene.render([_view("a", 3), gutter, _view("b", 2)])
        third = scene.check_stretch([("a", 3), ("b", 2)])
        held += third
        assert not any(constraint.isActive() for constraint in second)
        scene.check_weights(("a", "b"), (3, 2))

        # An explicit hugging wins over the stretch default of 1.
        scene.render([_view("a", 3, hugging=200), gutter, _view("b", 2)])
        assert _hugging(stack, a) == 200.0 and _hugging(stack, b) == 1.0
        assert scene.check_stretch([("a", 3), ("b", 2)]) == third
        scene.render([_view("a", 3), gutter, _view("b", 2)])
        assert _hugging(stack, a) == 1.0
        scene.check_order(keys)
    finally:
        _close_scene(scene, held)


def run_membership(stack_kind: str, direct: bool) -> None:
    """A weighted child added and removed, then the anchor c1 removed."""
    gutter = _gutter(stack_kind)
    scene = _open(f"membership_{stack_kind}", stack_kind, [_view("a", 1), gutter, _view("b", 1)], direct)
    held = []
    try:
        scene.bind(("a", "g", "b"))
        held += scene.check_stretch([("a", 1), ("b", 1)])

        # Add c with weight 2: 1:1:2.
        scene.render([_view("a", 1), gutter, _view("b", 1), _view("c", 2)])
        scene.bind(("a", "g", "b", "c"))
        added = scene.check_stretch([("a", 1), ("b", 1), ("c", 2)])
        held += added
        scene.check_weights(("a", "b", "c"), (1, 1, 2))
        c = scene.views["c"]
        assert _hugging(scene.stack, c) == 1.0

        # Remove c: back to 1:1, and c's constraint is no longer active.
        scene.render([_view("a", 1), gutter, _view("b", 1)])
        assert c.superview() is None
        held += scene.check_stretch([("a", 1), ("b", 1)])
        assert not any(constraint.isActive() for constraint in added)
        assert _stretch_constraints(c) == []
        scene.check_lengths(("a", "g", "b"), [277, _GUTTER, 277])
        assert scene.engine.stack_layouts.child_record(c) is None

        # Add d (weight 2) and remove the anchor a in one render: b becomes c1.
        scene.render([_view("a", 1), gutter, _view("b", 1), _view("d", 2)])
        scene.bind(("a", "g", "b", "d"))
        before = scene.check_stretch([("a", 1), ("b", 1), ("d", 2)])
        held += before
        a = scene.views["a"]
        scene.render([gutter, _view("b", 1), _view("d", 2)])
        assert a.superview() is None
        after = scene.check_stretch([("b", 1), ("d", 2)])
        held += after
        assert not any(constraint.isActive() for constraint in before)
        scene.check_order(("g", "b", "d"))
        scene.check_lengths(("g",), [_GUTTER])
        scene.check_weights(("b", "d"), (1, 2))

        # Down to one weighted child: no weight constraint at all.
        scene.render([gutter, _view("d", 2)])
        scene.check_stretch([("d", 2)])
        assert not any(constraint.isActive() for constraint in after)
        scene.check_lengths(("g", "d"), [_GUTTER, _LENGTH - _GUTTER])
    finally:
        _close_scene(scene, held)


def run_stretch_zero(stack_kind: str, direct: bool) -> None:
    """``stretch`` changed to 0 drops the weight and restores the hugging."""
    gutter = _gutter(stack_kind)
    scene = _open(
        f"zero_{stack_kind}",
        stack_kind,
        [_view("a", 1), gutter, _view("b", 2, compression=700), _view("c", 1)],
        direct,
    )
    held = []
    try:
        keys = ("a", "g", "b", "c")
        scene.bind(keys)
        stack = scene.stack
        b = scene.views["b"]
        # An application value set before the weight is ever removed: the
        # backend recorded 250 as the original on arrival.
        held += scene.check_stretch([("a", 1), ("b", 2), ("c", 1)])
        scene.check_weights(("a", "b", "c"), (1, 2, 1))

        # b to 0: only a and c are weighted; b keeps no weight and its
        # hugging goes back to the original, while its compression stays.
        scene.render([_view("a", 1), gutter, _view("b", 0, compression=700), _view("c", 1)])
        held += scene.check_stretch([("a", 1), ("c", 1)])
        assert _hugging(stack, b) == _VIEW_HUGGING
        assert math.isclose(
            b.contentCompressionResistancePriorityForOrientation_(stack.orientation()), 700, rel_tol=1e-6
        )
        record = scene.engine.stack_layouts.child_record(b)
        assert record is not None and "stretch" not in record.applied and "hugging" not in record.applied
        a_len, b_len, c_len = scene.lengths(("a", "b", "c"))
        assert abs(a_len - c_len) <= _TOLERANCE
        assert b_len < a_len
        assert abs(a_len + b_len + c_len + _GUTTER - _LENGTH) <= 2 * _TOLERANCE

        # a and c to 0 too: no weight is left, and every hugging is restored.
        scene.render([_view("a", 0), gutter, _view("b", 0), _view("c", None)])
        scene.check_stretch([])
        for key in keys:
            assert _hugging(stack, scene.views[key]) == _VIEW_HUGGING
            assert scene.engine.stack_layouts.child_record(scene.views[key]) is None
        assert scene.engine.stack_layouts.stack_record(stack) is None

        # Weighted again: the ratio comes back.
        scene.render([_view("a", 1), gutter, _view("b", 2), _view("c", 1)])
        held += scene.check_stretch([("a", 1), ("b", 2), ("c", 1)])
        scene.check_weights(("a", "b", "c"), (1, 2, 1))
    finally:
        _close_scene(scene, held)


def run_reorder(stack_kind: str, direct: bool) -> None:
    """A reorder of weighted children rebuilds the set; the layout follows."""
    gutter = _gutter(stack_kind)
    scene = _open(f"reorder_{stack_kind}", stack_kind, [_view("a", 1), gutter, _view("b", 2)], direct)
    held = []
    try:
        scene.bind(("a", "g", "b"))
        first = scene.check_stretch([("a", 1), ("b", 2)])
        held += first
        scene.check_lengths(("a", "g", "b"), [185, _GUTTER, 369])

        # [b, g, a]: b is the anchor c1 now.
        scene.render([_view("b", 2), gutter, _view("a", 1)])
        scene.check_order(("b", "g", "a"))
        second = scene.check_stretch([("b", 2), ("a", 1)])
        held += second
        assert not any(constraint.isActive() for constraint in first)
        scene.check_lengths(("b", "g", "a"), [369, _GUTTER, 185])

        # And back.
        scene.render([_view("a", 1), gutter, _view("b", 2)])
        scene.check_order(("a", "g", "b"))
        held += scene.check_stretch([("a", 1), ("b", 2)])
        assert not any(constraint.isActive() for constraint in second)
        scene.check_lengths(("a", "g", "b"), [185, _GUTTER, 369])
    finally:
        _close_scene(scene, held)


def run_containment(direct: bool) -> None:
    """The 300-point row: a long label and a short one at 1:1 and an OK button stay inside."""
    items = [
        ("a", "label", "A rather long label for the row", {"stretch": 1, "hugging": 1}, {}),
        ("b", "label", "b", {"stretch": 1, "hugging": 1}, {}),
        ("ok", "button", "OK", {}, {}),
    ]
    ctrl = {"initial": ("row", 8.0, tuple(items))}
    root, errors = _mount("containment", ctrl)
    held = []
    try:
        _check_mode(root, direct)
        engine = root.host.engine
        stack = root.view
        window = root.host.window
        window.setContentSize_((300, 120))
        window.contentView().layoutSubtreeIfNeeded()
        stack.layoutSubtreeIfNeeded()
        assert errors == []
        a, b, ok = stack.arrangedSubviews()
        held += _stretch_constraints(stack)
        assert len(held) == 1 and held[0].isActive()
        width = stack.bounds().size.width
        assert abs(width - 300) <= _TOLERANCE
        # Alignment rects: a label's frame reaches past its content by a
        # couple of points, which the stack lays out by alignment rect.
        rects = {view: view.alignmentRectForFrame_(view.frame()) for view in (a, b, ok)}
        for view, rect in rects.items():
            assert rect.origin.x >= -_TOLERANCE, (view, rect)
            assert rect.origin.x + rect.size.width <= width + _TOLERANCE, (view, rect)
        # The button keeps its natural width; the labels never overlap it.
        assert rects[ok].size.width >= ok.intrinsicContentSize().width - _TOLERANCE
        assert rects[b].origin.x + rects[b].size.width <= rects[ok].origin.x + _TOLERANCE
        # The short label still grew beyond its natural width.
        assert rects[b].size.width > b.intrinsicContentSize().width + 1
    finally:
        root.close()
    assert errors == []
    assert len(engine.stack_layouts) == 0
    assert not any(constraint.isActive() for constraint in held)


def run_disposal(stack_kind: str, direct: bool) -> None:
    """Disposing a stack deactivates its weight constraints and drops its record."""
    gutter = _gutter(stack_kind)
    items = [_view("a", 1), gutter, _view("b", 2)]
    scene = _open(f"disposal_{stack_kind}", stack_kind, items, direct)
    held = []
    try:
        old_stack = scene.stack
        scene.bind(("a", "g", "b"))
        first = scene.check_stretch([("a", 1), ("b", 2)])
        held += first

        # The other stack kind replaces the stack and its children.
        other = "column" if stack_kind == "row" else "row"
        scene.stack_kind = other
        scene.render([_view("a", 1), _gutter(other), _view("b", 2)])
        assert scene.stack is not old_stack
        assert scene.engine.stack_layouts.stack_record(old_stack) is None
        assert _stretch_constraints(old_stack) == []
        assert not any(constraint.isActive() for constraint in first)
        scene.views = {}
        scene.bind(("a", "g", "b"))
        held += scene.check_stretch([("a", 1), ("b", 2)])
        scene.check_lengths(("a", "g", "b"), [185, _GUTTER, 369])
    finally:
        _close_scene(scene, held)


def run_single_weight(direct: bool) -> None:
    """One weighted child: the documented patterns that give it the free space.

    With one weighted child there are no weight constraints; the child only gets
    axis hugging 1. An unweighted sibling keeps its size only if it has an
    intrinsic width or size props. An editable ``text`` has no intrinsic width,
    so it is either held by size props or weighted too.
    """
    gutter = _gutter("row")
    # 1. An unweighted label keeps its natural width; the weighted one takes the rest.
    items = [("a", "label", "Alpha", {"stretch": 1}, {}), gutter, ("b", "label", "Beta", {}, {})]
    scene = _open("single_weight", "row", items, direct)
    held = []
    try:
        keys = ("a", "g", "b")
        scene.bind(keys)
        scene.check_stretch([("a", 1)])
        b = scene.views["b"]
        natural = b.intrinsicContentSize().width
        assert natural > 0
        # The stack lays out alignment rects; a label's frame reaches a couple of
        # points past its content, so compare alignment widths.
        widths = [scene.views[key].alignmentRectForFrame_(scene.views[key].frame()).size.width for key in keys]
        assert abs(widths[2] - natural) <= _TOLERANCE, (widths, natural)
        assert abs(widths[1] - _GUTTER) <= _TOLERANCE
        assert abs(widths[0] - (_LENGTH - _GUTTER - natural)) <= _TOLERANCE, (widths, natural)

        # 2. An unweighted text held by size props keeps that width.
        held_width = 120.0
        limit = {"min_width": held_width, "max_width": held_width}
        scene.render([("c", "text", "one", {"stretch": 1}, {}), gutter, ("d", "text", "two", {}, limit)])
        keys = ("c", "g", "d")
        scene.bind(keys)
        assert scene.views["c"].intrinsicContentSize().width < 0
        scene.check_stretch([("c", 1)])
        scene.check_lengths(keys, [_LENGTH - _GUTTER - held_width, _GUTTER, held_width])

        # 3. Both texts weighted: the free space is shared 3:1.
        scene.render([("c", "text", "one", {"stretch": 3}, {}), gutter,
                      ("d", "text", "two", {"stretch": 1}, {"min_width": None, "max_width": None})])
        scene.bind(keys)
        held += scene.check_stretch([("c", 3), ("d", 1)])
        scene.check_weights(("c", "d"), (3, 1))
    finally:
        _close_scene(scene, held)


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_stretch as scenarios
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


_STACK_SCENARIOS = ["run_ratios", "run_membership", "run_stretch_zero", "run_reorder", "run_disposal"]


@pytest.mark.parametrize("stack_kind", ["row", "column"])
@pytest.mark.parametrize("scenario", _STACK_SCENARIOS)
def test_transactional_stretch(scenario, stack_kind):
    globals()[scenario](stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
@pytest.mark.parametrize("scenario", _STACK_SCENARIOS)
def test_direct_stretch(scenario, stack_kind):
    _run_direct(f"{scenario}({stack_kind!r}, direct=True)")


def test_transactional_weighted_row_stays_inside_the_stack():
    run_containment(direct=False)


def test_direct_weighted_row_stays_inside_the_stack():
    _run_direct("run_containment(direct=True)")


def test_transactional_single_weight_patterns():
    run_single_weight(direct=False)


def test_direct_single_weight_patterns():
    _run_direct("run_single_weight(direct=True)")
