# AppKit Layout Mounts Design — Consistency-AXIS REVIEW

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitLayoutMountsDesign.md` at `fa53dfebc8484e7ecabf018b6842cde7806f2142`. Its status line reads "Design, not yet reviewed … does not authorize implementation". This is a draft-stage design review.
**Baseline:** pyrolyze-appkit `fa53dfebc8484e7ecabf018b6842cde7806f2142`; pyrolyze `2fc0425b107f80f3407bfecb0fba740acc704a74`. I read sources from git-archive snapshots at the tuple. I checked the live HEADs at the start and the end, and both matched the tuple. The design file and `mountable_engine.py` in the snapshots are byte-identical to `git show` at the tuple. The live appkit tree has only two untracked review-prompt files. I used `pyrolyze-qt6` at `f13218b` for comparison only.
**Date:** 2026-12-10
**Axis:** Consistency. I checked the document against its controlling graph: the source analysis, the accepted backend plan and checkpoint, the core rules, and the cited core and AppKit code, plus whether its Native Facts and Testing sections can be reproduced and satisfied. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO.** 0 P0, 0 P1, 4 P2, 3 P3. I pre-commit to GO on a revision that resolves P2-1, P2-2, P2-3 and P2-4 as specified.

---

## 0. Evidence base

- **Design and analysis.** I read the design in full. Per the Surface mandate, I read Author View, Stack Parameters, Named priorities, Validation and Size Props first and cold. I read `dev-docs/AppKitLayoutMounts.md` in full.
- **Controlling documents.** `dev-docs/AppKitNativeBackendPlan.md` lines 80–93, 205–225, 270–320 and 390–410. `dev-docs/AppKitNativeBackendPlan-Checkpoint.md`, the consult rule at line 49. `AGENTS.md`, `dev-docs/README.md`. Core `dev-docs/ApiDesignRules.md` in full. Core `dev-docs/DirectModeDesign.md`, the failure-semantics lines 10, 167 and 296–322. I grepped `SemanticUiLibraryDesignRules.md` and `PackageStructureRules.md` for an "enum rule" and found none.
- **Core code at the tuple (`pyrolyze/src/pyrolyze/`).**
  - `backends/mountable_engine.py`:
    - `direct_sync_children` 479–540, including the early return at 529–535 and `_apply_child_mount_states` at 537.
    - `direct_remount_node` 409–465. `_remount_node` 720–742. `_replace_node_mountable` 744–781.
    - `_try_incremental_mount_children` 1217–1312, including the unconditional `_apply_child_mount_states` at 1311.
    - `_mount_children_in_frame` 1314–1407: unmount of removed children 1366–1367, apply at 1400, dispose at 1401–1402.
    - The base `_apply_child_mount_states` 1409–1416. `_selector_values_satisfy_mount_point` 1670–1682. `_dispose_node_subtree` 1696–1706. `_forget_mountable_events` 1766–1776.
    - `_build_mount_states_from_attachments` 1805–1830. `_mount_instance_key` 1909–1923, which fills in keyed defaults only. `_same_child_attachments` 2151–2167.
    - `_apply_mount_props` and `_apply_changed_props` skip `setter_kind is None` (875, 918). `direct_patch_props` skips `MISSING` (354).
  - `backends/mounts.py`: `MountedRef.mount_values` 26–36, `mount_values_for` 648–654.
  - `backends/model.py`: `MountParamSpec` 133–137, `MountState` 206–211.
  - `runtime/direct.py`: `after_swap` 2679–2706, `_sync_native_parent` 2833–2838, `_unmount_child_fiber` 2869–2896 (the dropped children are released before the parent is resynced), `_release_native` 2917–2923.
- **AppKit code at the tuple (`src/pyrolyze_appkit/`).**
  - `native_host.py`:
    - The engine's `__init__` passes `dispose_mountable=self._dispose_unless_deferred` (47–62).
    - `_capture_native_placement` and `_restore_native_placement` 206–218.
    - The `_apply_mount_props` and `_apply_changed_props` wrappers 253–264. `dispose`/`dispose_all` 333–363.
    - `_apply_child_mount_states` 365–395: early return at 369–370, reorder by `removeArrangedSubview_` plus `insertArrangedSubview_atIndex_` at 381–388, and the plain `view` placed with `setSubviews_` at 389–392.
    - The root receives an autoresizing mask (434–435, 446–447). The `_publish` failure path calls `_clear_native_tree` (464–469). `_clear_native_tree` 481–515.
  - `_proof_manifest.py` 19–60. `_curated_generation.py` 20–50 (`_DESCRIPTORS`, `_HEADER`, `_literal`).
- **Qt comparison.** `pyrolyze-qt6/src/pyrolyze_qt6/box_layout.py` 15–66 calls `mount_values_for` inside placement. The generated `MountParamSpec(name="stretch", …)` is in the Qt generated families.
- **Native probes.** Throwaway scripts in the review scratch directory, not committed, run headless with PyObjC 12.2.2 on macOS 26.6.2:
  - Stretch in a 600-point row with a 46-point gutter. At priorities 749, 750 and 999: plain views 1:1 gave **277, 46, 277**; 1:2 gave **185, 46, 369**; no view was ambiguous.
  - Labels 1:2 with hugging lowered gave frame widths 189/46/373 under both GravityAreas and Fill. That is consistent with the design's "alignment widths 185 and 369". Without lowered hugging the labels did not grow.
  - Default distribution −1. NSView hugging 250, compression 750. Label hugging 251. Translates-autoresizing-mask is off after `addArrangedSubview:`. Default custom spacing is `FLT_MAX`. Default visibility is 1000. `detachesHiddenViews` is true.
  - Remove, `removeFromSuperview`, then re-insert: spacing and visibility reset to the defaults. **This confirms the design's claim.**
  - **The reorder sequence used by `_AppKitEngine._apply_child_mount_states`** (`removeArrangedSubview_` then `insertArrangedSubview_atIndex_`) also resets spacing and visibility on the moved child. Weight constraints stay active across that reorder.
  - A plain-view child with an autoresizing mask, translates-autoresizing-mask turned off and a `width >= 46` constraint shrank to width 46 when its container grew to 400. After the constraint was removed, translates-autoresizing-mask stayed off and the width did not track the container.
  - Reading `customSpacingAfterView:` on a view that is not arranged raises `NSInternalInconsistencyException`.

## Surface section (read cold first)

- **Placement.** Stack parameters go on `AK.mounts.views(...)`. Size props go on every view kind. Named priorities sit in a new hand-written module, `pyrolyze_appkit.layout.Priority`.
  - The parameter placement matches Qt (`UI.mounts.widget(stretch=1)`, `box_layout.py:58–62`), so authors will find stretch where Qt authors look.
  - `Priority` lives outside `AppKitUiLibrary`. The second Author View snippet uses `Priority.detach_only_if_necessary` without showing its import (design lines 62–73).
- **Names.**
  - `stretch` and `spacing_after` read clearly.
  - `hugging` and `compression` mean nothing to an author who doesn't know Auto Layout. The table only names the native selector (lines 90–91), not the direction of effect (see P3-3).
  - `visibility` is a priority, not a boolean. The table explains that.
- **Defaults and unset.** Every mount parameter is stated to default to `None`, meaning "unmanaged" (line 82). Removing a value restores the recorded original (lines 380–384). That lifecycle pair is complete, except across reorders (P2-1).
  - Size props unset only through an explicit `None`. Leaving a prop out is sticky (core skips `MISSING`, `mountable_engine.py:354`), which is the opposite of the mount-parameter omission rule. That matches ordinary core prop semantics and the design says `None` (line 145), so I don't file it, but the asymmetry is worth one sentence in Size Props.
  - Size-prop removal does not undo the translates-autoresizing-mask change (P2-2).
- **Cross-backend shape.** A shared vocabulary is consciously declined (line 35). `stretch` rejects 0 (line 89) while claiming to match Qt's "stretch of 0" (line 169). Qt accepts `stretch=0`. P3-2.

## Problem, requirement provenance, and scope

- **Requested outcome.** The operator asked: "Create a detailed design doc for the appkit mount change", developing `AppKitLayoutMounts.md`. A design only, with no phasing. The design is a design with no phasing, and the status block correctly withholds implementation authority.
- **Component authorization.** The design changes `pyrolyze` (engine and generic backend) and `pyrolyze-appkit` (line 37). It marks the core hook as needing the core owner's agreement and its own review (lines 6–8). That is consistent with `AGENTS.md` ("Do not change shared lifecycle or compiler semantics without consultation") and checkpoint line 49. The marking itself is correct.
- **Necessity of the core hook.** It is not established. See P2-4. Each argument in Problem (lines 187–196), checked against the code:
  1. **"Early return loses value changes."** The early return is in AppKit's own override (`native_host.py:369–370`), which AppKit can change.
  2. **"Receives MountState groups, not a per-child difference."** Every `MountState.objects` entry is a `MountedRef` carrying the child's own `mount_values` (`mountable_engine.py:1818–1824`), and the old states arrive in the same call. Qt already diffs and applies them inside placement (`box_layout.py:22–27, 58–62`). This is a convenience argument, not a blocker.
  3. **"Never told that a child left because its parent was disposed or replaced."** The design itself says nothing on such children needs restoring (lines 300–302). The engine already receives parent disposal through its `dispose_mountable` callback (`native_host.py:61`) and `dispose_all` (`native_host.py:353`), which suffices to drop Python records.
  - So the backend-local route exists and is not evaluated, yet the design makes AppKit delivery depend on an unapproved core change. That is an unsupported prerequisite.
- **Deferred items not re-litigated.** The use of mount selector values, split and grid containers, moving Qt onto the hook, and the outcomes of the two findings at lines 548–564.

## 1. Findings

### [P2-1] A stack reorder silently drops `spacing_after` and `visibility` on moved children, and the design says reorders need no work

- **Location:** design lines 389 ("`order_changed` needs no work for a stack, because nothing is stored by index") and 163–165 (only stretch is considered under reorder). Native Facts at line 467 shows the design knows that leaving the stack resets spacing and visibility. The reorder code is `native_host.py:381–388`.
- **Violated invariant:** "Changing a parameter … never remounts the child" (lines 76–78), and values stay applied while the authored values are unchanged. Also analysis requirement 1 ("apply them on every reconcile, including when order is unchanged", `AppKitLayoutMounts.md:220–222`).
- **Reproduction:** native probe, with the exact sequence `_apply_child_mount_states` uses.
  1. Arrange `[a, g, b]` and `setCustomSpacing_afterView_(24, b)`.
  2. `removeArrangedSubview_(b)`, then `insertArrangedSubview_atIndex_(b, 2)`.
  3. `customSpacingAfterView_(b)` is now `FLT_MAX`. The visibility priority resets to 1000 the same way.
  - The core diff reports no change for `b`: its `(mount_point, values)` is equal, so only `order_changed=True` arrives (design lines 262–268). The AppKit `_mount_values_changed` does nothing for an order change.
  - `_ChildLayout.applied` still records 24, so the skip-if-equal logic never fires either.
- **Impact:** a keyed list of stack children with `spacing_after` or `visibility` loses them whenever a child moves. Native state then disagrees with both authored values and backend records. This hits both runtime modes, because both reach `_apply_child_mount_states`.
- **Remedy:**
  - State that a stack must re-apply per-stack values (spacing and visibility) for every child AppKit re-inserted, or for all managed children, when `order_changed` is true, using `children` and the records.
  - Or make the AppKit reorder avoid `removeArrangedSubview_` (probe the alternative first).
  - Correct line 389 and add a Native Facts row: "reorder via remove/insert resets spacing and visibility".
- **Closure test:** an AppKit native test in both modes. Keyed children with `spacing_after=24` and `visibility=900`; reorder with unchanged values; assert both values hold on the moved child.

### [P2-2] Size props turn off translates-autoresizing-mask on any view, which breaks frame-placed views and contradicts both "hold in every container" and the analysis's rule

- **Location:** design lines 131–133 ("they hold in every container") and 142–146 (translates-autoresizing-mask turned off on first constraint; only the constraints are removed on `None`).
- **Violated invariant:** analysis `AppKitLayoutMounts.md:108–111`: "The backend must turn it off only for views it constrains directly…". Also the plan's layout contract (`AppKitNativeBackendPlan.md:300–303`).
- **Current placement code:** the root is placed with an autoresizing mask (`native_host.py:434–435, 446–447`). A plain `view` places its child with `setSubviews_` and frame placement (`native_host.py:389–392`).
- **Reproduction:** native probe.
  1. A plain container 300×200 holds a child 300×200 with width- and height-sizable autoresizing.
  2. Apply `min_width=46` as designed: translates-autoresizing-mask off, `width >= 46` required.
  3. Resize the container to 400×250 and lay out. The child's width becomes **46**, so the fill is lost.
  4. Set the prop back to `None` (constraint deactivated). Translates-autoresizing-mask stays off and the width does not track the container (it measured 146 at 500×300).
- **Impact:**
  - `AK.view(min_width=…)` as a window root, or as the single child of a plain `view`, collapses or stops tracking.
  - The set → remove lifecycle does not return the view to its prior state.
  - The departure is not listed in Decisions.
- **Remedy:**
  - Restrict the translates-autoresizing-mask change to views whose parent positions them with constraints (stack-arranged views already have it off), or define how size props apply to root and plain-view children.
  - Record and restore the original translates-autoresizing-mask value when the last size constraint is removed.
  - Replace "hold in every container" with the actual scope, and add the departure to the Decisions table.
- **Closure test:** native tests for `min_width` and `max_width` on the window root, on a plain-view child and on a stack child. Assert the frames after a container resize, and assert the original translates-autoresizing-mask value and fill after a reset to `None`.

### [P2-3] The failure semantics are misstated, and the Testing bullet "validation errors leave the stack unchanged" cannot be satisfied

- **Location:** design lines 121–126 (Validation) and 508 (Testing), against lines 296–297 (Ordering rule 1: placement first, then the hook) and lines 309–315 (Errors).
- **Violated invariant:** agreement with the code and with the plan. `AppKitNativeBackendPlan.md:272–276` says the backend does not "invent an atomic rollback guarantee for a partially applied native update".
- **State sequence (Transactional):**
  1. A new child arrives with `views(hugging=0)`.
  2. `_apply_child_mount_states` inserts it into the stack (`native_host.py:383–388`).
  3. The hook then validates and raises `ValueError`.
  4. `NativeAppKitHost._publish` catches the error and runs `_clear_native_tree` (`native_host.py:464–469`). That disposes every object and sets an empty content view; `accepted=None` (line 483).
  - The old UI is not kept, and the stack had already changed before validation ran.
- **State sequence (Direct):** the fault retires the root (`direct.py:2833–2838`). The stack is likewise already mutated.
- **Internal contradiction:** "validates … before it changes anything natively for that parent" (line 121) cannot hold when the hook runs after placement (line 296).
- **Impact:** the design's error contract and one required test cannot be met by any implementation of the design as written. A bad parameter value blanks the window rather than keeping the old UI.
- **Remedy:** choose one of these, and update Validation, Errors and Testing to match the real host behavior (tree cleared in Transactional Mode, root retired in Direct Mode):
  - Validate selector values earlier, at selector resolution or in `_apply_child_mount_states` before placement, which keeps the AppKit-local route open.
  - Or state the actual outcome: Transactional clears and rebuilds, Direct retires.
- **Closure test:** both runtime modes. An invalid `hugging` on an arriving child; assert the documented observable outcome (error type and message, and the host or root state).

### [P2-4] The core hook is made a prerequisite without showing that the existing backend-local route fails

- **Location:** design lines 3–10 (two parts need separate approval), 183–196 (Problem) and 323–329 (AppKit depends on the hook). Checkpoint line 49 says to stop and consult "if required seams demand shared runtime/compiler changes".
- **Violated invariant:** an infrastructure prerequisite needs concrete evidence that the supported route cannot meet the requirement (common check), and the plan's "required" seam test.
- **Evidence the route exists:** see Problem and scope above.
  - Per-child values are already delivered: `MountedRef.mount_values` (`mountable_engine.py:1818–1824`) and `mount_values_for` (`mounts.py:648–654`).
  - The old and new states, which include removed and replaced children, arrive in the same `_apply_child_mount_states` call at all three sites. They are `old_mount_states`, and removed children are still in them.
  - Parent disposal reaches the engine through `dispose_mountable` and `dispose_all`.
  - Qt implements exactly this pattern (`box_layout.py`). The analysis itself cites it as precedent (`AppKitLayoutMounts.md:54–56`).
  - The design neither cites this nor shows a case the local route cannot handle.
- **Impact:** AppKit delivery is gated on a core-owner approval that may be refused, with no stated fallback. A core change becomes a blocking prerequisite on the strength of convenience arguments.
- **Remedy:**
  - Add a section that evaluates the AppKit-local route: remove the early return or diff `old_states`/`states` in the override, and drop records in `dispose`/`dispose_all`.
  - Either show a concrete case it cannot handle, which makes the hook a demonstrated necessity, or make the hook an optional core improvement and design the AppKit change to stand on the local route.
- **Closure test:** a review check that the revised design names the failing case, or that its AppKit section stands without the core hook.

### [P3-1] The "Decisions And Changes From The Analysis" table is incomplete

- **Location:** design lines 512–524.
- **Departures that are absent from the table:**
  - Error handling. The analysis says "errors are collected, and the backend's fault handling decides" (`AppKitLayoutMounts.md:329–331`). The design says "does not collect errors" (line 313).
  - Placement recovery. Analysis requirement 6 says `_capture_native_placement` and `_restore_native_placement` "must also restore mount values and backend constraints" (`AppKitLayoutMounts.md:238–240`). The design says they "stay as they are" (line 421).
  - Departure sentinels. The analysis uses `old_values` and `new_values` of `None` with a single `mount_point` (`AppKitLayoutMounts.md:281–283`). The design uses empty frozendicts plus `old_mount_point`/`new_mount_point` of `None` (lines 228–233). The mount-point split is listed; the sentinel change is not.
  - Constraint registry. The analysis registers constraints "by parent, child and role" (`AppKitLayoutMounts.md:230`). The design keeps them per stack and per view (lines 352–354).
  - The translates-autoresizing-mask rule (P2-2).
- **Impact:** an auditor can't trust the table as the full set of departures from the analysis.
- **Remedy:** add these rows, each with a rationale.
- **Closure test:** a line-by-line diff of the analysis's Adapter Requirements and Backend Hook sections against the table.

### [P3-2] `stretch` rejects 0 while claiming Qt parity

- **Location:** design lines 89 ("an integer of at least 1") and 168–169 ("This matches Qt, where a stretch of 0 means the widget does not take extra space").
- **Violated invariant:** the portability claim in the analysis (`AppKitLayoutMounts.md:370–371`, same meaning across backends). Qt accepts `stretch=0` (`box_layout.py:58–62`).
- **Reproduction:**
  - `mount(UI.mounts.widget(stretch=0))` is valid in Qt.
  - `mount(AK.mounts.views(stretch=0))` raises `ValueError` under the Validation section.
- **Impact:** source that ports from Qt fails at runtime. After release, changing this is a behavior change, but a widening one, so P3.
- **Remedy:** accept 0 as "not weighted" (the same as `None`), or state the divergence and give the reason.
- **Closure test:** a validation test for `stretch=0` matching the documented choice.

### [P3-3] The `Priority` namespace conflates two AppKit priority domains, cites a rule that doesn't exist, and the hugging and compression semantics are undocumented for authors

- **Location:** design lines 99–117 and 90–91.
- **Problems:**
  - One `Priority` class mixes `NSLayoutPriority` values (`required`, `high`, `low`, `drag_cannot_resize_window`) with `NSStackViewVisibilityPriority` values (`must_hold`, `detach_only_if_necessary`, `not_visible`). There are two names for 1000 in different domains. That conflicts with core `ApiDesignRules.md` "Keep one concept in one place".
  - The justification "falls outside the repository's enum rule" (line 103) cites a rule that I found in none of the controlling documents. The only enum rule is about accessor enums (`AppKitNativeBackendPlan.md:282`).
  - The hugging and compression rows give only the native selector, not the author-visible meaning: a higher value resists growing or shrinking.
- **Impact:** authors can pass layout constants to `visibility` and the reverse with no signal, and the rationale can't be audited. Renaming after release would be a break, but it is limited to a small helper module, so P3.
- **Remedy:**
  - Split the namespace (for example `LayoutPriority` and `VisibilityPriority`), or state why they are deliberately merged.
  - Drop the phantom rule citation, or cite the real source.
  - Add a one-line author meaning for `hugging` and `compression`.
- **Closure test:** a doc check, plus the native constant test already planned (line 116).

## 2. Invariant analysis

**Verified accurate**

- **Call sites.** There are three `_apply_child_mount_states` call sites (1311, 1400, 537).
  - In `_mount_children_in_frame`, removed children are unmounted before the apply and disposed after it.
  - In `_try_incremental_mount_children`, apply is unconditional at 1311. That matches "when the attachments changed" for the hook.
  - Direct Mode releases dropped children before the parent sync (`direct.py:2869–2896`).
- **Attachments.** The tuple shape is `(mountable, slot_id, mount_point, values)`, and the values are the same as `mount_values_for`.
- **Selector check.** `MountParamSpec(name, annotation, keyed, default_repr)`. `_selector_values_satisfy_mount_point` rejects unknown names and requires a non-`None` `default_repr`, so `'None'` satisfies it. Non-keyed defaults are not injected into the values, so "a selector without parameters" yields empty values as claimed.
- **Lifecycle placement.** The proposed `_mount_parent_released` placement within `_dispose_node_subtree` and `_replace_node_mountable` is consistent with the code order. `_replace_node_mountable` calls `_forget_mountable_events(old)` before the parent's resync, so the `_event_nodes`-based `released` rule correctly marks replaced children in both modes. Direct remount resyncs through `after_swap` → `_sync_native_parent`.
- **Teardown.** `_clear_native_tree` runs `unmount` under `deferred_disposal`, then `dispose_all`. That is as described.
- **Catalog.** `_proof_manifest` shares one parameterless `views` spec. `_literal` has a closed `_DESCRIPTORS` tuple.
  - Minor implementation note, not a finding: `_HEADER` (`_curated_generation.py:27–34`) must also import `MountParamSpec`.
- **Native Facts.** I reproduced the 1:1 and 1:2 widths, the defaults, the translates-autoresizing-mask behavior after `addArrangedSubview:`, and the reset on removal. Priority 749 gave the same results as 750 and 999 in these cases. The squeeze behavior under compression is still open, as the design states (lines 475–477, 528–530).

**Minor inaccuracies, not filed separately**

- "Every reconciliation … ends in `_apply_child_mount_states`" (line 200). Direct `direct_sync_children` returns early on unchanged attachments (529–535). The claim is harmless for the hook.
- The incremental row's "None" removed children (line 205). A remounted child in that path still departs as a replaced mountable. The design's Replacement section covers it.

**Hook-interface completeness**

- `MountValueChange` carries what the AppKit apply consumes. The kind needed for the error message can be read from `_event_nodes`.
- The non-empty rule is safe for stacks, which have one mount point and no `released=False` departures today. It is also safe for the deferred grid case (keyed values are non-empty) and the split case (`order_changed`).
- The `released=False` restore branch (line 371) is unreachable for stacks today. That is benign.

**Testing**

- The generic backend has `MountParamSpec` support (`testing/generic_backend/engine.py:141`), so the core recording tests are plausible in both modes.
- Two AppKit bullets are not satisfiable as written: line 508 (P2-3), and a reorder case that does not check spacing or visibility (P2-1).

## 3. Risks and next action

- **Remaining risks after the fixes:** priority 749 under squeeze is unprobed. The interaction with `detachesHiddenViews` is unprobed. Window content view behavior under translates-autoresizing-mask changes was not probed here; only plain-view children were.
- **Next action:** the author revises the design.
  1. Add reorder re-application for per-stack values (P2-1).
  2. Scope the translates-autoresizing-mask change and restore it (P2-2).
  3. Correct the failure semantics and the validation timing (P2-3).
  4. Evaluate the AppKit-local route and either demonstrate that the hook is necessary or decouple from it (P2-4).
  5. Complete the Decisions table and fix the `stretch=0` and `Priority` items (P3-1 to P3-3).
  6. Re-review on the revised SHA.
