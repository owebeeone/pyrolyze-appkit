# AppKit Layout Mounts Analysis

**Status:** Analysis only. Nothing here is implemented or authorized for
implementation. `NSSplitView` is one of the A7 expansion classes, and
`NSGridView` is outside the twenty-class starter catalog. Both still need the
separate plan and checkpoint that the [backend plan](AppKitNativeBackendPlan.md)
requires.

**Question:** Which AppKit layout behaviors should authors control through
PyRolyze `mount(...)` selectors, and which belong elsewhere?

**Scope:** This document only. Core PyRolyze, `pyrolyze-qt6` and the file
compare demo in `grip-py-demo` were read as references. The proposed
[backend hook](#backend-hook-for-mount-values) would be a core PyRolyze change
and needs its own review there.

## Summary

Use a mount parameter for a layout fact that describes a child's role inside
one container. Examples are "this pane keeps its width" and "these two panes
share the space equally". Keep facts about the view itself, such as its minimum
width, as props on the child. Keep facts about the whole container, such as
spacing and orientation, as props on the container.

Recommended mount parameters, in priority order:

| Container | Mount point | Parameters |
| --- | --- | --- |
| `NSStackView` (`row`, `column`) | `views` | `stretch`, `hugging`, `compression`, `spacing_after`, `visibility` |
| `NSSplitView` | `panes` | `holding`, `stretch`, `min_thickness`, `max_thickness`, `can_collapse` |
| `NSGridView` | `cell` | `row`, `column`, `row_span`, `column_span` (keyed), `x_placement`, `y_placement` |

The file compare layout (editor, fixed gutter, editor) needs the stack or split
`stretch` and `holding` parameters plus a fixed-width prop on the gutter.

## Precedent In PyRolyze Qt

The coordination demo in `grip-py-demo` lays out two editors and a fixed gutter
in a `QSplitter`:

```python
with UI.CQSplitter(Qt.Orientation.Horizontal, handleWidth=0, childrenCollapsible=False):
    with mount(UI.mounts.widget(stretch=1)):
        push_grip_context("left", editor)
    gutter()  # default mount, fixed width from its own props
    with mount(UI.mounts.widget(stretch=1)):
        push_grip_context("right", editor)
```

Three conventions from `pyrolyze-qt6` carry over to AppKit:

1. **The container decides how a child stretches.** `editor()` does not know
   it shares space with a gutter. The caller sets `stretch` where it places it.
2. **Per-child values reach the adapter.** `reconcile_box_layout_children` reads
   each child's values with `mount_values_for(state, reference)` and re-applies
   them on every reconcile, not only when children move.
3. **Some mount values are stored on the child.** `QSplitter` stretch lives in
   the child's size policy. `test_splitter_stretch_updates_and_follows_retained_children`
   shows that removing the value resets the child. A child that never had a
   stretch value keeps whatever the application set on it.

`MountSelector.named(...)` already accepts keyword values, so AppKit selectors
such as `AK.mounts.views(stretch=1)` need parameter specs and adapter support,
not new selector machinery.

## Current AppKit Backend

The A1 catalog has three relevant kinds:

- `row` and `column`: both `NSStackView`, with one `views` mount point and no
  parameters.
- `view`: an `NSView` holding at most one child.
- The host window: owns one root view, which fills it using an autoresizing
  mask.

`_apply_child_mount_states` in `native_host.py` reconciles stack order with
`insertArrangedSubview_atIndex_` and `removeArrangedSubview_`. It returns early
when the arranged order is unchanged. Once mount values exist, that early
return would skip a changed value on a retained child. Mount values must be
applied separately from order changes.

## AppKit Layout Model

These points decide where each behavior belongs.

- **Auto Layout resolves constraints by priority.** Priorities run from 1 to
  1000 (`NSLayoutPriorityRequired`). Common values are `DefaultLow` (250),
  `DragThatCannotResizeWindow` (490) and `DefaultHigh` (750).
- **Hugging and compression resistance are view properties.** Content hugging
  resists growing beyond the intrinsic size, and compression resistance resists
  shrinking below it. Both are set per orientation on the view. A plain `NSView`
  defaults to 250 hugging and 750 compression resistance.
- **`NSStackView` has no stretch factors.** Its distribution modes are
  `Fill`, `FillEqually` and `FillProportionally`, plus gravity areas.
  `FillProportionally` uses intrinsic sizes, not weights. Per-child extras are
  `setCustomSpacing:afterView:` and `setVisibilityPriority:forView:`, which can
  drop a view when space runs out.
- **`NSSplitView` sizes panes by holding priority per index.**
  `setHoldingPriority:forSubviewAtIndex:` decides which pane keeps its size
  while the window resizes. The default is 250. Collapse, minimum and maximum
  thickness come from delegate methods or constraints.
  `NSSplitViewController` and `NSSplitViewItem` expose these as item properties
  (`holdingPriority`, `canCollapse`, `minimumThickness`, `maximumThickness`,
  `preferredThicknessFraction`), but they need view controllers.
- **`NSGridView` places views in cells.** Each cell has its own placement, and
  rows and columns have their own size, padding and placement. Cells can merge
  for spans.
- **Who sets `translatesAutoresizingMaskIntoConstraints`.** Stack and split
  views manage their arranged subviews. The backend must turn it off only for
  views it constrains directly, such as a future grid or a root pinned by
  constraints.

Every selector and constant named in this document exists on macOS 26.6.2
with PyObjC 12.2.2, checked by introspection.

## Where Each Behavior Belongs

| Behavior | AppKit mechanism | Place in PyRolyze | Reason |
| --- | --- | --- | --- |
| Share free space by weight | Width or height constraints between siblings | Mount param `stretch` | Concerns siblings, so the container owns it |
| Grow less or more than siblings | Content hugging per orientation | Mount param `hugging` | Depends on the container. The same `editor()` may be fixed in one place and stretchy in another |
| Shrink last | Compression resistance per orientation | Mount param `compression` | Same reason as hugging |
| Extra gap after one child | `setCustomSpacing:afterView:` | Mount param `spacing_after` | Stored by the stack, per child |
| Drop child when short of space | `setVisibilityPriority:forView:` | Mount param `visibility` | Stored by the stack, per child |
| Pane keeps size on window resize | `setHoldingPriority:forSubviewAtIndex:` | Mount param `holding` | Indexed by position, so it must follow reorders |
| Pane limits and collapse | Delegate or `NSSplitViewItem` | Mount params `min_thickness`, `max_thickness`, `can_collapse` | Belong to the pane's role in this split |
| Grid position and span | Cell index, cell merging | Keyed mount params | Same as Qt's `QGridLayout` `widget(row=..., column=...)` |
| Cell content placement | `NSGridCell.xPlacement` and `yPlacement` | Mount params | Stored on the cell |
| Fixed, minimum or maximum size | Width and height constraints on the view | Child props `min_width`, `max_width`, `min_height`, `max_height` | Matches Qt's `minimumWidth`. The value holds in every container |
| Hidden | `setHidden:` | Child prop | A view fact |
| Spacing, orientation, alignment, distribution, edge insets | Stack properties | Container props | Apply to all children |
| Row and column size and padding in a grid | `NSGridRow`, `NSGridColumn` | Container props, or later row and column specs | Not per child |
| General constraints between arbitrary views | `NSLayoutConstraint` | Out of scope | Would become a constraint language. Use `on_mount` with ordinary AppKit code |

## Proposed Mount Parameters

All layout parameters are non-keyed. Changing one updates a retained child and
never moves it to another mount instance. Grid position is the exception, as in
Qt's grid. Priorities accept a number or a named constant from the library, for
example `AK.priority.high`.

### Stack `views`

- **`stretch: int | None`**: the child takes free space in proportion to its
  weight among siblings with a stretch value. The adapter adds backend-owned
  constraints such as `a.width == b.width * (wa / wb)` along the stack axis, at a
  priority below `Required`. It also lowers hugging on weighted children so they
  can grow. Children without a stretch value keep their intrinsic size.
- **`hugging: float | None`** and **`compression: float | None`**: set along
  the stack axis. Setting both cross-axis and main-axis values can come later if
  needed.
- **`spacing_after: float | None`**: custom spacing after this child.
- **`visibility: float | None`**: visibility priority. `must_hold`,
  `detach_only_if_necessary` and `not_visible` would be named constants.

Gravity areas are left out. They need `distribution=GravityAreas` and a
separate placement API (`insertView:atIndex:inGravity:`), and they would fit
better as three mount points (`leading`, `center`, `trailing`) than as a
parameter.

### Split `panes`

This needs a new `split` kind on `NSSplitView` with `arrangesAllSubviews` on.

- **`holding: float | None`**: holding priority. The adapter must re-apply it
  by index after every insert, remove or move, because AppKit stores it by
  position.
- **`stretch: int | None`**: for portability with Qt's splitter. Panes with
  equal holding priority are sized by AppKit's split rules, which may not
  match Qt's stretch weights. A native probe must check this before `stretch` is
  promised on splits.
- **`min_thickness` and `max_thickness: float | None`**: backend-owned
  constraints on the pane along the split axis.
- **`can_collapse: bool | None`**: needs a backend-owned split delegate. That
  conflicts with an application that sets its own delegate, which the plan
  forbids overwriting. Choosing the delegate route or `NSSplitViewController` is
  an open decision. The controller route puts view controllers into the
  ownership graph.

### Grid `cell`

This needs a new `grid` kind on `NSGridView`.

- Keyed: **`row`**, **`column`**, **`row_span`**, **`column_span`**. Spans map
  to `mergeCellsInHorizontalRange:verticalRange:`.
- Non-keyed: **`x_placement`** and **`y_placement`**, set on the cell.

`NSGridView` grows by rows and columns, not by free placement. A sparse,
changing set of children needs a reconciliation strategy. One option is to size
the grid to the highest occupied index and fill empty cells with `None`.

### Single-child and later mounts

`NSScrollView` document view, `NSBox` content view, `NSTabViewItem` (label as
a mount parameter, as in Qt's tab mount), window toolbar and titlebar
accessories are single-child or attachment mounts with few layout parameters.
They belong to their own family plans.

## File Compare In AppKit

The same layout using a stack:

```python
with AK.row(spacing=0):
    with mount(AK.mounts.views(stretch=1)):
        push_grip_context("left", editor)
    gutter()  # props: min_width=46, max_width=46
    with mount(AK.mounts.views(stretch=1)):
        push_grip_context("right", editor)
```

The two editors get an equal-width constraint and low hugging. The gutter is
held by its own width props. Using `split` with `holding` gives user-resizable
dividers instead, at the cost of the open split questions above.

## Adapter Requirements

These follow from the analysis and would apply to any of the parameters.

1. **Apply values separately from order.** Read per-child values with
   `mount_values_for` and apply them on every reconcile, including when order
   is unchanged. Skip the native call when the value already matches.
2. **Reset what the backend set.** AppKit keeps hugging, compression, custom
   spacing and visibility priority on the view or stack after the value is
   removed or the child leaves. Record the native value before first applying a
   parameter, and restore it when the value is removed, the child moves to
   another container, or the child is replaced. Children that never had the
   parameter are left alone, as with Qt's splitter stretch.
3. **Own and name backend constraints.** Give each constraint an identifier
   with a `pyrolyze.` prefix and register it by parent, child and role.
   Deactivate it on detach, replace and dispose. Never touch constraints the
   application made. This follows the backend plan's constraint rule.
4. **Rebuild sibling constraints as a set.** When a weighted child is added,
   removed, moved or reweighted, replace that container's stretch constraints in
   one pass. Do not patch them pairwise.
5. **Follow reorders for indexed values.** Split holding priority is stored by
   index, so it must be re-applied after any order change.
6. **Placement recovery.** `_capture_native_placement` and
   `_restore_native_placement` must also restore mount values and backend
   constraints when a child is replaced.
7. **Generation.** `_curated_generation.py` must emit `MountPointSpec.params`
   with annotations and defaults so the selectors show their parameters in the
   generated signatures.

Requirements 1 to 5 run through the backend hook described next.

## Backend Hook For Mount Values

Cleanup stays in the backend. Core PyRolyze reports when a child's mount
values arrive, change or leave, and when a container goes away. It does not
know what AppKit, Qt or Tk store natively, and it never restores native state
itself.

### What core already provides

`MountableEngine._mount_children_in_frame` already has everything the hook
needs:

- It calls `_apply_child_mount_states(parent, child_nodes, mount_states,
  old_mount_states)` with the old and new states for each parent.
- It reuses the old states unchanged when `_same_child_attachments` finds the
  same children, mount points and values. Nothing changed in that case, so a
  hook fed from these states costs nothing.
- `mount_values_for(state, reference)` gives each child's own values.

What core lacks is the per-child difference between old and new values, and a
call the backend can rely on in every path: ordinary updates, replacement
(`_replace_node_mountable`) and disposal (`_dispose_node_subtree`). The AppKit
engine replaces `_apply_child_mount_states` entirely, so the hook cannot live
inside the base implementation.

### Proposed hooks

Two methods on `MountableEngine`, both with no-op defaults so existing
backends are unaffected:

```python
@dataclass(frozen=True, slots=True)
class MountValueChange:
    child: object                          # the native child
    mount_point: MountPointSpec
    old_values: frozendict[str, Any] | None  # None: the child just arrived
    new_values: frozendict[str, Any] | None  # None: the child left this parent
    disposing: bool                        # the child is about to be destroyed


def _mount_values_changed(
    self,
    parent: object,
    changes: Sequence[MountValueChange],
    children: Sequence[object],            # the parent's children, in final order
    order_changed: bool,
) -> None: ...


def _mount_parent_released(self, parent: object) -> None: ...
```

**`_mount_values_changed`** is called once per parent per reconcile, straight
after `_apply_child_mount_states` returns, so children are already in their
final native places. Core calls it from `_mount_children_in_frame`, not from
the overridable method, so every backend gets it.

- It is skipped when the old states were reused unchanged.
- `changes` lists only children whose values arrived, changed or left.
  Unchanged children are omitted.
- `children` and `order_changed` let the backend re-apply values stored by
  position, such as split holding priority, even when no value changed.
- A child that leaves its parent, including one removed or replaced, appears
  with `new_values=None` before it is disposed. `disposing` tells the backend it
  can skip restoring a view that is about to be destroyed. It must still remove
  state the parent holds about the child, such as stretch constraints.

**`_mount_parent_released`** is called before a parent is disposed or
replaced, after its children's departures. The backend drops any registry it
keeps for that parent, such as its stretch constraint set. Constraints held by
the native parent go with it, but Python-side records do not.

### Ordering rules

1. Within one parent, placement first, then `_mount_values_changed`.
2. Departures for a parent are delivered before that parent's
   `_mount_parent_released`.
3. If the engine ever keeps a native child while moving it to another parent
   in one update, its departure from the old parent must be delivered before
   its arrival at the new one. Otherwise the old parent's restore would undo
   the new parent's settings. Today a different parent means a different call
   site and a new native object, so this cannot happen yet.
4. A failure inside the hook follows the engine's existing native-failure
   path: errors are collected, and the backend's fault handling decides
   whether the root can continue.

### How AppKit would use it

The AppKit engine would keep one record per `(parent, child)`:

- On arrival or change, record the native value before first setting a
  parameter, then apply the new value. Rebuild the parent's stretch
  constraints in one pass if any `stretch` value arrived, changed or left.
- On departure, restore recorded values for parameters the child had, unless
  `disposing` is set. Remove the child's backend-owned constraints and rebuild
  the parent's stretch set.
- On `order_changed`, re-apply index-based values such as split holding.
- On `_mount_parent_released`, drop the parent's records and constraint
  registry.

The A1 early return in `_apply_child_mount_states` can stay, because values no
longer depend on it.

### Qt and other backends

Qt's `QSplitterMount` stretch handling and `reconcile_box_layout_children`
re-apply values inside placement today. They could move onto the hook later.
Nothing requires that, and the defaults keep current behavior.

### Scope and testing

This is a change to core PyRolyze, outside this repository. The repository
rules require consulting the core owner before changing shared lifecycle
behavior, and it needs its own design review there.

Test it once with the generic backend in `pyrolyze.testing.generic_backend`.
A recording backend can assert the calls for each case: arrival, value change,
value removal, reorder only, child removal, replacement, parent disposal, and
an unchanged update that makes no call. AppKit tests then cover only the native
restore and constraint behavior.

## Portability

Authors can write `mount(AK.mounts.views(stretch=1))` and
`mount(UI.mounts.widget(stretch=1))` with the same meaning. A component meant
for both backends can publish a stable key with `advertise_mount` and map it to
each backend's selector. A shared layout vocabulary across Qt, Tk and AppKit is
a separate design question and is not proposed here.

## Open Questions And Native Checks

Each of these should be answered by a small native probe before a family plan
commits to it.

1. How `NSSplitView` divides space between panes with equal holding priority,
   and whether `stretch` can be honored there.
2. Split collapse: a backend delegate versus `NSSplitViewController`, given the
   rule against overwriting application delegates.
3. Whether stack `stretch` constraints conflict with `distribution=Fill` or
   with application hugging values, and which priority avoids ambiguity
   warnings.
4. How `visibility` interacts with `detachesHiddenViews` and the stack's
   current arranged-subview reconciliation.
5. Whether hugging and compression restore cleanly when a child is replaced
   in place, and whether restoring them on a view about to be disposed can
   safely be skipped.
6. A sparse grid update strategy that keeps native cells and placement stable.

## Suggested Order

1. Stack parameters (`stretch`, `hugging`, `compression`, `spacing_after`,
   `visibility`) and the size props on views. These fit the existing `row` and
   `column` kinds and cover the file compare layout.
2. `split` with `holding`, then `min_thickness`, `max_thickness` and
   `can_collapse` after the open questions are answered.
3. `grid` with keyed cell placement.

Each step needs its own family plan and checkpoint under the backend plan.
