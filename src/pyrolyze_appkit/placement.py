"""Validation, stack value records and size constraints for AppKit layout mounts.

This module imports nothing from AppKit or PyObjC. Native code works only
through the objects passed in (the stack, its arranged views) and the AppKit
constants the engine passes in, so ordinary imports stay native-cold.
"""

from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
import math
from typing import Any

from frozendict import frozendict

from .layout import LayoutPriority


VIEWS_PARAMS = ("stretch", "hugging", "compression", "spacing_after", "visibility")
SIZE_PROPS = ("min_width", "max_width", "min_height", "max_height")

# Parameter name -> (low, high) inclusive range for the number parameters.
_RANGES = {
    "hugging": (1, 1000),
    "compression": (1, 1000),
    "visibility": (0, 1000),
}

_AXES = (("min_width", "max_width"), ("min_height", "max_height"))


def _is_finite_number(value):
    """True for a non-bool int, or a finite float."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        try:
            return math.isfinite(float(value))
        except OverflowError:
            return False
    return isinstance(value, float) and math.isfinite(value)


def _views_error(name, rule, value, child_kind):
    return ValueError(
        f"views mount parameter {name!r} {rule}, got {value!r} (child kind {child_kind!r})"
    )


def _check_views_param(name, value, child_kind):
    if isinstance(value, bool):
        raise _views_error(name, "must not be a bool", value, child_kind)
    if name == "stretch":
        if not isinstance(value, int) or value < 0:
            raise _views_error(name, "must be an integer of 0 or more", value, child_kind)
        return
    if isinstance(value, float) and not math.isfinite(value):
        raise _views_error(name, "must be a finite number", value, child_kind)
    if name == "spacing_after":
        if not _is_finite_number(value) or value < 0:
            raise _views_error(name, "must be a finite number of 0 or more", value, child_kind)
        return
    low, high = _RANGES[name]
    if not _is_finite_number(value) or not low <= value <= high:
        raise _views_error(name, f"must be between {low} and {high}", value, child_kind)


def validate_views_params(values: Mapping[str, object], *, child_kind: str) -> None:
    """Check the `views` mount parameters of one stack child.

    `None`, or a missing name, is always valid. Every parameter rejects `bool`.
    Names that are not in `VIEWS_PARAMS` are ignored here: core's selector
    check already rejects names the mount point does not declare. Parameters
    are checked in `VIEWS_PARAMS` order, and the first bad one raises
    `ValueError` naming the parameter, the value and `child_kind`.
    """
    for name in VIEWS_PARAMS:
        value = values.get(name)
        if value is None:
            continue
        _check_views_param(name, value, child_kind)


def _check_size_value(name, value):
    if isinstance(value, bool):
        raise ValueError(f"size prop {name!r} must not be a bool, got {value!r}")
    if not _is_finite_number(value) or value < 0:
        raise ValueError(
            f"size prop {name!r} must be a finite number of 0 or more, got {value!r}"
        )
    return float(value)


def merge_size_props(
    current: Mapping[str, float], changes: Mapping[str, object]
) -> dict[str, float]:
    """Merge sparse size prop changes into `current` and validate the result.

    A change of `None` removes that prop. Any other value must be a non-bool
    finite number of 0 or more, stored as a float. A key that is not in
    `SIZE_PROPS` raises `ValueError`; callers pass only size props. The merged
    set is checked so that a minimum is never greater than the maximum on the
    same axis. Neither input is mutated; the merged set is a new dict.
    """
    merged = dict(current)
    for name, value in changes.items():
        if name not in SIZE_PROPS:
            raise ValueError(
                f"{name!r} is not a size prop; expected one of {', '.join(SIZE_PROPS)}"
            )
        if value is None:
            merged.pop(name, None)
            continue
        merged[name] = _check_size_value(name, value)
    for low_name, high_name in _AXES:
        low = merged.get(low_name)
        high = merged.get(high_name)
        if low is not None and high is not None and low > high:
            raise ValueError(
                f"size prop {low_name!r} ({low!r}) must not be greater than "
                f"{high_name!r} ({high!r})"
            )
    return merged


# The native values step 3 manages, in write order. Hugging and compression
# act on the child along the stack axis; spacing and visibility on the stack.
_AXIS_VALUES = ("hugging", "compression")
_STACK_VALUES = ("spacing_after", "visibility")
_MANAGED_VALUES = (*_AXIS_VALUES, *_STACK_VALUES)


@dataclass(slots=True)
class _ChildLayout:
    """What the backend changed on one arranged child of one stack."""

    view: object  # the native child, held for identity
    original_hugging: float | None = None  # axis value before the backend first set it
    original_compression: float | None = None
    applied: frozendict[str, Any] = frozendict()  # effective values last applied


@dataclass(slots=True)
class _StackLayout:
    stack: object  # the native stack, held for identity
    children: dict[int, _ChildLayout] = field(default_factory=dict)  # id(child) -> record
    stretch: tuple[tuple[object, int], ...] = ()  # (child view, weight) in arranged order
    stretch_constraints: tuple[object, ...] = ()
    # Set when a weighted child arrives, leaves or changes weight; the stretch
    # step (``apply_stretch``) rebuilds the weight constraints and clears it.
    stretch_dirty: bool = False


@dataclass(frozen=True, slots=True)
class StackDefaults:
    """The AppKit values that mean "unmanaged" for spacing and visibility.

    The engine reads them from AppKit (``NSStackViewSpacingUseDefault`` and
    ``NSStackViewVisibilityPriorityMustHold``) and passes them in.
    """

    spacing_after: float
    visibility: float


def effective_stack_values(values: Mapping[str, object]) -> frozendict[str, Any]:
    """Map one child's ``views`` parameters to the native values they manage.

    A name missing from the result is unmanaged. Axis hugging is ``hugging``
    if set, else 1 when ``stretch`` is positive. ``stretch`` is kept only when
    positive, as the child's weight.
    """
    effective: dict[str, Any] = {}
    stretch = values.get("stretch")
    hugging = values.get("hugging")
    if hugging is not None:
        effective["hugging"] = float(hugging)
    elif stretch:
        effective["hugging"] = 1.0
    for name in ("compression", "spacing_after", "visibility"):
        value = values.get(name)
        if value is not None:
            effective[name] = float(value)
    if stretch:
        effective["stretch"] = int(stretch)
    return frozendict(effective)


class StackLayouts:
    """Every stack's ``_StackLayout``, keyed by ``id(stack)``.

    A reverse index maps ``id(child)`` to the stack record holding its child
    record, so disposing a view finds its record without scanning every
    stack. Every lookup checks the held native object, so a reused ``id``
    never matches a stale record.
    """

    def __init__(self) -> None:
        self._stacks: dict[int, _StackLayout] = {}
        self._owners: dict[int, _StackLayout] = {}

    def __len__(self) -> int:
        """The number of stack and child records held."""
        return len(self._stacks) + len(self._owners)

    def stack_record(self, stack: object) -> _StackLayout | None:
        record = self._stacks.get(id(stack))
        return record if record is not None and record.stack is stack else None

    def child_record(self, view: object) -> _ChildLayout | None:
        owner = self._owners.get(id(view))
        if owner is None:
            return None
        record = owner.children.get(id(view))
        return record if record is not None and record.view is view else None

    def ensure(self, stack: object) -> _StackLayout:
        record = self.stack_record(stack)
        if record is None:
            record = _StackLayout(stack)
            self._stacks[id(stack)] = record
        return record

    def discard_if_empty(self, layout: _StackLayout) -> None:
        """Drop a stack record that holds nothing the backend must undo."""
        if layout.children or layout.stretch_constraints or layout.stretch_dirty:
            return
        if self._stacks.get(id(layout.stack)) is layout:
            del self._stacks[id(layout.stack)]

    def _set_child(self, layout: _StackLayout, record: _ChildLayout) -> None:
        layout.children[id(record.view)] = record
        self._owners[id(record.view)] = layout

    def _drop_child(self, layout: _StackLayout, key: int) -> None:
        record = layout.children.pop(key)
        if "stretch" in record.applied:
            layout.stretch_dirty = True
        if self._owners.get(key) is layout:
            del self._owners[key]

    def drop_view(self, native: object) -> _StackLayout | None:
        """Forget every record for ``native``; nothing is restored on it.

        Drops the child record of ``native``, marking its stack's stretch set
        dirty if it had a weight, and the stack record if ``native`` is a
        stack, with the child records it held. Returns that dropped stack
        record, so the caller can deactivate its weight constraints.
        """
        if self.child_record(native) is not None:
            self._drop_child(self._owners[id(native)], id(native))
        layout = self.stack_record(native)
        if layout is None:
            return None
        del self._stacks[id(native)]
        for key in list(layout.children):
            self._drop_child(layout, key)
        return layout

    def clear(self) -> None:
        self._stacks.clear()
        self._owners.clear()


def _same(live: float, value: float) -> bool:
    # AppKit stores priorities as 32-bit floats, so 20.1 reads back slightly off.
    return math.isclose(live, value, rel_tol=1e-6, abs_tol=1e-6)


def _read(stack, view, name, axis):
    if name == "hugging":
        return view.contentHuggingPriorityForOrientation_(axis)
    if name == "compression":
        return view.contentCompressionResistancePriorityForOrientation_(axis)
    if name == "spacing_after":
        # Valid only for an arranged view; every recorded child is arranged.
        return stack.customSpacingAfterView_(view)
    return stack.visibilityPriorityForView_(view)


def _write(stack, view, name, axis, value):
    """Write ``value`` unless the live native value already matches."""
    if _same(_read(stack, view, name, axis), value):
        return
    if name == "hugging":
        view.setContentHuggingPriority_forOrientation_(value, axis)
    elif name == "compression":
        view.setContentCompressionResistancePriority_forOrientation_(value, axis)
    elif name == "spacing_after":
        stack.setCustomSpacing_afterView_(value, view)
    else:
        stack.setVisibilityPriority_forView_(value, view)


def apply_stack_values(
    layouts: StackLayouts,
    stack: object,
    entries: Iterable[tuple[object, Mapping[str, object]]],
    *,
    placement_changed: bool,
    defaults: Callable[[], StackDefaults],
    defers_axis_arrival: Callable[[object, str, float], bool] = lambda view, name, value: False,
) -> _StackLayout:
    """Run steps 2 to 4 of a stack's apply; return its (possibly new) record.

    ``entries`` holds each arranged child view, in arranged order, with its
    ``views`` mount values. Step 2 drops the records of departed children;
    nothing is restored on them. Step 3 writes the effective values of each
    child: hugging and compression originals are read and recorded before the
    first write, and a value that stops being managed is restored (the
    original, or ``defaults()`` for spacing and visibility). Step 4, when
    ``placement_changed``, writes managed spacing and visibility back where
    AppKit reset them. The stack axis is ``stack.orientation()``.

    ``defers_axis_arrival(view, name, value)`` is the Direct remount hook: it
    is asked when hugging or compression (``name``) is about to arrive on
    ``view`` with effective ``value``. When it returns true, step 3 neither
    records nor writes that value; the engine runs the arrival with
    ``arrive_axis_value`` after ``on_mount``. The caller decides when the
    record can be discarded (after the stretch and size steps).
    """
    entries = list(entries)
    layout = layouts.ensure(stack)
    axis = stack.orientation()

    # Step 2: departures.
    arranged = {id(view): view for view, _values in entries}
    for key, record in list(layout.children.items()):
        if arranged.get(key) is not record.view:
            layouts._drop_child(layout, key)

    # Step 3: arrivals and changes.
    for view, values in entries:
        effective = effective_stack_values(values)
        record = layout.children.get(id(view))
        if record is None:
            if not effective:
                continue
            record = _ChildLayout(view)
        applied = dict(record.applied)
        for name in _MANAGED_VALUES:
            old, new = record.applied.get(name), effective.get(name)
            if new is None:
                if old is not None:
                    if name in _AXIS_VALUES:
                        original = getattr(record, f"original_{name}")
                        _write(stack, view, name, axis, original)
                        setattr(record, f"original_{name}", None)
                    else:
                        _write(stack, view, name, axis, getattr(defaults(), name))
                    del applied[name]
                continue
            if old is None:
                if name in _AXIS_VALUES:
                    if defers_axis_arrival(view, name, new):
                        continue
                    setattr(record, f"original_{name}", _read(stack, view, name, axis))
                _write(stack, view, name, axis, new)
            elif old != new:
                _write(stack, view, name, axis, new)
            applied[name] = new
        if record.applied.get("stretch") != effective.get("stretch"):
            layout.stretch_dirty = True
        if "stretch" in effective:
            applied["stretch"] = effective["stretch"]
        else:
            applied.pop("stretch", None)
        record.applied = frozendict(applied)
        if record.applied:
            layouts._set_child(layout, record)
        elif id(view) in layout.children:
            layouts._drop_child(layout, id(view))

    # Step 4: re-assert spacing and visibility the reorder reset.
    if placement_changed:
        for record in layout.children.values():
            for name in _STACK_VALUES:
                value = record.applied.get(name)
                if value is not None:
                    _write(stack, record.view, name, axis, value)
    return layout


def arrive_axis_value(layouts: StackLayouts, stack: object, view: object, name: str, value: float) -> None:
    """Run step 3's arrival of a hugging or compression value it deferred.

    Reads the live value of ``view`` as the original, then writes ``value`` if
    the live value differs. A value already applied (a later apply ran the
    arrival) is left alone, so the original is never the backend's own value.
    """
    layout = layouts.ensure(stack)
    record = layout.children.get(id(view))
    if record is None or record.view is not view:
        record = _ChildLayout(view)
    if name in record.applied:
        return
    axis = stack.orientation()
    setattr(record, f"original_{name}", _read(stack, view, name, axis))
    _write(stack, view, name, axis, value)
    record.applied = frozendict({**record.applied, name: value})
    layouts._set_child(layout, record)


# Weight constraints sit below 500 so they only share out free space:
# compression resistance and the window's size both win over them.
_STRETCH_PRIORITY = LayoutPriority.drag_cannot_resize_window
_STRETCH_IDENTIFIER = "pyrolyze.stack.stretch"


def _weighted_pairs(layout: _StackLayout, arranged: Iterable[object]) -> tuple[tuple[object, int], ...]:
    """The (child view, weight) pairs of the weighted children, in arranged order."""
    pairs = []
    for view in arranged:
        record = layout.children.get(id(view))
        if record is None or record.view is not view:
            continue
        weight = record.applied.get("stretch")
        if weight:
            pairs.append((view, weight))
    return tuple(pairs)


def _same_pairs(old: tuple[tuple[object, int], ...], new: tuple[tuple[object, int], ...]) -> bool:
    return len(old) == len(new) and all(
        old_view is new_view and old_weight == new_weight
        for (old_view, old_weight), (new_view, new_weight) in zip(old, new)
    )


def deactivate_stretch(layout: _StackLayout) -> None:
    """Deactivate the stack's weight constraints and forget them."""
    for constraint in layout.stretch_constraints:
        if constraint.isActive():
            constraint.setActive_(False)
    layout.stretch_constraints = ()
    layout.stretch = ()


def apply_stretch(layout: _StackLayout, arranged: Iterable[object]) -> None:
    """Step 5 of a stack's apply: rebuild the weight constraints if needed.

    ``arranged`` holds the stack's arranged child views in order. The weighted
    children c1 to ck get ``ci.dim == c1.dim * (wi / w1)`` for each ci after
    c1, where ``dim`` is the width anchor for a horizontal stack and the
    height anchor for a vertical one. The set is rebuilt as a unit, all old
    constraints deactivated and the new ones activated, when it is marked
    dirty or the weighted pairs changed; otherwise nothing is touched.
    """
    pairs = _weighted_pairs(layout, arranged)
    if not layout.stretch_dirty and _same_pairs(layout.stretch, pairs):
        return
    deactivate_stretch(layout)
    layout.stretch_dirty = False
    if len(pairs) < 2:
        layout.stretch = pairs
        return
    anchor_name = "widthAnchor" if layout.stack.orientation() == 0 else "heightAnchor"
    (first, first_weight), rest = pairs[0], pairs[1:]
    first_anchor = getattr(first, anchor_name)()
    constraints = []
    for view, weight in rest:
        constraint = getattr(view, anchor_name)().constraintEqualToAnchor_multiplier_(
            first_anchor, weight / first_weight
        )
        constraint.setPriority_(_STRETCH_PRIORITY)
        constraint.setIdentifier_(_STRETCH_IDENTIFIER)
        constraints.append(constraint)
    for constraint in constraints:
        constraint.setActive_(True)
    layout.stretch = pairs
    layout.stretch_constraints = tuple(constraints)


# Size prop -> (anchor getter, constraint factory on that anchor).
_SIZE_CONSTRAINTS = {
    "min_width": ("widthAnchor", "constraintGreaterThanOrEqualToConstant_"),
    "max_width": ("widthAnchor", "constraintLessThanOrEqualToConstant_"),
    "min_height": ("heightAnchor", "constraintGreaterThanOrEqualToConstant_"),
    "max_height": ("heightAnchor", "constraintLessThanOrEqualToConstant_"),
}
# Size constraints are required (NSLayoutPriorityRequired).
_SIZE_PRIORITY = 1000.0
_SIZE_IDENTIFIER = "pyrolyze.size."


@dataclass(slots=True)
class _SizeLayout:
    view: object  # the native view, held for identity
    values: dict[str, float] = field(default_factory=dict)  # the set size props
    # Prop name -> constraint, created on first activation and held by reference.
    constraints: dict[str, object] = field(default_factory=dict)


def _activate_size_constraints(record: _SizeLayout) -> None:
    """Create, update and activate a constraint for every recorded value."""
    for name, value in record.values.items():
        constraint = record.constraints.get(name)
        if constraint is None:
            anchor_name, factory = _SIZE_CONSTRAINTS[name]
            constraint = getattr(getattr(record.view, anchor_name)(), factory)(value)
            constraint.setPriority_(_SIZE_PRIORITY)
            constraint.setIdentifier_(_SIZE_IDENTIFIER + name)
            record.constraints[name] = constraint
        elif constraint.constant() != value:
            constraint.setConstant_(value)
        if not constraint.isActive():
            constraint.setActive_(True)


def _deactivate_size_constraints(record: _SizeLayout) -> None:
    for constraint in record.constraints.values():
        if constraint.isActive():
            constraint.setActive_(False)


class SizeLayouts:
    """Every view's ``_SizeLayout``, keyed by ``id(view)``.

    A record holds the view's set size props and the constraints the backend
    created for them. The constraints exist and are active only while the
    view is arranged in a stack; the engine says whether it is. Every lookup
    checks the held view, so a reused ``id`` never matches a stale record.
    The backend only ever activates or deactivates the constraints it holds;
    it never changes ``translatesAutoresizingMaskIntoConstraints``.
    """

    def __init__(self) -> None:
        self._records: dict[int, _SizeLayout] = {}

    def __len__(self) -> int:
        return len(self._records)

    def record(self, view: object) -> _SizeLayout | None:
        record = self._records.get(id(view))
        return record if record is not None and record.view is view else None

    def merged(self, view: object, changes: Mapping[str, object]) -> dict[str, float]:
        """Merge ``changes`` into the view's recorded values and validate.

        Raises ``ValueError`` before anything is recorded or changed.
        """
        record = self.record(view)
        return merge_size_props({} if record is None else record.values, changes)

    def set_values(self, view: object, values: Mapping[str, float], *, arranged: bool) -> None:
        """Record ``values`` (already merged and validated) for ``view``.

        A prop that is no longer set has its constraint deactivated and
        dropped. When ``arranged``, the remaining constraints are created,
        updated and activated at once; otherwise only the record changes.
        """
        record = self.record(view)
        if record is None:
            if not values:
                return
            record = _SizeLayout(view)
            self._records[id(view)] = record
        for name in [name for name in record.constraints if name not in values]:
            constraint = record.constraints.pop(name)
            if constraint.isActive():
                constraint.setActive_(False)
        record.values = dict(values)
        if not record.values:
            del self._records[id(view)]
            return
        if arranged:
            _activate_size_constraints(record)

    def apply_stack(self, arranged: Iterable[object], removed: Iterable[object] | None) -> None:
        """Step 6 of a stack's apply.

        Activates the size constraints of every ``arranged`` view that has a
        record, and deactivates those of the ``removed`` views (``None`` when
        placement did not change). Records stay until the view is disposed.
        """
        for view in removed or ():
            record = self.record(view)
            if record is not None:
                _deactivate_size_constraints(record)
        for view in arranged:
            record = self.record(view)
            if record is not None:
                _activate_size_constraints(record)

    def drop_view(self, view: object) -> None:
        """Deactivate the view's size constraints and forget its record."""
        record = self.record(view)
        if record is None:
            return
        del self._records[id(view)]
        _deactivate_size_constraints(record)

    def clear(self) -> None:
        self._records.clear()
