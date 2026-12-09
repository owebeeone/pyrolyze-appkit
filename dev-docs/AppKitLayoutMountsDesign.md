# AppKit Layout Mounts Design

**Status:** Design, not yet reviewed. Nothing here is implemented, and this
document does not authorize implementation. Two parts need separate approval:

- the core PyRolyze hook ([Core: mount value hook](#core-mount-value-hook)),
  which changes shared engine behavior in `pyrolyze` and needs the core
  owner's agreement and its own review there;
- the AppKit stack parameters and size props, which need a family plan and
  checkpoint under the [backend plan](AppKitNativeBackendPlan.md).

**Requested by:** the project owner, 2026-12-10: "Create a detailed design doc
for the appkit mount change." It builds on the
[layout mounts analysis](AppKitLayoutMounts.md), which chose which layout
behaviors become mount parameters.

## Scope

In scope:

- A backend hook in core PyRolyze that reports per-child mount value changes,
  in Transactional and Direct Mode.
- The `views` mount parameters of the `row` and `column` kinds (`NSStackView`):
  `stretch`, `hugging`, `compression`, `spacing_after`, `visibility`.
- Size props on AppKit views (`min_width`, `max_width`, `min_height`,
  `max_height`), which the stretch layouts depend on.
- Catalog and generation changes that publish these parameters and props.

Out of scope, each needing its own design:

- `split` (`NSSplitView`) and `grid` (`NSGridView`). They are new kinds outside
  the starter catalog. [Later containers](#later-containers) shows how they
  would use the same hook, so this design does not close them off.
- Moving Qt's stretch handling onto the hook. Qt keeps its current behavior.
- A layout vocabulary shared across backends.

Components this design would change: `pyrolyze` (the engine and the generic test
backend) and `pyrolyze-appkit`. `pyrolyze-qt6`, `pyrolyze-tk` and
`pyrolyze-dearpygui` are reference only, and their behavior must not change.

## Author View

The file compare layout: two editors share the width equally, and a 46-point
gutter keeps its width.

```python
#@pyrolyze
from pyrolyze.api import mount, pyrolyze
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


@pyrolyze
def compare(left, right) -> None:
    with AK.row(spacing=0):
        with mount(AK.mounts.views(stretch=1)):
            editor(left)
        gutter()                       # AK.view(min_width=46, max_width=46)
        with mount(AK.mounts.views(stretch=1)):
            editor(right)
```

Other uses:

```python
with AK.column():
    with mount(AK.mounts.views(stretch=2)):
        log_view()                     # gets two thirds of the free height
    with mount(AK.mounts.views(stretch=1)):
        preview()
    with mount(AK.mounts.views(spacing_after=24)):
        toolbar()                      # 24 points before the next child
    with mount(AK.mounts.views(visibility=Priority.detach_only_if_necessary)):
        hint_label()                   # dropped first when the window is short
```

A child with no `mount(...)` selector, or a selector without parameters, keeps
the stack's default behavior. Changing a parameter from one render to the next
updates the retained child in place. It never remounts the child.

## Stack Parameters

Every parameter is non-keyed and defaults to `None`. `None`, or leaving the
parameter out, means "the backend does not manage this", which is not the same
as "set it to AppKit's default". Selector values that do not name a parameter
of the `views` mount point are rejected by core's existing selector check.

| Parameter | Type | Valid values | Native effect |
| --- | --- | --- | --- |
| `stretch` | `int \| None` | an integer of at least 1, not `bool` | This child takes free space along the stack axis in proportion to its weight among the siblings that have a weight. See [Stretch](#stretch). |
| `hugging` | `float \| None` | 1 to 1000 | `setContentHuggingPriority:forOrientation:` along the stack axis |
| `compression` | `float \| None` | 1 to 1000 | `setContentCompressionResistancePriority:forOrientation:` along the stack axis |
| `spacing_after` | `float \| None` | a finite number, 0 or more | `setCustomSpacing:afterView:` on the stack |
| `visibility` | `float \| None` | 0 to 1000 | `setVisibilityPriority:forView:` on the stack |

The stack axis is horizontal for `row` and vertical for `column`. Orientation
belongs to the kind, not to a prop, so a child's axis cannot change while it is
mounted.

### Named priorities

A new hand-written module, `pyrolyze_appkit.layout`, exports a `Priority` class
whose attributes are the AppKit constants as floats. It is a plain namespace of
numbers, not an enum, so it falls outside the repository's enum rule:

| Name | Value | AppKit constant |
| --- | --- | --- |
| `Priority.required` | 1000 | `NSLayoutPriorityRequired` |
| `Priority.high` | 750 | `NSLayoutPriorityDefaultHigh` |
| `Priority.drag_cannot_resize_window` | 490 | `NSLayoutPriorityDragThatCannotResizeWindow` |
| `Priority.low` | 250 | `NSLayoutPriorityDefaultLow` |
| `Priority.must_hold` | 1000 | `NSStackViewVisibilityPriorityMustHold` |
| `Priority.detach_only_if_necessary` | 900 | `NSStackViewVisibilityPriorityDetachOnlyIfNecessary` |
| `Priority.not_visible` | 0 | `NSStackViewVisibilityPriorityNotVisible` |

The module imports nothing from AppKit, because ordinary package imports must
stay AppKit-free. A native test checks each value against the live AppKit
constant.

### Validation

The AppKit engine validates every value for a parent before it changes anything
natively for that parent. A bad value raises `ValueError` naming the parameter,
the value and the child's kind, for example
`views mount parameter 'hugging' must be between 1 and 1000, got 0 (child kind 'label')`.
The error takes the engine's ordinary failure path: Transactional Mode keeps
the old UI, and Direct Mode treats it as a native fault.

## Size Props

All AppKit view kinds gain four props: `min_width`, `max_width`, `min_height`
and `max_height`, each `float | None`, with `None` meaning no constraint. They
are props on the child because they hold in every container, as Qt's
`minimumWidth` does.

Each set value becomes one backend-owned constraint on the view: a width anchor
`>=` the value for `min_width`, `<=` the value for `max_width`, and the same for
height. Each has priority `Required` and an identifier from
[Constraint ownership](#constraint-ownership). Setting both `min_width` and
`max_width` to the same value fixes the width. A minimum greater than the
maximum is a `ValueError`.

When a constraint is first added, the view's
`translatesAutoresizingMaskIntoConstraints` is turned off. Arranged subviews of
a stack already have it off (checked below). The size constraints are removed
when the prop goes back to `None` and when the view is disposed.

The specs declare these props with no native setter (`setter_kind=None`), so
core's prop application skips them. The AppKit engine applies them in its
existing `_apply_mount_props` (creation) and an `_apply_changed_props` override
(updates), before delegating the rest to core.

## Stretch

AppKit's `NSStackView` has no stretch factors, so the backend builds them from
constraints:

1. **Weight constraints.** Take the stack's weighted children in arranged
   order, c1 to ck, with weights w1 to wk. For each ci after c1, add the
   constraint `ci.dim == c1.dim * (wi / w1)`, where `dim` is the width anchor
   for a row and the height anchor for a column. The priority is 749, one
   below `DefaultHigh`, so a child's default compression resistance (750) wins
   when the stack is squeezed. With only one weighted child there are no
   weight constraints.
2. **Hugging.** A weighted child whose `hugging` parameter is `None` gets axis
   hugging 1, so it can grow beyond its intrinsic size. An explicit `hugging`
   value wins.

Children without a weight keep their intrinsic size or their size props. This
matches Qt, where a stretch of 0 means the widget does not take extra space.

The stretch set of a stack is rebuilt in one pass whenever the set of weighted
children or any weight changes. All of the stack's old weight constraints are
deactivated and the new ones activated. A reorder alone needs no rebuild: the
constraints are relative to c1 and stay correct whatever the order.

**Distribution.** `NSStackView` defaults to `GravityAreas` distribution, not
`Fill`, and the `row` and `column` kinds do not change it today. The native
probe below shows the weights hold under both distributions once the weighted
children's hugging is lowered. This design therefore does not change the
distribution. Whether `row` and `column` should default to `Fill` is a separate
question (see [Findings](#findings-outside-this-design)).

## Core: Mount Value Hook

### Problem

A backend that stores mount values natively has to apply a changed value, and
undo it when the value or the child goes away. Today it can only do that inside
`_apply_child_mount_states`, which:

- is fully replaced by the AppKit engine, which returns early when the arranged
  order is unchanged, so a value change on a retained child is lost;
- receives `MountState` groups, not a per-child difference, so every backend
  would have to recompute which child's values changed;
- is never told that a child left because its parent was disposed or
  replaced.

### What core has today

Every reconciliation of a parent's children ends in `_apply_child_mount_states`,
from one of three call sites in `pyrolyze/src/pyrolyze/backends/mountable_engine.py`:

| Call site | Mode | Removed children at call time |
| --- | --- | --- |
| `_mount_children_in_frame` | Transactional | Their `on_unmount` has run. They are disposed straight after the call. |
| `_try_incremental_mount_children` | Transactional | None. This path only runs when the children are the same nodes. |
| `direct_sync_children` | Direct | Already released through `engine.unmount`. Direct Mode releases dropped children before it syncs the parent. |

Each site already has the old and new child attachments, as tuples of
`(mountable, slot_id, mount_point, values)`. The values are the child's own
values, the same ones `mount_values_for` returns.

A node is replaced in `_replace_node_mountable`, and a subtree disposed in
`_dispose_node_subtree`. Both run in both modes. After a replacement, the parent
always re-syncs in the same pass, because the parent's reconcile drives the
child's update in Transactional Mode and Direct Mode calls `_sync_native_parent`
from `after_swap`. The new mountable therefore always shows up in the parent's
next attachments.

### Interface

Two methods on `MountableEngine`. Both do nothing by default.

```python
@dataclass(frozen=True, slots=True)
class MountValueChange:
    """One child whose mount values arrived, changed or left a parent."""

    child: object                              # the native child
    old_mount_point: MountPointSpec | None     # None: the child arrived
    old_values: frozendict[str, Any]           # empty when it arrived
    new_mount_point: MountPointSpec | None     # None: the child left
    new_values: frozendict[str, Any]           # empty when it left
    released: bool                             # the child is being or has been released


class MountableEngine:
    def _mount_values_changed(
        self,
        parent: object,
        changes: Sequence[MountValueChange],
        children: Sequence[object],            # the parent's native children, final order
        order_changed: bool,
    ) -> None:
        """Called after the parent's children are placed; see the design doc."""

    def _mount_parent_released(self, parent: object) -> None:
        """Called once before ``parent``'s native object is disposed or replaced."""
```

`MountValueChange` lives in `pyrolyze.backends.mounts` with `MountState`. Both
methods are private backend seams, like `_apply_child_mount_states`, not public
API.

### Computing the changes

A shared helper takes the old and new attachments for one parent:

1. Index both lists by `id(mountable)`. A child is identified by its native
   object, so a replaced child appears as one departure and one arrival.
2. For each child in either list, compare `(mount_point, values)`. A child is
   reported when they differ **and** at least one side has non-empty values.
   A child that arrives or leaves with no values is not reported, because
   there is nothing to apply or undo.
3. `order_changed` is true when the sequence of mountables differs.
4. `children` is the new sequence of mountables.
5. `released` is true for a departing child that core is releasing: one in the
   call site's removed set, or one the engine no longer tracks as live
   (`_event_nodes` has no node whose mountable is the child). It is always
   false for an arriving or changing child.

The hook is called when there is at least one change or `order_changed` is
true. When `_same_child_attachments` finds nothing changed, no call is made, so
an unchanged update costs nothing extra.

If a backend does not override `_mount_values_changed`, core skips the
computation entirely. It checks once, at engine construction, whether the
method is overridden. Qt, Tk and DearPyGui therefore pay nothing.

### Call sites

| Site | When the hook runs |
| --- | --- |
| `_mount_children_in_frame` | Straight after `_apply_child_mount_states`, before the removed children are disposed. Removed children are reported with `released=True`. |
| `_try_incremental_mount_children` | Straight after `_apply_child_mount_states`, when the attachments changed. |
| `direct_sync_children` | Straight after `_apply_child_mount_states`. Dropped children were released before the sync, so they are reported with `released=True`. |
| `_dispose_node_subtree` | `_mount_parent_released(node.mountable)` runs after the node's children are disposed and before the node itself. |
| `_replace_node_mountable` | `_mount_parent_released(old_mountable)` runs after the old children are disposed and before the old mountable is disposed or deferred. |

The core helper runs at all three child sites. It is not inside the
overridable `_apply_child_mount_states`, so a backend that replaces that method
still gets the hook.

### Ordering rules

1. For one parent, children are placed first (`_apply_child_mount_states`),
   then `_mount_values_changed` runs, so a backend sees the final native order.
2. A disposed parent's children are not reported as departures one by one.
   `_mount_parent_released` covers them all. The children go with the parent,
   so there is nothing to restore on them.
3. `_mount_parent_released` runs at most once per native parent object.
4. A native child is never moved between parents within one update today: a
   different parent means a different call site and a new native object. If
   that ever changes, the departure from the old parent must be delivered
   before the arrival at the new one. A core test asserts the current
   invariant, so a change to it fails loudly.

### Errors

A hook that raises propagates like an error from `_apply_child_mount_states`.
In Transactional Mode, the reconcile fails and the root follows the existing
native-failure path. In Direct Mode, `_sync_native_parent` already wraps the
call as a native fault, which retires the root. The hook does not collect
errors for lifecycle-handler reporting, because it is a native operation and
not a user handler.

### Cost

On the default path the cost is one attribute check per reconcile. For a
backend that overrides the hook, the diff is linear in the parent's child count
and runs only when the attachments changed.

## AppKit: Applying The Values

A new module, `pyrolyze_appkit/placement.py`, holds the stack value logic. The
backend plan already reserves that module for view attachment and
backend-owned constraints. `_AppKitEngine` overrides the two hooks and
delegates to it. The early return in `_apply_child_mount_states` stays, because
values no longer depend on that method.

### Records

```python
@dataclass(slots=True)
class _ChildLayout:
    """What the backend changed on one arranged child of one stack."""

    original_hugging: float | None = None        # axis hugging before the backend first set it
    original_compression: float | None = None
    original_spacing_after: float | None = None  # read from the stack before first set
    original_visibility: float | None = None
    applied: frozendict[str, Any] = frozendict() # effective values last applied


@dataclass(slots=True)
class _StackLayout:
    children: dict[int, _ChildLayout]            # id(child) -> record
    stretch: tuple[tuple[int, int], ...] = ()    # (id(child), weight) in arranged order
    stretch_constraints: tuple[object, ...] = ()
```

`_AppKitEngine` keeps `dict[int, _StackLayout]` keyed by `id(stack)`. Size
constraints are kept separately per view, because they belong to the view and
not to a stack.

### Effective values

For each child, the parameters map to effective native values:

| Native value | Effective value |
| --- | --- |
| axis hugging | `hugging` if set, else 1 if `stretch` is set, else unmanaged |
| axis compression | `compression` if set, else unmanaged |
| custom spacing after | `spacing_after` if set, else unmanaged |
| visibility priority | `visibility` if set, else unmanaged |
| stretch weight | `stretch` if set, else not weighted |

### `_mount_values_changed` for a stack

1. Validate the new values of every reported change. Raise before any native
   change if one is invalid.
2. For each departure (`new_mount_point is None`):
   - If `released` is false, restore the axis hugging and compression from the
     record. Do not restore spacing or visibility: AppKit already reset them
     when the view left the stack (checked below).
   - Drop the child's record. Mark the stretch set dirty if the child had a
     weight.
3. For each arrival or change, work out the effective values. For each native
   value that becomes managed, read and record the current native value before
   the first write. For each that stays managed with a new value, write it,
   skipping the call when the native value already matches. For each that
   stops being managed, restore the recorded original, using
   `NSStackViewSpacingUseDefault` and `MustHold` as the originals the stack
   reports for spacing and visibility.
4. If the stretch set is dirty, or the weighted `(child, weight)` pairs differ
   from the stored ones, rebuild the stack's weight constraints as described
   in [Stretch](#stretch).

`order_changed` needs no work for a stack, because nothing is stored by index.

### `_mount_parent_released`

Deactivate the stack's weight constraints if they are still active, and drop
its `_StackLayout`. For any view, drop its size-constraint records. AppKit
removes constraints that involve a view when the view leaves its superview, so
deactivation is for the backend's own bookkeeping and for views not yet
removed.

### Constraint ownership

Every constraint the backend creates gets an identifier starting with
`pyrolyze.`:

| Constraint | Identifier |
| --- | --- |
| Weight constraint | `pyrolyze.stack.stretch` |
| Size constraint | `pyrolyze.size.min_width`, `pyrolyze.size.max_width`, `pyrolyze.size.min_height`, `pyrolyze.size.max_height` |

The backend holds a reference to each constraint it activates and only ever
deactivates those references. It never searches for constraints by
identifier and never touches a constraint it did not create. The identifiers
are for debugging and for tests that assert no backend constraints are left
behind.

### Replacement and disposal

- **A child is replaced** (a remount): the parent's next sync reports the old
  native child as a departure with `released=True`, so the backend drops its
  record without restoring, and the new child as an arrival with the same
  values, which are applied to it. `_capture_native_placement` and
  `_restore_native_placement` stay as they are.
- **A child is removed:** it is reported as a departure with `released=True`.
  The record is dropped and the stretch set rebuilt.
- **A stack is disposed or replaced:** `_mount_parent_released` drops the
  whole record.
- **Host teardown:** `NativeAppKitHost._clear_native_tree` runs
  `engine.unmount` and then `dispose_all`, which disposes every native object
  it tracks directly. `dispose_all` also clears the stack and size records, so
  nothing leaks into a rebuilt tree, even after a partial failure.

All of this runs on the main thread, inside the engine's operation scope.

## Catalog And Generation

- In `_proof_manifest.py`, the `views` mount point of `row` and `column` gains
  five `MountParamSpec` entries, each `keyed=False` with `default_repr='None'`
  and the annotations from the table above. Core's selector check requires a
  default for every parameter the author leaves out, and `None` provides it.
  `view` keeps a `views` mount point with no parameters.
- Every view kind gains the four size props, as `UiPropSpec` entries with
  `PropMode.CREATE_UPDATE`, annotation `float | None`, and no setter.
- `_curated_generation.py` adds `MountParamSpec` to its closed descriptor
  vocabulary, so `_literal` can emit it. The generated `mounts` class stays as
  `MountSelector.named('views')`, as in Qt's generated library.
- The size props appear in the generated method signatures like any other
  prop.

The analysis asked for selectors that show their parameters in generated
signatures. Core's `MountSelector` is untyped and Qt's selectors are untyped
too, so that is not part of this design. It is listed under
[Findings](#findings-outside-this-design).

## Native Facts Checked

These were checked on macOS 26.6.2 with PyObjC 12.2.2, using headless
`NSStackView` layouts (`layoutSubtreeIfNeeded`) with no window:

| Fact | Result |
| --- | --- |
| Hugging and compression accessors on `NSView`, per orientation | Present |
| `NSView` default hugging and compression resistance | 250 and 750 on both axes. A label has 251 hugging. |
| Stack per-view spacing and visibility accessors | Present |
| Default custom spacing for an arranged view | `NSStackViewSpacingUseDefault` (`FLT_MAX`) |
| Default visibility priority | 1000 (`MustHold`) |
| Default stack distribution | `GravityAreas` (-1) |
| Custom spacing and visibility after the view leaves the stack and returns | Reset to the defaults |
| `translatesAutoresizingMaskIntoConstraints` after `addArrangedSubview:` | Turned off by the stack |
| Constraint `identifier` and `priority` settable | Yes |
| Two views with weights 1:1 and a 46-point gutter in a 600-point row | 277, 46, 277, with no ambiguity |
| Weights 1:2 | 185, 46, 369 |
| Weights 1:2 with labels, under both `GravityAreas` and `Fill`, with hugging lowered | Alignment widths 185 and 369, the exact ratio |
| Labels under `GravityAreas` without lowered hugging | The 1:2 ratio holds, but the labels do not grow: 70, 46 and 136 points fill 252 of 600 |
| Ratio constraint priority 750 or 999 | The same result in every case tried |

The last two rows are why weighted children get lowered hugging. Priority 749
was not itself probed. The native tests must confirm it gives the same results
and that compression resistance wins when the stack is squeezed.

## Testing

**Core, once, with the generic backend** (`pyrolyze.testing.generic_backend`).
A recording backend that overrides both hooks asserts the exact calls, in both
runtime modes, for each case:

- a child arrives with values, and a child arrives without values (no call);
- a value changes, a value is removed while the child stays, and a child moves
  between two mount points of the same parent;
- a reorder with no value change, which gives `order_changed` and no changes;
- a child is removed, with `released=True`;
- a child is replaced by a remount, giving a departure and an arrival in the
  same parent call;
- a parent is disposed, and a parent is replaced, each giving exactly one
  `_mount_parent_released` and no departures for their children;
- an unchanged update, which makes no call;
- a backend that does not override the hook, where the diff helper never runs.

**AppKit, native only for native effects:**

- each parameter: applied, changed, removed while retained (the original is
  restored), and the child removed (released, nothing restored);
- the stretch layouts from [Native Facts Checked](#native-facts-checked) as
  frame assertions in rows and columns, including a reweight, a weighted child
  added and removed, and a reorder;
- an application-set hugging value from `on_mount`, which survives a stretch
  being added and then removed;
- no `pyrolyze.` constraints remain after removal, replacement, disposal and
  host teardown;
- validation errors leave the stack unchanged;
- the file compare layout from [Author View](#author-view), in both runtime
  modes.

## Decisions And Changes From The Analysis

| Topic | Analysis | This design | Why |
| --- | --- | --- | --- |
| Departure flag | `disposing` | `released` | In Direct Mode a dropped child is released before its parent syncs, so core cannot promise "about to be destroyed". `released` describes what core actually knows in both modes. |
| Children of a disposed parent | Each reported as a departure | Covered by `_mount_parent_released` only | Nothing on a child needs restoring when the child goes with its parent, and it avoids a diff on every teardown. |
| Children reported | Arrived, changed or left | The same, but only when values are non-empty on one side | A child mounted with no parameters needs no work. |
| Restore of spacing and visibility on departure | Restore | Not restored | AppKit already resets them when the view leaves the stack (checked). |
| Mount point change within one parent | Not covered | Reported with old and new mount points | Possible with several mount points on one parent. |
| Stretch priority | Below `Required` | 749 | Below the default compression resistance of 750, so content is not crushed to honor a weight. |
| Stack distribution | Open question | Unchanged | The weights hold under the default `GravityAreas` once hugging is lowered (checked). |
| Named priorities | `AK.priority.high` | `pyrolyze_appkit.layout.Priority.high` | The generated library has no constant namespaces, and the generator's vocabulary is closed. |
| Typed selector signatures | Generator emits them | Not in this design | Core selectors are untyped in every backend today. |

## Open Questions

1. Does priority 749 behave like 750 in every layout the tests cover, and does
   compression resistance win under squeeze? To be settled by the native tests
   before the stretch priority is fixed.
2. How does `visibility` interact with `detachesHiddenViews`, which is on by
   default? A detached view stays arranged, so the backend still tracks it, but
   the native tests must confirm that restoring `MustHold` brings it back.
3. Should a value equal to the recorded original be written at all? This
   design writes it only when the live native value differs, which also
   respects changes the application made in between.

## Later Containers

The hook carries what `split` and `grid` would need, without more core work:

- **Split holding priority** is stored by index. A split would re-apply holding
  priorities when `order_changed` is true, from `children` and its records.
- **Grid cell placement** uses keyed parameters, so moving a child between cells
  is a change of mount instance. The hook reports it as a mount point and value
  change on the same parent, which the grid's own adapter would handle.

## Findings Outside This Design

These are not part of the requested change and are recorded for separate
decisions:

1. **`row` and `column` use `GravityAreas` distribution.** Children are
   grouped by gravity rather than filling the stack. It is AppKit's default,
   and the kinds never set another. Weighted stretch works either way, but
   authors may expect `Fill`. Impact: layouts without stretch may not fill the
   window. It does not block this design. Suggested follow-up: decide whether
   to expose `distribution` as a container prop or default the kinds to
   `Fill`.
2. **Mount selectors are untyped.** `MountSelector.__call__(**values)` accepts
   any names. They are checked only at reconcile time, and editors cannot offer
   the parameters. This is true of every backend. It does not block this
   design. Suggested follow-up: typed selector stubs from `MountPointSpec.params`
   in core's generator.
