# AppKit Layout Mounts Design

**Status:** **Design accepted** at the revision with sha256
`27f8e0019e09cdf42a008efa93e406f2fbe729c93a187ace2c6c66779804ca75` (on
`pyrolyze-appkit` `fa53dfe`, core Pyrolyze `2fc0425`), after
[the round-2 re-verdicts](AppKitLayoutMountsDesign-Checkpoint.md) reported GO
on both axes. At acceptance, only this status block had changed after that hash. This accepts the
design only. Two non-blocking P3 text corrections are carried into the family
plan (see the checkpoint). Plan step L0.1 later revised the remount and
stretch text to fold in those two P3s, and the focused re-check of those two
findings returned GO. The
[family plan](AppKitLayoutMountsPlan.md) implemented this design in phases L0
to L3 (`pyrolyze-appkit` `b48ee05`). Its acceptance review and remediation are
recorded in the [family checkpoint](AppKitLayoutMountsPlan-Checkpoint.md);
the text changed after the accepted hash through plan step L0.1 (the two
carried P3s, then the re-check's N-1 to N-3 corrections), the L2 corrections
recorded in the plan's Progress (`dispose` and `dispose_all` named as AppKit's
own methods; Direct create-time resolution gets no selectors under
`with mount(...)`), the 2026-12-10 amendment below, and the family's
remediation 1 ([RemPlan 1](AppKitLayoutMountsPlan-RemPlan-1.md)). The family
was accepted after that remediation.
Beyond the amendment's `doc` field, this design needs no change to
core PyRolyze. It extends engine methods the AppKit engine already overrides
and overrides two more core methods, all listed in
[Where the backend hooks in](#where-the-backend-hooks-in). A core hook that the
first revision required is now an optional proposal under
[Findings](#findings-outside-this-design).

**Review record:** first-round reports
[Consistency](AppKitLayoutMountsDesign-ReviewConsistency.md) and
[Safety](AppKitLayoutMountsDesign-ReviewSafety.md), both NO-GO at
`fa53dfe`. Second-round reports
[Consistency](AppKitLayoutMountsDesign-ReviewConsistency-1.md) and
[Safety](AppKitLayoutMountsDesign-ReviewSafety-1.md), both NO-GO on one P2
each, on the first remediation. This revision applies
[remediation 1](AppKitLayoutMountsDesign-RemPlan-1.md) and
[remediation 2](AppKitLayoutMountsDesign-RemPlan-2.md).

**Requested by:** the project owner, 2026-12-10: "Create a detailed design doc
for the appkit mount change." It builds on the
[layout mounts analysis](AppKitLayoutMounts.md), which chose which layout
behaviors become mount parameters.

## Scope

In scope:

- The `views` mount parameters of the `row` and `column` kinds (`NSStackView`):
  `stretch`, `hugging`, `compression`, `spacing_after`, `visibility`.
- Size props on AppKit views (`min_width`, `max_width`, `min_height`,
  `max_height`), which the stretch layouts depend on. They take effect on
  arranged children of a `row` or `column`; see [Size Props](#size-props).
- Catalog and generation changes that publish these parameters and props.

Out of scope, each needing its own design:

- `split` (`NSSplitView`) and `grid` (`NSGridView`). They are new kinds outside
  the starter catalog. [Later containers](#later-containers) shows how they
  would fit the same backend-local approach.
- Size props on the window root and on children of a plain `view`, which are
  placed by frame and autoresizing mask today.
- Any change to core PyRolyze beyond the amendment's `doc` field below,
  including the optional hook in
  [Findings](#findings-outside-this-design).
- A layout vocabulary shared across backends.

Components this design would change: `pyrolyze-appkit` only. `pyrolyze` is
reference only: the design overrides existing core engine methods in the
AppKit engine subclass, which the backend plan allows. `pyrolyze-qt6`, `pyrolyze-tk` and
`pyrolyze-dearpygui` are reference only, and their behavior must not change.

**Amendment (2026-12-10, owner decision):** the documentation the generated
library shows needs a place in the descriptors. Core `pyrolyze` 0.1.3, released
separately, added an optional `doc` field (default `None`) to `UiPropSpec`
and `MountParamSpec`, with no runtime effect. This design uses that field;
`pyrolyze-appkit` requires `pyrolyze>=0.1.3`. No other core change is part of
this design. For that field only, the amendment supersedes the "no change to
core" statements in the Status block, in Scope's out-of-scope list and in
[Where the backend hooks in](#where-the-backend-hooks-in).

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
from pyrolyze_appkit.layout import VisibilityPriority

with AK.column():
    with mount(AK.mounts.views(stretch=2)):
        log_view()                     # gets two thirds of the free height
    with mount(AK.mounts.views(stretch=1)):
        preview()
    with mount(AK.mounts.views(spacing_after=24)):
        toolbar()                      # 24 points before the next child
    with mount(AK.mounts.views(visibility=VisibilityPriority.detach_only_if_necessary)):
        hint_label()                   # dropped first when the window is short
```

A child with no `mount(...)` selector, or a selector without parameters, keeps
the stack's default behavior. Changing a parameter from one render to the next
updates the retained child in place. It never remounts the child.

## Stack Parameters

Every parameter is non-keyed and defaults to `None`. `None`, or leaving the
parameter out, means "the backend does not manage this", which is not the same
as "set it to AppKit's default". When a managed `hugging` or `compression`
becomes `None` again, the backend restores the value it recorded when the
parameter arrived, which is what the child had before the backend first
changed it. `spacing_after` and `visibility` have no recorded original:
removing them restores AppKit's defaults (`NSStackViewSpacingUseDefault` and
`MustHold`), overwriting any value the application set itself (see
[Records](#records)).
Selector values that do not name a parameter of the `views` mount point are
rejected by core's existing selector check.

| Parameter | Type | Valid values | What it does | Native call |
| --- | --- | --- | --- | --- |
| `stretch` | `int \| None` | an integer of 0 or more | The child takes free space along the stack axis in proportion to its weight among the siblings with a positive weight. `0` means not weighted, the same as `None`. An unweighted sibling keeps its size only if it has an intrinsic size along the axis or size props. See [Stretch](#stretch). | weight constraints |
| `hugging` | `float \| None` | a number from 1 to 1000 | How strongly the child resists growing beyond its natural size along the stack axis. Higher holds tighter. | `setContentHuggingPriority:forOrientation:` |
| `compression` | `float \| None` | a number from 1 to 1000 | How strongly the child resists shrinking below its natural size along the stack axis. Higher resists more. | `setContentCompressionResistancePriority:forOrientation:` |
| `spacing_after` | `float \| None` | a finite number, 0 or more | Points of space between this child and the next. | `setCustomSpacing:afterView:` on the stack |
| `visibility` | `float \| None` | a number from 0 to 1000 | How readily the stack detaches the child when space runs out. 1000 never detaches; 0 is always detached. | `setVisibilityPriority:forView:` on the stack |

Every parameter rejects `bool`, even though Python treats `True` as 1:
`visibility=True` would otherwise mean "detach almost first", the opposite of
what it reads as. "A number" means an `int` or a finite `float`.

The stack axis is horizontal for `row` and vertical for `column`. Orientation
belongs to the kind, not to a prop, so a child's axis cannot change while it is
mounted.

### Named priorities

A new hand-written module, `pyrolyze_appkit.layout`, exports two classes of
float constants, one per AppKit priority domain, so a layout priority is not
passed where a visibility priority belongs by accident of a shared name:

| Name | Value | AppKit constant | Use with |
| --- | --- | --- | --- |
| `LayoutPriority.required` | 1000 | `NSLayoutPriorityRequired` | `hugging`, `compression` |
| `LayoutPriority.high` | 750 | `NSLayoutPriorityDefaultHigh` | `hugging`, `compression` |
| `LayoutPriority.drag_cannot_resize_window` | 490 | `NSLayoutPriorityDragThatCannotResizeWindow` | `hugging`, `compression` |
| `LayoutPriority.low` | 250 | `NSLayoutPriorityDefaultLow` | `hugging`, `compression` |
| `VisibilityPriority.must_hold` | 1000 | `NSStackViewVisibilityPriorityMustHold` | `visibility` |
| `VisibilityPriority.detach_only_if_necessary` | 900 | `NSStackViewVisibilityPriorityDetachOnlyIfNecessary` | `visibility` |
| `VisibilityPriority.not_visible` | 0 | `NSStackViewVisibilityPriorityNotVisible` | `visibility` |

They are plain floats, not enums, because the parameters accept any number in
range and the native setters take floats. The module imports nothing from
AppKit, because ordinary package imports must stay AppKit-free. A native test
checks each value against the live AppKit constant.

### Validation

Stack parameter values are validated when core resolves the child's selector,
in an AppKit override of `_resolve_child_mount(parent_spec, child, selectors)`.
The override calls core's method and, when the result is the `views` mount
point of a `row` or `column`, checks every value against the table above. A bad
value raises `ValueError` naming the parameter, the value and the child's kind,
which the method receives as `child.kind`, for example
`views mount parameter 'hugging' must be between 1 and 1000, got 0 (child kind 'label')`.

This relies on a property of core at `2fc0425`: every path that resolves a
child's selectors calls `_resolve_child_mount`. Those are
`_flatten_native_mount_attachments`, the prepared list in
`_try_incremental_mount_children` and `direct_sync_children`. Direct Mode's
create-time resolution also calls it when it has selectors, and swallows any
error; for children under `with mount(...)` it currently receives none, so a
bad value on a new Direct child surfaces at `direct_sync_children` (found in
L2.1). The tests record which core method raised on each path, so a core
change that resolves selectors elsewhere fails them.

Where that happens, and what the author sees, differs by mode because core
resolves selectors at different points:

| Mode | When the error is raised | Native state at that point | Outcome |
| --- | --- | --- | --- |
| Transactional | Before any child of that parent is updated, created, removed or placed: core resolves every selector first (`_flatten_native_mount_attachments`, or the prepared list in `_try_incremental_mount_children`). | The parent's children and its arrangement are untouched. The parent's own changed props were already applied, and other parents earlier in the same publish may already be updated. | The publish fails. `NativeAppKitHost._publish` clears the native tree, so the window shows an empty view. Each later publish rebuilds from the committed UI and fails the same way until the value is fixed. |
| Direct | In `direct_sync_children` for the parent, before `_apply_child_mount_states`. Core's create-time resolution swallows the error, so it surfaces at the parent sync. | The stack's arrangement is unchanged. The children of that parent have already been created or patched. | The error is a native fault, and the root is retired. |

The design does not promise to keep the old UI on a bad value. Neither host
does that today for any native failure, and the backend plan does not invent an
atomic rollback.

## Size Props

All AppKit view kinds gain four props: `min_width`, `max_width`, `min_height`
and `max_height`, each `float | None`, with `None` meaning no constraint.
Like other props, leaving a prop out of a later render keeps its value; only an
explicit `None` removes it.

The size constraints are required (priority 1000). In a root stack they can
make the content larger than the window, which then clips it. The backend
checks the minimum against the maximum within one view only, so conflicting
sizes across nested views are resolved by AppKit without a diagnostic. The
family's Safety review measured both (content 5000 points wide in a 480-point
window; a child with `min_width=200` in a row with `max_width=150` came out
146 wide). The generated size-prop documentation says so.

They take effect while the view is an arranged child of a `row` or `column`.
The stack has already turned the view's `translatesAutoresizingMaskIntoConstraints`
off, so the backend never changes that flag. Anywhere else (the window root, or
the child of a plain `view`, both placed by frame and autoresizing mask) the
props are accepted and recorded but have no effect. That is documented on the
props. A later design can give them meaning there, for example through the
window's `contentMinSize`.

Each set value becomes one backend-owned constraint on the view: a width anchor
`>=` the value for `min_width`, `<=` the value for `max_width`, and the same for
height. Each has priority `Required` and an identifier from
[Constraint ownership](#constraint-ownership). Setting both `min_width` and
`max_width` to the same value fixes the width.

The constraints exist and are active only while the view is arranged in a
stack:

- Setting a prop records its value in the view's `_SizeLayout`. No constraint
  is created yet.
- The stack's apply step (below) creates and activates the size constraints of
  every arranged child, and deactivates those of children it removed.
- A prop change on a view that is arranged updates or creates the constraint
  at once. On a view that is not arranged it only updates the record.
- A prop reset to `None` deactivates and drops that constraint.
- `dispose` deactivates the view's size constraints and drops its record.

So a view that is never arranged in a stack, such as the window root, never
gets a size constraint.

**Validation.** The specs declare the props with no native setter
(`setter_kind=None`), so core's prop application skips them. The AppKit engine
handles them in its `_apply_mount_props` (creation) and `_apply_changed_props`
(updates) overrides. Updates are sparse: a render that changes only
`min_width` passes only `min_width`. The engine therefore merges the changed
values into the view's size record and validates the merged set before it
changes anything on that view, including the props that go to core. A minimum
greater than the maximum on the same axis, a negative value, or a non-finite
value raises `ValueError`, which takes the same host failure path as in
[Validation](#validation).

## Stretch

AppKit's `NSStackView` has no stretch factors, so the backend builds them from
constraints:

1. **Weight constraints.** Take the stack's children with a positive `stretch`
   in arranged order, c1 to ck, with weights w1 to wk. For each ci after c1, add
   the constraint `ci.dim == c1.dim * (wi / w1)`, where `dim` is the width
   anchor for a row and the height anchor for a column. The priority is 490
   (`LayoutPriority.drag_cannot_resize_window`). It must stay below 500: at
   501 and above, a weight can push a sibling out of the stack when the
   weighted children's content sizes differ (checked below). Below 500 the
   weights never push a child out of the stack, and compression resistance
   (750) and the window's size both win over them. How much free space they
   share out depends on the children's hugging (step 2). With only one weighted child there are no
   weight constraints.
2. **Hugging.** A weighted child whose `hugging` parameter is `None` gets axis
   hugging 1, so it can grow beyond its intrinsic size. An explicit `hugging`
   value wins. Under the shipped `GravityAreas` distribution, an explicit
   hugging from 250 to 490 on one weighted child stops every weighted sibling
   from growing. The weights then hold all of them near the widest one's
   natural size, and the free space stays empty. Below 250 the weights still
   share out the free space (checked below). Above 490, under either
   distribution, the explicit hugging beats the weights and that child keeps
   its natural size; under `GravityAreas` the free space still stays empty. If it is the anchor c1, a sibling that can shrink to its
   width is still tied to it. Under `Fill`, a hugging up to 490 does not stop
   the weights.

Children without a weight, including `stretch=0`, keep their size only if they
have an intrinsic size along the stack axis or size props. A child without an
intrinsic size along the axis, such as an editable `text` (`NSTextField`) or a
plain `view`, is not held. With two or more weighted children the weight
constraints still divide the free space among them. With a single weighted
child there are no weight constraints, only its hugging of 1, and hugging has
nothing to act on for a sibling without an intrinsic size; which child takes
the free space is then not determined and can change when the views are
recreated (see [Native Facts](#native-facts-checked)). Two patterns work:

- weight every child that should expand, for example `stretch=3` and
  `stretch=1`, so the weight constraints divide the space; or
- give each unweighted sibling size props, so it has a size to keep.

This differs from Qt, where a stretch factor allocates the extra space
explicitly and a stretch of 0 keeps the widget at its size hint. A backend
rule that holds unweighted siblings at a preferred size is a follow-up under
[Findings](#findings-outside-this-design). The `stretch` documentation in the
generated library carries the precondition.

The stretch set of a stack is rebuilt in one pass whenever the set of weighted
children or any weight changes. All of the stack's old weight constraints are
deactivated and the new ones activated. The constraints stay active across
the engine's remove-and-insert reorder (checked below). A reorder of weighted
children still rebuilds the set, because the anchor c1 may change; the result
is the same layout.

**Distribution.** `NSStackView` defaults to `GravityAreas` distribution, not
`Fill`, and the `row` and `column` kinds do not change it today. The native
probe below shows the weights hold under both distributions once the weighted
children's hugging is lowered. This design therefore does not change the
distribution. Whether `row` and `column` should default to `Fill` is a separate
question (see [Findings](#findings-outside-this-design)).

## Where The Backend Hooks In

The AppKit engine already overrides `_apply_child_mount_states`, which core
calls for every parent whose child attachments changed:

| Call site | Mode | When it runs |
| --- | --- | --- |
| `_mount_children_in_frame` | Transactional | Every full reconcile of a parent's children. Removed children have had `on_unmount` and are disposed straight after the call. |
| `_try_incremental_mount_children` | Transactional | Every incremental reconcile, unconditionally. |
| `direct_sync_children` | Direct | Whenever the attachments differ, which includes a value-only change. Direct Mode also re-syncs the parent when a child's selector changes, and from `after_swap` after a remount. |

Each call receives the parent's child nodes in final order and the new
`MountState` groups. Every `MountedRef` in those groups carries the child's own
`mount_values`. That is all the backend needs: it compares the new values with
its own records, so it does not depend on `old_mount_states`.

The backend uses these engine methods. All but `dispose` and `dispose_all` are
core `MountableEngine` methods; those two are the AppKit engine's own disposal
methods, not core seams:

| Seam | Already overridden by AppKit | Use |
| --- | --- | --- |
| `_apply_child_mount_states` | Yes | Placement, then stack values, then size constraints. |
| `_apply_mount_props`, `_apply_changed_props` | Yes | Size props, validated and recorded. |
| `dispose`, `dispose_all` | AppKit's own methods | Deactivate backend constraints and drop records. |
| `_resolve_child_mount` | No, new (private) | Validate stack parameter values ([Validation](#validation)). |
| `direct_remount_node` | No, new (public Direct seam) | Defer a remounted child's arrival until its `on_mount` has run ([Remount](#remount-and-on_mount)). |

Beyond the amendment's `doc` field, no core change is needed, and no other
backend is affected. The two new
override points must be added to the seam map in the
[A1 contract checks](AppKitA1ContractChecks.md), which lists only
`_apply_child_mount_states` as the placement seam today and requires the map
to be reviewed before A2.

## AppKit: Applying The Values

A new module, `pyrolyze_appkit/placement.py`, holds the stack value logic. The
backend plan's suggested module list names it for view attachment and
backend-owned constraints.

### Records

```python
@dataclass(slots=True)
class _ChildLayout:
    """What the backend changed on one arranged child of one stack."""

    view: object                                  # the native child, held for identity
    original_hugging: float | None = None         # axis value before the backend first set it
    original_compression: float | None = None
    applied: frozendict[str, Any] = frozendict()  # effective values last applied


@dataclass(slots=True)
class _StackLayout:
    stack: object                                 # the native stack, held for identity
    children: dict[int, _ChildLayout]             # id(child) -> record
    stretch: tuple[tuple[object, int], ...] = ()  # (child view, weight) in arranged order
    stretch_constraints: tuple[object, ...] = ()


@dataclass(slots=True)
class _SizeLayout:
    view: object
    values: dict[str, float]                      # the set size props
    constraints: dict[str, object]                # prop name -> constraint, created on first activation
```

`_AppKitEngine` keeps `_StackLayout` records keyed by `id(stack)` and
`_SizeLayout` records keyed by `id(view)`. Each record holds its native object,
and every lookup checks `record.view is native` (or `record.stack is native`),
so a reused `id` can never match a stale record. Records hold strong
references, and `dispose` drops them, so a record never outlives its object's
place in the tree.

Spacing and visibility have no recorded originals: AppKit's values for a view
that has just been arranged are always `NSStackViewSpacingUseDefault` and
`MustHold`, and AppKit resets them whenever the view leaves the stack or is
moved within it (checked below). Restoring them means writing those defaults.
That holds when the parameter arrives together with the arrangement. When it
arrives later, after the application set a custom spacing or visibility
itself, removal still writes the defaults and overwrites the application's
value. The design accepts this: the engine's reorder already resets custom
spacing and visibility, so an application-set value would not survive a
reorder either. Hugging and compression differ, because their originals are
recorded on arrival.

### Effective values

For each child, the parameters map to effective native values:

| Native value | Effective value |
| --- | --- |
| axis hugging | `hugging` if set, else 1 if `stretch` is positive, else unmanaged |
| axis compression | `compression` if set, else unmanaged |
| custom spacing after | `spacing_after` if set, else unmanaged |
| visibility priority | `visibility` if set, else unmanaged |
| stretch weight | `stretch` if positive, else not weighted |

### `_apply_child_mount_states` for a stack

Values are already validated, at selector resolution. The method runs these
steps in order:

1. **Placement.** The existing reorder code runs when the arranged order
   differs from the desired order. The early return on an unchanged order now
   skips only this step, not the steps below. Note whether any view was
   inserted, removed or moved.
2. **Departures.** Every record in the stack's `_StackLayout` whose view is
   not among the new children is dropped, and the stretch set is marked dirty
   if it had a weight. Nothing is restored on the departing view. Today a
   child that leaves a stack is always removed from it and then disposed or
   replaced by a new native object; a different parent means a different
   native object. If core ever moves a retained native view between parents,
   this rule must change; an AppKit test asserts the invariant.
3. **Arrivals and changes.** For each child with non-empty mount values or an
   existing record, work out its effective values and compare them with
   `record.applied`:
   - A native value that becomes managed: for hugging and compression, read
     and record the current native value first; then write. The one exception
     is a child that is being remounted in Direct Mode, whose hugging and
     compression arrival waits until its `on_mount` has run
     ([Remount](#remount-and-on_mount)).
   - A value that stays managed with a new value: write it, skipping the call
     when the live native value already matches.
   - A value that stops being managed: restore the recorded original for
     hugging and compression, `NSStackViewSpacingUseDefault` for spacing and
     `MustHold` for visibility.
   - A child whose effective values are all unmanaged has its record dropped.
4. **Re-assert after placement.** If step 1 changed the arrangement, then for
   every child whose spacing or visibility is managed, read the live value and
   write `record.applied` back if it differs. The engine's reorder removes and
   re-inserts views, and AppKit resets their spacing and visibility when it
   does (checked below).
5. **Stretch.** If the stretch set is dirty, or the weighted `(child, weight)`
   pairs differ from the stored ones, rebuild the stack's weight constraints as
   described in [Stretch](#stretch).
6. **Size constraints.** Activate the size constraints of every arranged
   child that has a `_SizeLayout`, and deactivate those of views step 1
   removed.

A plain `view` parent keeps its `setSubviews_` placement and runs none of these
steps.

### Remount and `on_mount`

A child can be remounted: its native object is replaced, for example when a
create-only prop changes. The replacement's `on_mount` may set the view's
hugging or compression itself. The two modes run that handler at different
points:

- **Transactional:** `_remount_node` replaces the mountable and fires the held
  `on_mount` straight away. The parent's `_apply_child_mount_states` runs
  afterwards, so the original the backend records already includes the
  handler's value.
- **Direct:** `direct_remount_node` runs `after_swap` first, which syncs the
  parent, so the backend records the original before `on_mount`. Then the
  held `on_mount` fires.

To give both modes the same result, the AppKit engine overrides
`direct_remount_node` and defers the hugging and compression arrival of the
remounted child until after `on_mount`:

1. The engine holds the remount marks as a set of nodes. Before calling
   core's method, it adds the node being remounted to the set. Core replaces
   the node's native object in place, so the node is the same object before
   and after.
2. While a node is in the set, step 3 of the parent's apply skips recording
   and writing hugging and compression for that node's new view, and notes
   which of the two values it skipped. Everything else (placement, spacing,
   visibility, stretch, size constraints) runs as usual.
3. The engine discards the node from the set in a `finally` block, so the
   mark is cleared whether core's method returns or raises. If it raises, the
   error propagates. It is a native fault, so the root is retired anyway.
4. After core's method returns, `on_mount` has fired. For each of hugging and
   compression that step 3 skipped for that node, the engine runs the normal
   arrival on the new view: read the live value and record it as the
   original, then write the effective value if it differs. A value that step
   3 did not skip is left alone.

Because each remount adds and discards only its own node, a nested remount
inside `after_swap` is safe. It cannot clear the outer node's mark, so the
outer child never records the backend's own value as its original.

Both modes then record the value `on_mount` left as the original, whatever it
is, including a value equal to the one the backend applies. Both end with the
effective value applied, and both restore the handler's value when the
parameter is removed.

On first mount both modes fire `on_mount` before the parent sync, so no
correction is needed there.

### Constraint ownership

Every constraint the backend creates gets an identifier starting with
`pyrolyze.`:

| Constraint | Identifier |
| --- | --- |
| Weight constraint | `pyrolyze.stack.stretch` |
| Size constraint | `pyrolyze.size.min_width`, `pyrolyze.size.max_width`, `pyrolyze.size.min_height`, `pyrolyze.size.max_height` |

The backend holds a reference to each constraint it creates and only ever
activates or deactivates those references. It never searches for constraints
by identifier and never touches a constraint it did not create. The
identifiers are for debugging and for tests that assert no backend constraints
are left behind. Weight constraints are registered per stack and size
constraints per view, because each set is rebuilt or dropped as a unit.

### Replacement and disposal

- **A child is replaced** (a remount): `_replace_node_mountable` restores its
  arranged position through `_capture_native_placement` and
  `_restore_native_placement`, which stay as they are. The parent's next apply
  drops the old view's record and applies the same values to the new view, so
  placement recovery does not need to carry values. See also
  [Remount](#remount-and-on_mount).
- **A child is removed:** the apply drops its record and rebuilds the stretch
  set. AppKit deactivates weight constraints involving the view when it leaves
  its superview.
- **`dispose(native)`:** drops the `_StackLayout` for a stack, after
  deactivating its weight constraints, and the `_SizeLayout` for any view,
  after deactivating its size constraints. AppKit does not deactivate a
  single-view constraint when the view leaves its superview (checked below),
  so this matters for views disposed with their parent. If a child record for
  the view is still held, it is dropped and that stack's stretch set is marked
  dirty.
- **`dispose_all` and host teardown:** `NativeAppKitHost._clear_native_tree`
  runs `engine.unmount` and then `dispose_all`. `dispose_all` clears every
  stack and size record after disposing, even after a partial failure, so
  nothing leaks into a rebuilt tree.

All of this runs on the main thread, inside the engine's operation scope.

## Catalog And Generation

- In `_proof_manifest.py`, the `views` mount point of `row` and `column` gains
  five `MountParamSpec` entries, each `keyed=False` with `default_repr='None'`
  and the annotations from the table above. Core's selector check requires a
  default for every parameter the author leaves out, and `None` provides it.
  `view` keeps a `views` mount point with no parameters.
- Every view kind gains the four size props, as `UiPropSpec` entries with
  `PropMode.CREATE_UPDATE`, annotation `float | None`, and no setter. Each
  sets `doc` to say it takes effect only inside a `row` or `column`.
- The five stack parameters set `doc` to one line each, carrying the table's
  valid values and meaning, the removal rule and, for `stretch`, the
  precondition on unweighted siblings.
- AppKit's generator writes a docstring into each generated method, in the
  group modules and in `facade.pyi`, from the `doc` of the kind's props, and
  for `row` and `column` from the `doc` of their `views` parameters. The
  docstrings are visible in `facade.pyi` to editors and type checkers. At
  runtime the core compiler moves a `@pyrolyze` method's docstring into its
  private body, so `help()` shows nothing; the family checkpoint records this
  core defect and a strict xfail tracks it.
- `_curated_generation.py` adds `MountParamSpec` to its closed descriptor
  vocabulary and to the generated module's imports, so `_literal` can emit it.
  The generated `mounts` class stays as `MountSelector.named('views')`, as in
  Qt's generated library.
- The size props appear in the generated method signatures like any other
  prop.

The analysis asked for selectors that show their parameters in generated
signatures. Core's `MountSelector` is untyped and Qt's selectors are untyped
too, so that is not part of this design. It is listed under
[Findings](#findings-outside-this-design).

## Native Facts Checked

These were checked on macOS 26.6.2 with PyObjC 12.2.2, using headless
`NSStackView` layouts (`layoutSubtreeIfNeeded`) with no window. Both first-round
reviewers re-ran the stretch, default and reset rows independently.

| Fact | Result |
| --- | --- |
| Hugging and compression accessors on `NSView`, per orientation | Present |
| `NSView` default hugging and compression resistance | 250 and 750 on both axes. A label has 251 hugging. |
| Stack per-view spacing and visibility accessors | Present |
| Default custom spacing for an arranged view | `NSStackViewSpacingUseDefault` (`FLT_MAX`) |
| Default visibility priority | 1000 (`MustHold`) |
| Default stack distribution | `GravityAreas` (-1) |
| `detachesHiddenViews` default | On |
| Custom spacing and visibility after the view leaves the stack and returns | Reset to the defaults |
| Custom spacing and visibility after `removeArrangedSubview:` then `insertArrangedSubview:atIndex:` (the engine's reorder) | Reset to the defaults. Hugging is kept. |
| Weight constraints across that reorder | Stay active, widths unchanged |
| Weight constraint after the anchor view's `removeFromSuperview` | Deactivated by AppKit |
| Size constraint on a single view after `removeArrangedSubview:` and `removeFromSuperview` | Stays active, so `dispose` deactivates it |
| A weighted child detached by visibility 0 or hidden, then reattached | Stays arranged; weight constraint stays active and the ratio holds after reattach; custom spacing survives |
| A 300-point row: label a (about 202 points wide), label b (about 14) and an OK button, with a and b weighted 1:1 and hugging 1 | Weight priority 501 to 749, under `GravityAreas` and `Fill`: b grows to 206 and the button sits at x 398, outside the row. Priority 500 or 490: b 62 and the button at x 254, inside the row. |
| `customSpacingAfterView:` on a view that is not arranged | Raises `NSInternalInconsistencyException`, so the backend reads it only for arranged children |
| `translatesAutoresizingMaskIntoConstraints` after `addArrangedSubview:` | Turned off by the stack |
| A frame-placed child with the flag turned off and a `>=` width constraint | Its width follows the constraint, not the frame or mask, and stays so after the constraint is removed. This is why size props are not applied outside stacks. |
| Required `>=` 150 and `<=` 100 on one view | AppKit silently picks 150, so the backend validates min against max itself |
| Constraint `identifier` and `priority` settable | Yes |
| Two views with weights 1:1 and a 46-point gutter in a 600-point row | 277, 46, 277, with no ambiguity |
| Weights 1:2 | 185, 46, 369 |
| Weights 1:2 with labels, under both `GravityAreas` and `Fill`, with hugging lowered | Alignment widths 185 and 369, the exact ratio |
| Labels under `GravityAreas` without lowered hugging | The 1:2 ratio holds, but the labels do not grow: 70, 46 and 136 points fill 252 of 600 |
| Ratio constraint priority 490 to 999, on the 1:1 and 1:2 rows above | The same widths in every case tried |
| A 600-point row, spacing 0, one weighted child (`stretch=1`), a 46-point gutter view and an unweighted third child (family Consistency review, PyObjC 13.1; no ambiguity reported) | Weighted `label`, unweighted `label`: 532.5, 46, 29.5. Weighted `label`, unweighted `text`: 33, 46, 525, so the text takes the space. Weighted `text`, unweighted `text`: 554, 46, 0 on a fresh mount, and 0, 46, 554 after a branch switch recreated the views. An editable `NSTextField` and a plain `NSView` have no intrinsic width (-1). Weighting both texts, or holding the unweighted one with size props, gives the documented widths. |
| A 600-point row of three labels ("Alpha", "Beta", "Gamma", natural widths about 35, 28 and 47), weighted 1:1:1 at 490, hugging 1 on two and an explicit hugging on the third, stack spacing 0 (PyObjC 13.1). With the default spacing of 8 the shapes are the same but the widths are smaller. | `GravityAreas`: hugging 1 to 249 gives 200, 200, 200. Hugging 250 to 490 on any one label gives 47, 46, 47, filling 140 of 600. Above 490 on the third label, the same. Above 490 on the anchor (first) label gives 35, 34, 47. `Fill`: hugging 1 to 490 gives 200, 200, 200. Above 490 on the third label gives 277, 277, 46. Above 490 on the anchor gives 35, 34, 531. Values tried: 1, 2, 100, 200, 240, 249, 250, 251, 300, 490, 491, 750. Alignment widths. |

The second-round Safety reviewer found the 501 to 749 overflow, and the lane
owner reproduced it. The native tests must confirm that compression
resistance wins over the 490 weights when the stack is squeezed.

## Testing

All tests are in `pyrolyze-appkit`. Each runs in both runtime modes unless it
says otherwise.

**Without a native toolkit** (framework-free):

- parameter validation: every bound of every parameter, `stretch=0` accepted
  as not weighted, `True` and `False` rejected for each of the five
  parameters, unknown names rejected by core, and the exact message for a
  `label` child and for a `text` child (both are `NSTextField`, so the message
  must come from the kind);
- size prop validation, including the sparse update: set `min_width=50,
  max_width=100`, then change only `min_width=150`, which must raise before any
  prop of the view changes;
- the `pyrolyze_appkit.layout` module imports without AppKit.

**Native:**

- each parameter: applied, changed, set back to `None` while the child stays
  (the original is restored), and the child removed (record dropped);
- a keyed reorder `[A, B, C]` to `[B, C, A]` and back, with `spacing_after` and
  `visibility` set on every child: both values hold on every child after each
  pass;
- the stretch layouts from [Native Facts Checked](#native-facts-checked) as
  frame assertions in rows and columns, including a reweight, a weighted child
  added and removed, the anchor child c1 removed, `stretch` changed to 0, and a
  reorder;
- containment: the 300-point row from [Native Facts](#native-facts-checked)
  with a and b weighted 1:1, in a row and the matching column; every arranged
  child's frame lies inside the stack, and the ratio holds when free space
  allows;
- compression resistance winning over the 490 weights under squeeze;
- an `on_mount` that sets hugging 500 on a weighted child: after first mount,
  and after a remount forced by a create-only prop change, the live hugging is
  1, and after the stretch is removed it is 500;
- the same with an `on_mount` that sets the value the backend applies: hugging
  1 on a weighted child, and 750 with an explicit `hugging=750`; after a forced
  remount and removal of the parameter, the live value is 1 and 750
  respectively, in both modes;
- Direct Mode only: a weighted container and its weighted child remounted in
  the same render, so the child's remount nests inside the container's
  `after_swap`. The container's `on_mount` sets a hugging different from the
  backend's (the node whose mark a nested remount could clear), and the
  child's sets another. After the parameter is removed, each live hugging is
  its own `on_mount` value, not 1;
- the three-label row from [Native Facts](#native-facts-checked), with stack
  spacing 0, under the shipped `GravityAreas` distribution, weighted 1:1:1 with an explicit hugging
  on one label: below 250 the widths are equal and fill the row; at 250, at
  490 and above 490 the widths match the measured ones and the free space
  stays empty;
- size props on a stack child: constraints active while arranged, updated on
  change, dropped on `None` and on removal;
- size props on the window root and on a plain `view` child: no constraint is
  created, the flag and frame are unchanged, and the frame still follows the
  container after a resize;
- no backend constraint is active on any formerly mounted view, and no
  records remain, after child removal, replacement, parent disposal (a stack
  removed with its children) and host teardown;
- an invalid stack parameter through each resolution path: a Transactional
  full reconcile, a Transactional incremental reconcile, a Direct create and a
  Direct selector change;
- an invalid `hugging` arriving on a new child: in Transactional Mode the
  error is raised before the stack's arrangement or any of its children change
  and the host clears the tree; in Direct Mode the stack's arrangement is
  unchanged and the root is retired;
- the constants in `pyrolyze_appkit.layout` against the live AppKit values;
- the file compare layout from [Author View](#author-view).

## Decisions And Changes From The Analysis

| Topic | Analysis | This design | Why |
| --- | --- | --- | --- |
| Where values are applied | A new core hook, `_mount_values_changed` and `_mount_parent_released` | Backend-local, in AppKit's overrides of existing engine seams | Core already delivers each child's values to `_apply_child_mount_states` at every call site, as Qt's stretch shows, and disposal already reaches `dispose` and `dispose_all`. The early return the analysis cited is AppKit's own code. The core hook is kept as an optional proposal in Findings. |
| Departure flag | `disposing` | None | With no hook there is no flag. A departing child is always removed and disposed or replaced, so its record is simply dropped. |
| Restore on departure | Restore when the child leaves or is replaced | Not restored | The departing native view never returns to a container (a new parent means a new object), and AppKit resets spacing and visibility itself. |
| Error handling | Errors are collected; the backend's fault handling decides | Validated at selector resolution; errors propagate on the host's ordinary failure path | Validation before placement keeps that parent untouched in Transactional Mode. Collecting errors would hide a bad author value. |
| Placement recovery | `_capture_native_placement` and `_restore_native_placement` restore values and constraints | They stay as they are | The parent's next apply re-applies the values to the new view from the attachments. |
| Constraint registry | By parent, child and role | Weight constraints per stack, size constraints per view | Each set is rebuilt or dropped as a unit, so a finer key adds nothing. Both are deactivated on dispose, as the analysis requires. |
| `translatesAutoresizingMaskIntoConstraints` | Turned off only for views the backend constrains directly | Never changed by the backend; size props apply only to stack children, whose flag the stack already turned off | Turning it off on a frame-placed view breaks its geometry and cannot be undone cleanly (checked). |
| Reorders | Re-apply indexed values (split) after order changes | Also re-apply spacing and visibility after any stack placement change | AppKit resets both on the engine's remove-and-insert reorder (checked). |
| Stretch priority | Below `Required` | 490 | Below 500, where the stack keeps its children inside its bounds, so a weight never pushes a sibling out. It is also below compression resistance (750) and the window size. 749 was chosen first and overflowed (checked). |
| `stretch=0` | Not covered | Accepted as not weighted | Matches Qt's spelling, so Qt-style `stretch=1 if expanded else 0` ports. Unlike Qt, an unweighted sibling without an intrinsic size is not held; see [Stretch](#stretch). |
| Stack distribution | Open question | Unchanged | The weights hold under the default `GravityAreas` once hugging is lowered (checked). |
| Named priorities | `AK.priority.high` | `pyrolyze_appkit.layout.LayoutPriority` and `VisibilityPriority` | The generated library has no constant namespaces, and the generator's vocabulary is closed. Two classes keep the two AppKit domains apart. |
| Typed selector signatures | Generator emits them | Not in this design | Core selectors are untyped in every backend today. |
| Author documentation | Not covered | `doc` on `UiPropSpec` and `MountParamSpec` (core 0.1.3), emitted as method docstrings by AppKit's generator | Descriptors had no place for notes; the owner chose a core field over an AppKit-only table so every backend can use it. |

## Open Questions

All three were settled by native tests in plan step L3.1
(`tests/test_layout_mounts_acceptance.py`, macOS 26.6.2, PyObjC 13.1):

1. **Settled: 490 stays.** Under squeeze, compression resistance (750) wins
   over the 490 weights, and every arranged child stays inside the stack. One
   further observation: compression resistance also wins over the window
   size, so a root stack whose content is wider than the window grows past
   it. That is ordinary AppKit behavior, not something the weights cause.
2. **Settled.** Restoring `MustHold` (removing `visibility`) brings a child
   detached at visibility 0 back into the stack, and a weighted child's ratio
   holds after it returns.
3. **Settled as designed.** The backend writes only when the value it applies
   changes and the live value differs. A change the application makes to a
   managed value survives until the author changes that value. Removing
   `hugging` or `compression` restores the original recorded on arrival;
   removing `spacing_after` or `visibility` restores AppKit's defaults. Either
   way the application's change is overwritten.

## Later Containers

The same backend-local approach covers `split` and `grid`:

- **Split holding priority** is stored by index. A split's apply step would
  re-apply holding priorities after any placement change, as step 4 does for
  spacing and visibility.
- **Grid cell placement** uses keyed parameters, so moving a child between cells
  is a change of mount instance. The grid's apply step sees the new instance in
  the `MountState` groups it receives.

## Findings Outside This Design

These are not part of the requested change and are recorded for separate
decisions. None blocks this design.

1. **`row` and `column` use `GravityAreas` distribution.** Children are
   grouped by gravity rather than filling the stack. It is AppKit's default,
   and the kinds never set another. Weighted stretch works either way, but
   authors may expect `Fill`. Impact: layouts without stretch may not fill the
   window. Evidence: under `GravityAreas`, an explicit hugging of 250 or more
   on one weighted child stops all its weighted siblings from growing. In a
   600-point row of three labels weighted 1:1:1, the widths were 47, 46 and 47
   instead of 200 each. Under `Fill` the same row keeps 200 each until the
   hugging passes 490 (see [Native Facts](#native-facts-checked)). Suggested
   follow-up: decide whether to expose `distribution` as a container prop or
   default the kinds to `Fill`.
2. **Mount selectors are untyped.** `MountSelector.__call__(**values)` accepts
   any names. They are checked only at reconcile time, and editors cannot offer
   the parameters. This is true of every backend. Suggested follow-up: typed
   selector stubs from `MountPointSpec.params` in core's generator.
3. **Optional core hook for per-child mount value changes.** The first revision
   of this design proposed `_mount_values_changed(parent, changes, children,
   order_changed)` and `_mount_parent_released(parent)` on `MountableEngine`.
   AppKit does not need it. It would save future backends from diffing values
   themselves, and give Qt's stretch a shared path. Impact if not done: each
   backend keeps its own records, as Qt and this design do. It needs the core
   owner's agreement and its own review, including the name and once-only
   semantics of the release call that the first-round Safety report raised.
4. **A failed Transactional publish can run removed children's `on_unmount`
   twice.** Observed by the first-round Safety reviewer: when
   `_apply_child_mount_states` raises in `_mount_children_in_frame`, the removed
   children have had `on_unmount` but their disposal is skipped, and the
   uncommitted parent still lists them, so teardown unmounts them again. This
   is existing core behavior, reachable from any native failure. This design
   reaches it too. A bad stack parameter on a direct child of the reconciled
   parent is caught before that parent removes anything, but a bad parameter
   on a nested stack, or a bad size prop, raises inside the parent's child
   update loop, after its removed children's `on_unmount` (traced by the
   second-round Safety reviewer). Suggested follow-up: a core issue with a
   generic-backend reproduction. Not confirmed by the lane owner beyond the
   reviewers' code reading.
5. **Size props on the window root and on plain `view` children.** They are
   inert there under this design. Suggested follow-up: map them to the
   window's `contentMinSize` and `contentMaxSize`, and decide how a plain `view`
   should constrain its child.
6. **A single weighted child does not hold unweighted siblings without an
   intrinsic size** (family Consistency review P2-1, resolved by documenting
   the limitation, owner decision 2026-12-10). Observation: see
   [Stretch](#stretch) and the single-weight row of
   [Native Facts](#native-facts-checked). Impact: a two-column editor layout
   with one `stretch=1` editor hides or squeezes a column unless the author
   weights both or uses size props. Suggested follow-up: a design pass for a
   backend rule that holds each unweighted sibling at a preferred size with a
   constraint below 490, starting with what "preferred size" means for a view
   with no intrinsic size. Not a blocker for this design.
