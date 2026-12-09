"""L3.1: native acceptance tests for the layout mounts' open questions.

Each scenario drives a real compiled component and reads the live AppKit
frames, priorities and constraints:

- compression resistance (750) beats the 490 weights under squeeze;
- the 300-point containment case in a column (the row is in
  ``test_layout_mounts_stretch.py``);
- a child detached by ``visibility=0`` (``detachesHiddenViews`` is on) is
  re-attached when ``MustHold`` is restored, and its weight still holds;
- a managed value is written only when it changes (Open Question 3): an
  application's own change to the live value survives a rerender with the
  same mount values;
- the three-label ``GravityAreas`` row from Native Facts Checked;
- the ``pyrolyze_appkit.layout`` constants against the live AppKit values.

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
from pyrolyze.api import keyed, mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

@pyrolyze
def child(kind, text):
    if kind == "label":
        Ak.label(value=text)
    else:
        Ak.button(title=text)

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    stack_kind, spacing, items = state
    if stack_kind == "row":
        with Ak.row(spacing=spacing):
            for key, kind, text, values in keyed(items, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**values)):
                    child(kind, text)
    else:
        with Ak.column(spacing=spacing):
            for key, kind, text, values in keyed(items, key=lambda item: item[0]):
                with mount(Ak.mounts.views(**values)):
                    child(kind, text)
'''

_IDENTIFIER = "pyrolyze.stack.stretch"
# Frames are laid out on the backing scale; tolerate sub-point rounding.
_TOLERANCE = 0.5
# "Equal-ish": the design's measured 47, 46, 47 differ by a point.
_LOOSE = 1.5
# The cross-axis extent of the window in every scenario.
_CROSS = 120.0

_LONG = "A rather long label for the row"
_OTHER_LONG = "Another fairly long label text"


def _label(key, text=None, **values):
    return (key, "label", key if text is None else text, values)


def _button(key, text, **values):
    return (key, "button", text, values)


def _stretch_constraints(stack):
    return [
        constraint
        for constraint in stack.constraints()
        if constraint.identifier() is not None and str(constraint.identifier()) == _IDENTIFIER
    ]


class _Scene:
    """One mounted stack: render, lay out at a given length and read alignment rects."""

    def __init__(self, path_name, stack_kind, items, direct, *, spacing=0.0, length=600.0):
        from pyrolyze.compiler import load_transformed_namespace
        from pyrolyze.runtime import DirectRenderContext, RenderContext
        from pyrolyze_appkit.native_host import mount_root

        namespace = load_transformed_namespace(
            SOURCE,
            module_name=f"tests.layout_mounts_acceptance_{path_name}",
            filename=f"layout_mounts_acceptance_{path_name}.py",
        )
        self.ctrl = {"initial": (stack_kind, spacing, tuple(items))}
        self.errors = []
        self.root = mount_root(
            namespace["app"], self.ctrl, post=lambda callback: callback(), report_error=self.errors.append
        )
        assert isinstance(self.root.context, DirectRenderContext if direct else RenderContext)
        self.engine = self.root.host.engine
        self.stack_kind = stack_kind
        self.spacing = spacing
        self.length = length
        self.views = {}
        self.layout()
        self.bind([item[0] for item in items])

    @property
    def stack(self):
        return self.root.view

    @property
    def axis(self):
        # NSUserInterfaceLayoutOrientation and NSLayoutConstraintOrientation
        # share their values: 0 horizontal, 1 vertical.
        return self.stack.orientation()

    def render(self, items):
        self.ctrl["set"]((self.stack_kind, self.spacing, tuple(items)))
        assert self.errors == []
        self.layout()

    def layout(self, length=None):
        assert self.errors == []
        if length is not None:
            self.length = length
        window = self.root.host.window
        if self.stack_kind == "row":
            window.setContentSize_((self.length, _CROSS))
        else:
            window.setContentSize_((_CROSS, self.length))
        window.contentView().layoutSubtreeIfNeeded()
        self.stack.layoutSubtreeIfNeeded()

    def bind(self, keys):
        arranged = list(self.stack.arrangedSubviews())
        assert len(arranged) == len(keys)
        for key, view in zip(keys, arranged, strict=True):
            assert self.views.setdefault(key, view) is view, key

    def rect(self, key):
        view = self.views[key]
        return view.alignmentRectForFrame_(view.frame())

    def span(self, key):
        """(start, length) of the child's alignment rect along the stack axis."""
        rect = self.rect(key)
        if self.axis == 0:
            return rect.origin.x, rect.size.width
        return rect.origin.y, rect.size.height

    def lengths(self, keys):
        return [self.span(key)[1] for key in keys]

    def natural(self, key):
        size = self.views[key].intrinsicContentSize()
        return size.width if self.axis == 0 else size.height

    def stack_length(self):
        size = self.stack.bounds().size
        return size.width if self.axis == 0 else size.height

    def check_inside(self, keys):
        """Every child's alignment rect lies inside the stack, without overlaps."""
        bounds = self.stack.bounds().size
        spans = []
        for key in keys:
            rect = self.rect(key)
            assert rect.origin.x >= -_TOLERANCE, (key, rect)
            assert rect.origin.y >= -_TOLERANCE, (key, rect)
            assert rect.origin.x + rect.size.width <= bounds.width + _TOLERANCE, (key, rect, bounds)
            assert rect.origin.y + rect.size.height <= bounds.height + _TOLERANCE, (key, rect, bounds)
            spans.append(self.span(key))
        spans.sort()
        for (start, length), (next_start, _) in zip(spans, spans[1:]):
            assert start + length <= next_start + _TOLERANCE, spans

    def close(self):
        self.root.close()
        assert self.errors == []
        assert len(self.engine.stack_layouts) == 0


def _close_enough(actual, expected, tolerance=_TOLERANCE):
    return all(abs(a - e) <= tolerance for a, e in zip(actual, expected, strict=True))


# --- (a) compression resistance beats the 490 weights ----------------------


def run_compression_beats_weights(direct: bool) -> None:
    """Weights yield to compression resistance (750) and to the window's size."""
    scene = _Scene(
        "compression",
        "row",
        [_label("a", _LONG, stretch=1), _label("b", "b", stretch=1)],
        direct,
        length=300.0,
    )
    held = []
    try:
        stack, a = scene.stack, scene.views["a"]
        held += _stretch_constraints(stack)
        assert len(held) == 1 and held[0].isActive()
        # The premise: the long label keeps AppKit's default compression of 750,
        # and its natural width is more than half the row.
        assert a.contentCompressionResistancePriorityForOrientation_(scene.axis) == 750.0
        natural_a = scene.natural("a")
        assert natural_a > 150 + 10

        # 300 points: 1:1 would cut a to 150. Compression wins over the weight:
        # a keeps its natural width, b takes what is left, and the row is filled.
        a_len, b_len = scene.lengths(("a", "b"))
        assert a_len >= natural_a - _TOLERANCE, (a_len, natural_a)
        assert abs(a_len + b_len - 300) <= _TOLERANCE, (a_len, b_len)
        assert a_len > b_len + 1
        scene.check_inside(("a", "b"))
        # The weight constraint is still active; it is only outranked.
        assert held[0].isActive()

        # 600 points: compression is satisfied at 300 each, so the weight holds.
        scene.layout(600.0)
        assert _close_enough(scene.lengths(("a", "b")), [300, 300])
        scene.layout(300.0)

        # An explicit compression below 490 loses to the weight: 1:1 again.
        scene.render([_label("a", _LONG, stretch=1, compression=100), _label("b", "b", stretch=1)])
        assert _close_enough(scene.lengths(("a", "b")), [150, 150]), scene.lengths(("a", "b"))
        scene.check_inside(("a", "b"))

        # Back to the default 750: compression wins again.
        scene.render([_label("a", _LONG, stretch=1), _label("b", "b", stretch=1)])
        a_len, b_len = scene.lengths(("a", "b"))
        assert a_len >= natural_a - _TOLERANCE

        # Two long labels in a row narrower than their content: no weighted
        # label is cut below its natural width to satisfy the weights.
        scene.render([_label("a", _LONG, stretch=1), _label("b", _OTHER_LONG, stretch=1)])
        held += _stretch_constraints(scene.stack)
        natural_b = scene.natural("b")
        scene.layout(250.0)
        a_len, b_len = scene.lengths(("a", "b"))
        assert natural_a + natural_b > 250 + 10
        assert a_len >= natural_a - _TOLERANCE, (a_len, natural_a)
        assert b_len >= natural_b - _TOLERANCE, (b_len, natural_b)
        if abs(natural_a - natural_b) > 2 * _TOLERANCE:
            # The weights gave way: the 1:1 ratio is not held.
            assert abs(a_len - b_len) > _TOLERANCE
        scene.check_inside(("a", "b"))
    finally:
        scene.close()
    assert not any(constraint.isActive() for constraint in held)


# --- (b) containment in a column ------------------------------------------


def run_column_containment(direct: bool) -> None:
    """The 300-point case transposed: every arranged child stays inside the column."""
    scene = _Scene(
        "column_containment",
        "column",
        [
            _label("a", _LONG, stretch=1, hugging=1),
            _label("b", "b", stretch=1, hugging=1),
            _button("ok", "OK"),
        ],
        direct,
        spacing=8.0,
        length=300.0,
    )
    held = []
    try:
        held += _stretch_constraints(scene.stack)
        assert len(held) == 1 and held[0].isActive()
        assert abs(scene.stack_length() - 300) <= _TOLERANCE
        scene.check_inside(("a", "b", "ok"))
        # The button keeps its natural height; the weighted labels share the
        # rest 1:1, and both grew beyond their natural height.
        assert scene.lengths(("ok",))[0] >= scene.natural("ok") - _TOLERANCE
        a_len, b_len = scene.lengths(("a", "b"))
        assert abs(a_len - b_len) <= _TOLERANCE, (a_len, b_len)
        assert b_len > scene.natural("b") + 1
        ok_len = scene.lengths(("ok",))[0]
        assert abs(a_len + b_len + ok_len + 2 * 8.0 - 300) <= 2 * _TOLERANCE
    finally:
        scene.close()
    assert not any(constraint.isActive() for constraint in held)


# --- (c) visibility and detachesHiddenViews --------------------------------


def run_visibility_reattach(stack_kind: str, direct: bool) -> None:
    """A weighted child detached by visibility 0 comes back when MustHold is restored."""
    from pyrolyze_appkit.layout import VisibilityPriority

    def items(**b_values):
        return [_label("a", stretch=1), _label("g", "gutter"), _label("b", stretch=2, **b_values)]

    scene = _Scene(f"visibility_{stack_kind}", stack_kind, items(), direct)
    held = []
    try:
        stack = scene.stack
        b = scene.views["b"]
        assert stack.detachesHiddenViews()
        held += _stretch_constraints(stack)
        assert len(held) == 1

        def check_attached():
            assert not any(view is b for view in stack.detachedViews())
            assert b.superview() is stack
            assert not b.isHidden()
            assert stack.visibilityPriorityForView_(b) == VisibilityPriority.must_hold
            assert list(stack.arrangedSubviews()) == [scene.views[key] for key in ("a", "g", "b")]
            assert held[0].isActive()
            gutter = scene.lengths(("g",))[0]
            free = scene.length - gutter
            assert _close_enough(scene.lengths(("a", "b")), [free / 3, 2 * free / 3]), (
                scene.lengths(("a", "g", "b")),
            )
            scene.check_inside(("a", "g", "b"))

        def check_detached():
            assert any(view is b for view in stack.detachedViews())
            assert stack.visibilityPriorityForView_(b) == VisibilityPriority.not_visible
            # Still arranged, and its weight constraint stays active.
            assert any(view is b for view in stack.arrangedSubviews())
            assert held[0].isActive()

        check_attached()

        scene.render(items(visibility=VisibilityPriority.not_visible))
        check_detached()

        # visibility back to None: the backend restores MustHold.
        scene.render(items(visibility=None))
        check_attached()
        assert scene.engine.stack_layouts.child_record(b).applied.get("visibility") is None

        # Detach again, then an explicit MustHold re-attaches it too.
        scene.render(items(visibility=VisibilityPriority.not_visible))
        check_detached()
        scene.render(items(visibility=VisibilityPriority.must_hold))
        check_attached()

        # And leaving the parameter out after a detach restores MustHold as well.
        scene.render(items(visibility=VisibilityPriority.not_visible))
        check_detached()
        scene.render(items())
        check_attached()
        assert held == _stretch_constraints(stack)
    finally:
        scene.close()
    assert not any(constraint.isActive() for constraint in held)


# --- (d) write only when the live value differs ----------------------------


def _read_axis(scene, view, param):
    if param == "hugging":
        return view.contentHuggingPriorityForOrientation_(scene.axis)
    return view.contentCompressionResistancePriorityForOrientation_(scene.axis)


def _write_axis(scene, view, param, value):
    if param == "hugging":
        view.setContentHuggingPriority_forOrientation_(value, scene.axis)
    else:
        view.setContentCompressionResistancePriority_forOrientation_(value, scene.axis)


def run_write_only_on_change(stack_kind: str, param: str, direct: bool) -> None:
    """An application's change to a managed value survives an unchanged rerender."""
    scene = _Scene(
        f"write_{stack_kind}_{param}", stack_kind, [_label("a"), _label("g", "gutter")], direct
    )
    try:
        stack, a, g = scene.stack, scene.views["a"], scene.views["g"]
        original = _read_axis(scene, a, param)
        assert original != 300.0

        scene.render([_label("a", **{param: 300}), _label("g", "gutter")])
        assert _read_axis(scene, a, param) == 300.0

        # The application changes the live value behind the backend's back.
        _write_axis(scene, a, param, 400.0)

        # A rerender that changes a sibling's value, so the stack's apply runs,
        # but leaves a's value at 300: a's live value is not rewritten.
        scene.render([_label("a", **{param: 300}), _label("g", "gutter", spacing_after=3)])
        assert stack.customSpacingAfterView_(g) == 3.0
        assert _read_axis(scene, a, param) == 400.0
        # The same state again.
        scene.render([_label("a", **{param: 300}), _label("g", "gutter", spacing_after=3)])
        assert _read_axis(scene, a, param) == 400.0
        assert scene.engine.stack_layouts.child_record(a).applied[param] == 300

        # A changed value is written.
        scene.render([_label("a", **{param: 350}), _label("g", "gutter", spacing_after=3)])
        assert _read_axis(scene, a, param) == 350.0

        # Removing the parameter restores the original recorded on arrival.
        _write_axis(scene, a, param, 420.0)
        scene.render([_label("a"), _label("g", "gutter", spacing_after=3)])
        assert _read_axis(scene, a, param) == original
        assert scene.engine.stack_layouts.child_record(a) is None
    finally:
        scene.close()


# --- (e) the three-label GravityAreas row ----------------------------------

_HUGGINGS = (249, 250, 490, 491)
_EXPLICIT = (0, 2)
_NAMES = ("Alpha", "Beta", "Gamma")


def run_three_labels(hugging: int, explicit: int, direct: bool) -> None:
    """Alpha, Beta, Gamma weighted 1:1:1 in a 600-point row, spacing 0, one explicit hugging."""
    items = [
        _label(name, stretch=1, hugging=hugging) if index == explicit else _label(name, stretch=1)
        for index, name in enumerate(_NAMES)
    ]
    scene = _Scene(f"three_{hugging}_{explicit}", "row", items, direct)
    try:
        stack = scene.stack
        # The shipped distribution, unchanged by the kinds.
        assert stack.distribution() == -1  # NSStackViewDistributionGravityAreas
        assert stack.spacing() == 0
        for index, name in enumerate(_NAMES):
            live = scene.views[name].contentHuggingPriorityForOrientation_(scene.axis)
            assert live == (float(hugging) if index == explicit else 1.0), (name, live)
        naturals = [scene.natural(name) for name in _NAMES]
        widths = scene.lengths(_NAMES)
        scene.check_inside(_NAMES)
        total = sum(widths)
        if hugging < 250:
            # Equal and filling the row.
            assert _close_enough(widths, [200, 200, 200]), widths
        elif hugging <= 490 or explicit != 0:
            # Equal-ish at the widest natural width; the free space stays empty.
            widest = max(naturals)
            assert _close_enough(widths, [widest] * 3, _LOOSE), (widths, naturals)
            assert total < 600 - 300, widths
            if hugging > 490:
                # The explicit child keeps its natural size.
                assert abs(widths[explicit] - naturals[explicit]) <= _TOLERANCE, (widths, naturals)
        else:
            # Above 490 on the anchor: it keeps its natural size, Beta is tied
            # to it, and Gamma cannot shrink below its own natural width.
            assert abs(widths[0] - naturals[0]) <= _TOLERANCE, (widths, naturals)
            assert abs(widths[1] - widths[0]) <= _LOOSE, widths
            assert abs(widths[2] - naturals[2]) <= _TOLERANCE, (widths, naturals)
            assert total < 600 - 300, widths
    finally:
        scene.close()


def run_all_three_labels(direct: bool) -> None:
    for hugging in _HUGGINGS:
        for explicit in _EXPLICIT:
            run_three_labels(hugging, explicit, direct)


# --- (f) constants ----------------------------------------------------------


def test_layout_constants_match_live_appkit():
    import AppKit

    from pyrolyze_appkit.layout import LayoutPriority, VisibilityPriority

    pairs = [
        (LayoutPriority.required, "NSLayoutPriorityRequired"),
        (LayoutPriority.high, "NSLayoutPriorityDefaultHigh"),
        (LayoutPriority.drag_cannot_resize_window, "NSLayoutPriorityDragThatCannotResizeWindow"),
        (LayoutPriority.low, "NSLayoutPriorityDefaultLow"),
        (VisibilityPriority.must_hold, "NSStackViewVisibilityPriorityMustHold"),
        (VisibilityPriority.detach_only_if_necessary, "NSStackViewVisibilityPriorityDetachOnlyIfNecessary"),
        (VisibilityPriority.not_visible, "NSStackViewVisibilityPriorityNotVisible"),
    ]
    for value, name in pairs:
        assert value == float(getattr(AppKit, name)), name


# --- runners ---------------------------------------------------------------


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_acceptance as scenarios
        scenarios.{call}
    """
    proc = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Direct Mode subprocess failed (rc={proc.returncode})\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )


def test_transactional_compression_beats_weights():
    run_compression_beats_weights(direct=False)


def test_direct_compression_beats_weights():
    _run_direct("run_compression_beats_weights(direct=True)")


def test_transactional_column_containment():
    run_column_containment(direct=False)


def test_direct_column_containment():
    _run_direct("run_column_containment(direct=True)")


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_transactional_visibility_reattach(stack_kind):
    run_visibility_reattach(stack_kind, direct=False)


@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_visibility_reattach(stack_kind):
    _run_direct(f"run_visibility_reattach({stack_kind!r}, direct=True)")


@pytest.mark.parametrize("param", ["hugging", "compression"])
@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_transactional_write_only_on_change(stack_kind, param):
    run_write_only_on_change(stack_kind, param, direct=False)


@pytest.mark.parametrize("param", ["hugging", "compression"])
@pytest.mark.parametrize("stack_kind", ["row", "column"])
def test_direct_write_only_on_change(stack_kind, param):
    _run_direct(f"run_write_only_on_change({stack_kind!r}, {param!r}, direct=True)")


@pytest.mark.parametrize("explicit", _EXPLICIT)
@pytest.mark.parametrize("hugging", _HUGGINGS)
def test_transactional_three_labels(hugging, explicit):
    run_three_labels(hugging, explicit, direct=False)


def test_direct_three_labels():
    _run_direct("run_all_three_labels(direct=True)")
