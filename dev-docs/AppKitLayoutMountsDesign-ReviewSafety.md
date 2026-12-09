# AppKit Layout Mounts Design: Safety-Axis Review

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitLayoutMountsDesign.md` at `fa53dfebc8484e7ecabf018b6842cde7806f2142`. Status line: "Design, not yet reviewed … does not authorize implementation". Draft-stage design review only.
**Baseline:** `pyrolyze-appkit` `fa53dfebc8484e7ecabf018b6842cde7806f2142`; `pyrolyze` `2fc0425b107f80f3407bfecb0fba740acc704a74`. Sources were read from git-archive snapshots at the tuple. The live checkout HEADs matched the tuple at the start and at the end of the review, and the snapshot of the object is byte-identical to `git show fa53dfe:dev-docs/AppKitLayoutMountsDesign.md`. Headless native probes ran with PyObjC 12.2.2 on macOS 26.6.2, using throwaway scripts in the reviewer scratch area. No repository file was written.
**Date:** 2026-12-10
**Axis:** Safety: what the text allows to go wrong, covering lifecycle, degraded and mixed-mode paths, stuck states, error recovery and blast radius. The review is independent, adversarial and read-only. The other axis runs in parallel, and nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO.** 0 P0, 0 P1, 5 P2, 3 P3. I pre-commit to GO on a revision that resolves P2-1, P2-2, P2-3, P2-4 and P2-5 as specified below.

---

## 0. Evidence base

**Object and controlling documents**
- The object, read in full: `dev-docs/AppKitLayoutMountsDesign.md`.
- The source analysis: `dev-docs/AppKitLayoutMounts.md`, the "Backend Hook For Mount Values" section.
- The backend plan: `dev-docs/AppKitNativeBackendPlan.md` lines 218–219 ("if no backend-local ingress seam exists, stop for consultation") and line 400 (`placement.py`).
- The plan checkpoint: `dev-docs/AppKitNativeBackendPlan-Checkpoint.md` line 49 (consult before shared runtime changes).

**Core code (`pyrolyze`)**
- `src/pyrolyze/backends/mountable_engine.py`:
  - `direct_sync_children` (479–540)
  - `direct_remount_node` (409–465): `after_swap` runs before the held `on_mount`, at 455–462
  - `_update_node` and `_remount_node` (542–742): the held `on_mount` fires right after `_replace_node_mountable`
  - `_replace_node_mountable` (744–781)
  - `_try_incremental_mount_children` (1217–1312): `_apply_child_mount_states` is always called
  - `_mount_children_in_frame` (1314–1407)
  - `_dispose_node_subtree` (1696–1706)
  - `_build_mount_states_from_attachments` (1800–1835): every `MountedRef` carries the child's own `mount_values`
  - `_apply_mount_props` and `_apply_changed_props` (863–923): props with `setter_kind=None` are skipped
- `src/pyrolyze/backends/mounts.py`: `MountedRef.mount_values` (26–36), and `apply_mount_states` treats a value-only change as a changed ref (around line 644).
- `src/pyrolyze/runtime/direct.py`:
  - `_update_native_fiber` and its `after_swap` (2660–2716), which calls `_sync_native_parent(parent_nf)`
  - `_recreate_natives` (2733–2783)
  - `_mount_emitted_item` (2476–2592)
  - `_unmount_child_fiber` (2869–2898)
  - `_flush_pass` and `_fault_retire` (1797–1885)
  - selector-change resync in `_reconcile_children`

**AppKit code (`pyrolyze-appkit`)**
- `src/pyrolyze_appkit/native_host.py`:
  - `_AppKitEngine._apply_child_mount_states` (365–395): reorders by `removeArrangedSubview_` then `insertArrangedSubview_atIndex_`; plain `NSView` parents use `setSubviews_`
  - `dispose` and `dispose_all` (327–363)
  - `_capture_native_placement` and `_restore_native_placement` (206–217)
  - `NativeAppKitHost._publish` and `_clear_native_tree` (449–515): an apply failure clears the whole native tree
  - `_attach_direct_root` and `_apply` (432–447)
- `src/pyrolyze_appkit/_proof_manifest.py`: every view kind has a `frame` prop (`CREATE_ONLY_REMOUNT`); `view` is a plain `NSView` with a single child.

**Comparison code**
- `pyrolyze-qt6/src/pyrolyze_qt6/engine.py` lines 92–126: Qt overrides `_apply_child_mount_states` and applies box-layout stretch from the mount states it receives.

**Native probes** (scratch `probes-safety/p1.py`, `p2.py`, `p3.py`, all headless, using `layoutSubtreeIfNeeded`)

| # | Probe | Result |
| --- | --- | --- |
| N1 | Engine-style reorder (`removeArrangedSubview_` then `insertArrangedSubview_atIndex_`, without leaving the superview) | Custom spacing 24 becomes `FLT_MAX` (`UseDefault`). Visibility 900 becomes 1000. Hugging 300 is kept. |
| N2 | Weight constraint (749) across the same reorder | Stays active. Widths 185/46/369 are unchanged. |
| N3 | `removeFromSuperview` of the anchor child c1 | The weight constraint becomes inactive. A single-view size constraint on c1 stays active. |
| N4 | Plain-`NSView` parent, child with frame ((10,20),(200,30)); then TAMIC turned off and `width >= 100` activated | Width collapses from 200 to 100. Removing the constraint leaves TAMIC off and the width at 100. |
| N5 | Window `setContentView_` on a view with TAMIC off | The window turns TAMIC back on. With a required `width >= 800` in a 480-point window, the content becomes 800 wide and the window stays 480, with no log. |
| N6 | Required `width >= 150` and `width <= 100` on one view | AppKit silently chooses width 150. Nothing is logged headless. |
| N7 | `NotVisible` / `DetachOnlyIfNecessary` on a weighted child | Inconclusive headless: no detach occurred. No finding is based on it. |

**Commands:** only read-only inspection and the probes above. No core tests were run.

## Problem, requirement provenance, and scope

**Requested outcome.** The operator asked for "a detailed design doc for the appkit mount change", building on `AppKitLayoutMounts.md`. That analysis chose mount-selector values for child layout parameters. That choice is protected, and this review does not re-litigate it. Standing rules apply: a design request gets a design only, and out-of-scope findings are recorded, not implemented. The design meets these formally. It is design-only, it lists the components it would change, it treats Qt, Tk and DearPyGui as reference-only, and it marks the core hook as needing the core owner's agreement and its own review.

**The concrete problem the design solves.** Retained `NSStackView` children need stretch, hugging, compression, custom spacing and visibility, applied and later undone as mount values change.

**Necessity of the core prerequisite (see P2-5).** The design makes a new shared-engine hook (`_mount_values_changed` and `_mount_parent_released` in `MountableEngine`) the route for every AppKit value. Its "Problem" argument does not survive the code:

1. **"AppKit returns early when the arranged order is unchanged."** That early return is AppKit's own override in `native_host.py:368–369`, and AppKit can change it.
2. **"Every backend would have to recompute which child's values changed."** Only AppKit needs this today. `_apply_child_mount_states` already receives both `old_states` and `new_states`, each holding `MountedRef(value=mountable, mount_values=...)` per child.
   - All three call sites pass these: `mountable_engine.py:1311`, `1400` and `537`.
   - Core calls the method on every incremental pass, on every full pass, and in Direct Mode whenever the attachments, including the values, differ.
   - Qt already applies stretch from these states in its override (`pyrolyze_qt6/engine.py:99–126`).
3. **"Never told that a child left because its parent was disposed or replaced."** AppKit receives every native disposal through `dispose_mountable=self._dispose_unless_deferred` → `dispose(native)`, and every host teardown through `dispose_all`. The design's own Ordering rule 2 also says nothing on such children needs restoring.

So a backend-local seam exists. The backend plan (`AppKitNativeBackendPlan.md:218–219`) reserves consultation for the case where no such seam exists. The design neither evaluates the AppKit-local route nor demonstrates that it fails. The deliverable therefore depends on a core change of unproven necessity, whose blast radius includes `mountable_engine.py`, which every backend uses. This is an unsupported prerequisite, filed as P2-5. Gating the hook behind core-owner review is correct and should remain if the hook is kept as an optional proposal.

**Component authorization.** Size props, the `Priority` module, the catalog and generator changes, and `placement.py` are all inside `pyrolyze-appkit` and inside the requested design scope. No further scope expansion was found.

## 1. Findings

### [P2-1] A reorder silently drops `spacing_after` and `visibility`, and nothing re-applies them

**Location:**
- AppKit: Applying The Values, "`order_changed` needs no work for a stack, because nothing is stored by index".
- Stretch: "A reorder alone needs no rebuild".
- Native Facts Checked: "Custom spacing and visibility after the view leaves the stack and returns: Reset to the defaults".

**Violated invariant:** while a child stays mounted with an unchanged managed value, the native value equals `record.applied`.

**Reproduction (N1, native):**
1. Stack `[A, B, C]`. A is mounted with `views(spacing_after=24, visibility=900)`.
2. The next render emits `[B, C, A]`.
3. `_AppKitEngine._apply_child_mount_states` (`native_host.py:383–389`) moves B and then C by `removeArrangedSubview_` followed by `insertArrangedSubview_atIndex_`.
   - For a moved view, `customSpacingAfterView_` reads back `FLT_MAX` and `visibilityPriorityForView_` reads back 1000.
   - The design's own native fact table records this reset.
4. The core diff reports `order_changed=True` with no changes, because the values are equal. The design does no stack work for `order_changed`, so B and C keep the AppKit defaults.
5. Nothing reports a change until the author changes the value. The "write only when the live native value differs" rule never runs, because no change is ever reported.

Hugging and the weight constraints do survive the reorder (N1, N2), so only spacing and visibility are affected.

**Impact:** a stale native layout after any keyed reorder or insertion that shifts arranged views. It is silent and stays wrong until the value changes. Both runtime modes are affected.

**Remedy:** when `order_changed` is true, re-assert the managed spacing and visibility for every recorded child whose live native value differs from `record.applied`. Alternatively, make re-assertion part of the AppKit placement step. Correct the "nothing is stored by index" sentence, and state the native fact that a move inside one stack resets per-view stack values.

**Closure test:** a native test that reorders `[A,B,C]` to `[B,C,A]` and back, with `spacing_after` and `visibility` set on every child, in both modes. It asserts `customSpacingAfterView_` and `visibilityPriorityForView_` after each pass.

### [P2-2] Validation runs after native placement, and the stated failure behaviour is false for AppKit

**Location:**
- Stack Parameters › Validation: "validates every value for a parent before it changes anything natively"; "Transactional Mode keeps the old UI".
- `_mount_values_changed` step 1.
- Testing: "validation errors leave the stack unchanged".

**Violated invariant:** an invalid author value is rejected before any native mutation, and the documented error outcome matches the host's real failure path.

**State sequence:**
1. The hook runs after `_apply_child_mount_states` (Ordering rule 1). By then:
   - the arranged subviews have already been inserted, removed or moved (`native_host.py:376–389`);
   - every child's props, including the new size props, were applied during the child updates that come before the parent apply (`mountable_engine.py:1366–1384`, and `direct_patch_props` before `_sync_native_parent`).
2. An invalid value then raises. Examples: `hugging=0`, `spacing_after=-1`, `nan`, or `stretch=0` (see P3-2).
3. **Transactional Mode:** `NativeAppKitHost._publish` (`native_host.py:465–472`) catches the error and runs `_clear_native_tree`. The window becomes an empty `NSView`. It does **not** keep the old UI.
   - Every later publish rebuilds from the same committed UI and fails the same way, so the window stays blank until the state changes.
   - The removed children's `_dispose_node_subtree` (`mountable_engine.py:1401–1402`) is skipped, and the uncommitted parent node still lists them, so teardown runs their `on_unmount` a second time. This is a status-quo core path, but the design turns an ordinary author value error into a trigger for it.
4. **Direct Mode:** `_sync_native_parent` wraps the error as `_NativeFault`, and `_fault_retire` permanently retires the root.

**Impact:**
- One out-of-range layout value takes down the whole window, and the design text tells authors and implementers otherwise.
- The specified test ("leave the stack unchanged") cannot pass as written.
- The "validate before any native change" property is false on every path: initial mount, incremental mount, Direct sync and replacement.

**Remedy:** validate mount values where the selector is resolved, before any child update or placement. Two options:
- an AppKit override around `_resolve_child_mount`, or `_flatten_native_mount_attachments` and `direct_sync_children` entry resolution;
- a core validation seam, if P2-5 keeps core work at all.

Separately, rewrite the Validation and Errors text so it states the real outcomes: the AppKit Transactional host clears and rebuilds, and Direct Mode retires the root. Replace the test with one that asserts the actual outcome in each mode.

**Closure test:** in both modes, a render that introduces `hugging=0` on a retained child. Assert that no arranged-subview change and no native setter call happened before the error, and assert the documented host outcome.

### [P2-3] Record-and-restore depends on the runtime mode: on a Direct remount the hook runs before the replacement's `on_mount`

**Location:**
- Ordering rules (silent on `on_mount`).
- `_mount_values_changed` step 3 ("read and record the current native value before the first write").
- Testing: "an application-set hugging value from `on_mount` … survives a stretch being added and then removed".

**Violated invariant:** the same program produces the same native hugging and compression, and the same restored originals, in Transactional and Direct Mode.

**State sequence.** A child has `views(stretch=1)` and an `on_mount` that calls `setContentHuggingPriority_forOrientation_(500, axis)`. A create-only prop change forces a remount.
- **Transactional** (`_remount_node`, `mountable_engine.py:720–742`):
  1. `_replace_node_mountable` runs, then the held `on_mount` fires, setting hugging to 500.
  2. Control returns to the parent's `_apply_child_mount_states`, then the hook. It records 500 as the original and writes 1.
  3. When the stretch is later removed, it restores 500.
- **Direct** (`direct_remount_node`, `mountable_engine.py:455–462`; `direct.py:2679–2691`):
  1. `after_swap` calls `_sync_native_parent(parent_nf)`. The hook records 250 (the default) as the original and writes 1.
  2. The held `on_mount` fires afterwards and writes 500, so the stretch is broken (hugging 500).
  3. When the stretch is later removed, it restores 250, erasing the application's value.

**Impact:** a mode-parity defect in a feature whose whole point is safe restore. The specified test only covers the initial mount, where both modes fire `on_mount` before the parent sync (`direct.py:2584`), so it does not catch this.

**Remedy:** specify the ordering. Either the hook must observe values only after the child's `on_mount`, or Direct `after_swap` must defer the parent hook until after the held `on_mount`, for example by having core run the hook for that parent after `direct_remount_node` returns. Add the remount case to the ordering rules.

**Closure test:** the `on_mount` hugging test, run through a remount of a weighted child in both modes. Assert the live hugging after the remount and after the stretch is removed.

### [P2-4] Size props turn off `translatesAutoresizingMaskIntoConstraints` one way and break frame-placed views outside stacks

**Location:** Size Props: "They are props on the child because they hold in every container"; "When a constraint is first added, the view's `translatesAutoresizingMaskIntoConstraints` is turned off"; constraints removed on `None` and on dispose.

**Violated invariant:** a size prop only bounds the view. It never changes how the parent positions the view, and clearing the prop restores the previous state.

**Reproduction:**
- **N4, plain `view` parent.** `view` (single child, placed by `setSubviews_` at `native_host.py:390–393`) holds a child with frame `((10,20),(200,30))`.
  1. Setting `min_width=100` turns TAMIC off and adds `width >= 100`. After layout the child is **100** wide, so a "minimum" shrank it.
  2. Setting the prop back to `None` removes the constraint, but TAMIC stays off and the width stays 100. The `frame` prop no longer controls geometry.
- **N5, window root.** `_attach_direct_root` and `_apply` call `setContentView_`, which turns TAMIC back on. A required size constraint then competes with the window's autoresizing constraints, and the content overflows silently (800 wide in a 480 window).

**Impact:** wrong geometry in every non-stack container, irreversible within a mount, and a mismatch between the claim ("hold in every container") and reality.

**Remedy:** turn TAMIC off only for children of auto-layout-managed parents (stack arranged subviews, which already have it off), or record and restore the original TAMIC. Then do one of the following, and state which:
- restrict size props to stack children;
- define plain-`view` and root behaviour, for example by mapping to `frame` or the window's `contentMinSize`.

**Closure test:** native tests for a `view`-parented child and a root view with each size prop. Assert the frame and TAMIC after the prop is set and after it is cleared.

### [P2-5] The core hook is made a prerequisite without showing that the existing seams fail

**Location:**
- Core: Mount Value Hook › Problem.
- Status ("two parts need separate approval").
- "Components this design would change: `pyrolyze`".

**Violated invariant:** a scope-widening prerequisite must trace to demonstrated necessity (common check; backend plan lines 218–219).

**Evidence:** see "Problem, requirement provenance, and scope" above. In short:
- `_apply_child_mount_states(parent, children, states, old_states)` already delivers each child's old and new `mount_values` at all three sites, including value-only changes.
- Qt implements stretch through that seam.
- AppKit already receives every disposal (`dispose`, `dispose_all`) to drop records keyed by stack.
- The early return the design cites is AppKit's own code.

**Impact:**
- It puts a change to `mountable_engine.py`, used by every backend, on the critical path of an AppKit-only feature.
- It requires a core-owner consult the plan reserves for missing seams.
- It enlarges the regression surface. The added cost at every call site includes Qt, which overrides `_dispose_node_subtree` (`pyrolyze_qt6/engine.py:92–97`) where `_mount_parent_released` would be inserted.

**Remedy:** design the AppKit-local route first:
- the per-child diff inside `_AppKitEngine._apply_child_mount_states`, run before the early return or with the early return limited to placement;
- record cleanup in `dispose` and `dispose_all`.

Show concretely where it fails, if it does. If it does not fail, move the core hook to a separate optional proposal under "Findings Outside This Design", with its evidence and expected benefit. Keep the core-owner gate on it either way.

**Closure test:** design review. The revised design contains either a concrete failing case for the local seam, or no core prerequisite.

### [P3-1] min/max validation is unspecified for sparse updates, and AppKit resolves the conflict silently

**Location:** Size Props: "A minimum greater than the maximum is a `ValueError`".

**Sequence:**
1. Render 1 sets `min_width=50, max_width=100`.
2. Render 2 changes only `min_width=150`.
3. `_apply_changed_props` receives only `{min_width: 150}` (`mountable_engine.py:904–923`; Direct `direct_patch_props` is sparse too).
4. A check on the changed props alone passes. The result is required `>= 150` plus required `<= 100`.

N6 shows AppKit silently picks 150, with no error and no log.

**Impact:** silent constraint breaking, contrary to the stated guarantee.

**Remedy:** specify validation against the merged effective values (`node.effective_props` merged with the changes, or the backend's size records) before any constraint is changed.

**Closure test:** the sparse update above, in both modes, raises `ValueError` before any constraint changes.

### [P3-2] `stretch=0` is rejected although the design claims Qt semantics where 0 means "no stretch"

**Location:** Stack Parameters table ("an integer of at least 1"); Stretch: "This matches Qt, where a stretch of 0 means the widget does not take extra space".

**Sequence:** an author writes Qt-style `views(stretch=1 if expanded else 0)`. When `expanded` becomes false, validation raises. Through P2-2, that blanks the window in Transactional Mode or retires the root in Direct Mode.

**Impact:** an interface-shape trap with root-wide consequences, and a parity claim that contradicts the valid range.

**Remedy:** either accept 0 as "not weighted", equal to `None`, or drop the Qt-parity sentence and document the rejection explicitly.

**Closure test:** a parameter test for `stretch=0` that matches whichever behaviour is chosen.

### [P3-3] `_mount_parent_released` is misnamed and its error and once-only semantics are undefined

**Location:** Interface (`_mount_parent_released`, "Called once before `parent`'s native object is disposed"); Call sites (`_dispose_node_subtree` for every node); `_mount_parent_released` section ("For any view, drop its size-constraint records"); Errors (covers only `_mount_values_changed`).

**Problems:**
1. **Name and scope.** The hook fires for every disposed node, leaves included, and the design uses it to clean up prop-owned size constraints. The name says "parent" and "mount". A later core change that restricts it to nodes with children, as the name suggests, would leak the size records of leaf views.
2. **Errors.** A raise inside `_dispose_node_subtree` or `_replace_node_mountable` aborts the remaining sibling disposals and the old mountable's deferral. The design gives no error semantics for this.
3. **Once only.** Direct teardown re-releases a node whose earlier release raised part-way (`direct.py:2876–2887`), so core cannot guarantee "at most once".

**Remedy:**
- Rename the hook (for example `_native_released`), or move size-record cleanup to `dispose` and `dispose_all`.
- State that the hook must be idempotent and must not raise, or define how core contains a raise.
- Drop the "at most once" promise, or have core track which objects it has already released.

**Closure test:** a core test that disposes a leaf and checks the hook fires for it. A Direct test where the hook raises during release, then teardown completes and the hook runs idempotently.

## 2. Invariant analysis

| Invariant | Verdict |
| --- | --- |
| Constraint outlives its child | Holds. Weight constraints that involve a removed view are deactivated by `removeFromSuperview` in both the removal path and `dispose` (N3). The backend only deactivates its own references, which is harmless when they are already inactive. Single-view size constraints stay on the view (N3) and are dropped through the parent-release and `dispose_all` paths. |
| Duplicate constraints | Holds. The whole stretch set is rebuilt in one pass, and size constraints map one-to-one to props. |
| Weights across reorder and anchor-c1 removal | Holds. Reorder keeps the weights (N2). Removing c1 marks the set dirty and rebuilds it. In Direct Mode, released children stay arranged until the parent sync, because disposal is deferred for the whole flush (`direct.py:1806`). |
| Stale records via `id()` reuse | Holds as specified. Every departing child is kept alive by the old attachments tuple until the hook runs. Stack and size records are dropped before `dispose`. `dispose_all` clears everything after partial failures, including nodes orphaned by a failed Transactional pass. The records do no identity check, so this depends on that ordering. Keep it explicit if the P2-5 route changes. |
| Hook fires on value-only changes | Holds. Direct resyncs on selector change (`direct.py` `_reconcile_children`, `sel_changed`). Transactional calls at every site. The AppKit early return does not suppress a separate hook. Violated in effect for reorders, see P2-1. |
| Validation before native change | Violated (P2-2). |
| Mode parity of record and restore | Violated on remount (P2-3). |
| Zero cost or no behaviour change for Qt, Tk and DearPyGui | Plausible for subclass overrides. Construction-time detection misses instance monkeypatching, which is speculative and not filed. `_mount_parent_released` is an ungated no-op call. Qt's `_dispose_node_subtree` override wraps `super()`, so placement is unaffected. The residual risk is the core change itself, see P2-5. |
| Unsatisfiable required constraints | Required size constraints lose silently against other required constraints (N5, N6). Partly filed as P3-1. The root-view case is folded into P2-4. Weights at 749 are not probed. Open Question 1 already defers this to native tests, and it is not filed. |
| Blast radius and gating | The core-owner gate is stated correctly. Necessity is not demonstrated (P2-5). |

## 3. Risks and next action

**Residual risks not filed** (status quo or speculative):
- The Transactional partial-failure path can run removed children's `on_unmount` twice. This is a core status-quo defect. P2-2 makes it easier to trigger, but it should be recorded separately as a core finding.
- Visibility detach of a weighted child could drop the cross-view weight constraints. N7 was inconclusive headless. Open Question 2 should be extended to the case of a weighted child that is detached and then reattached.

**Next action** (the lane owner revises the design text; no implementation):
- **P2-1:** re-assert spacing and visibility on reorder.
- **P2-2:** move validation to selector resolution and correct the failure text and test.
- **P2-3:** specify the remount ordering relative to `on_mount`.
- **P2-4:** define the TAMIC lifecycle and the behaviour of size props outside stacks.
- **P2-5:** evaluate the AppKit-local seam first, and demote the core hook to an optional, separately gated proposal unless a concrete failure is shown.
- **P3 items:** take as text fixes.

Re-review then checks only these IDs.
