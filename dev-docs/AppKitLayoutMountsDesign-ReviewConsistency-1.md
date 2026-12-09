# AppKit Layout Mounts Design — Consistency-AXIS REVIEW (Round 2)

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitLayoutMountsDesign.md`. This is the uncommitted working-tree revision on top of HEAD `fa53dfebc8484e7ecabf018b6842cde7806f2142`, reviewed from a read-only snapshot with sha256 `b575c547bdcfeb340e8e0b58341b099084e3aafd670584c7916083266e091b9a`. Its status reads "Design, under review … does not authorize implementation". Remediation round 1 of a maximum of 2. Date 2026-12-10.

**Baseline:**
- pyrolyze-appkit `fa53dfe`. pyrolyze `2fc0425b107f80f3407bfecb0fba740acc704a74` (reference only).
- I checked the snapshot hash, the live working-tree copy, both HEADs and the remediation plan hash (`d6ededfe…`) at the start and at the end. All matched, and the live copy is byte-identical to the snapshot.
- Code was read from git-archive snapshots at the tuple. The round-1 object was read with `git show fa53dfe:dev-docs/AppKitLayoutMountsDesign.md`.
- `pyrolyze-qt6` was read live, for reference only.

**Date:** 2026-12-10

**Axis:** Consistency. The document is checked against its controlling graph: the source analysis, the backend plan and checkpoint, the A1 seam record, the core rules, and the core and AppKit code it cites. I also checked that its Native Facts can be reproduced and its Testing section satisfied, and that the round-1 Consistency findings are closed. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO** — 0 P0, 0 P1, 1 P2, 6 P3. I pre-commit to GO on a revision that resolves P2-1 as specified.

---

## Prior-finding closure table

All four round-1 P2 counterexamples were re-run or re-traced against the revised text. The native probes were re-run on macOS 26.6.2 with PyObjC 12.2.2, headless.

| ID | Disposition claimed | Verified on revised object | Status |
| --- | --- | --- | --- |
| C-P2-1 (convergent S-P2-1) — a reorder drops `spacing_after` and `visibility` | Step 4 re-asserts managed spacing and visibility after any placement change. New Native Facts row. New reorder test. | **Probe re-run:** `removeArrangedSubview_` then `insertArrangedSubview_atIndex_` resets spacing to `FLT_MAX` and visibility to 1000; hugging stays at 500. The design now records this (Native Facts) and re-asserts it (step 4, lines 341–345). The "`order_changed` needs no work" sentence is gone. **Extra probe:** inserting or removing a *sibling* does not reset another view's spacing or visibility (24/900 and 12/800 held). So limiting step 4 to "step 1 changed the arrangement" is enough, including the remount case where `_restore_native_placement` inserts outside step 1. The old view is still arranged at that point because disposal is deferred (`mountable_engine.py:1200, 1703–1704`; `direct.py:1806`), so step 1 removes it and step 4 runs. The Testing reorder bullet covers both values. | Closed |
| C-P2-2 (convergent S-P2-4) — size props turn off `translatesAutoresizingMaskIntoConstraints` and break frame-placed views | The backend never changes the flag. Size props work only on stack children. Decisions row and Findings 5 added. | **Probe re-run** of the original sequence. Round-1 behaviour gave width 46 after the resize, 146 after the constraint was removed, and the flag stuck off. The revised behaviour (flag untouched, no constraint) gave 400 and then 500, with the flag on. Lines 162–169 now state the real scope, and "holds in every container" is gone. The departure from analysis line 129 is in the Decisions autoresizing row. | Closed. New P3-5 is about the creation wording of this mechanism. |
| C-P2-3 (convergent S-P2-2) — validation after placement, false failure outcome | Validation moves into an override of `_resolve_selector_mount_point`. The table gives per-mode outcomes. | **Re-traced.** Every resolution path calls `_resolve_child_mount` → `_resolve_selector_mount_point` (`mountable_engine.py:1628`). The callers are `_flatten_native_mount_attachments` (1602), the incremental prepared loop (1269, before any `update` at 1279), `direct_sync_children` (507/522, before `_apply_child_mount_states` at 537), and Direct create-time resolution (`direct.py:2799`, which swallows the error at 2805–2806). Raising instead of returning `None` does not change selector fallback: the override raises only on a match, and core would have returned that match first (1633–1634). The outcomes match the code: `_publish` clears the tree (`native_host.py:468–473`), and `_sync_native_parent` turns the error into a `_NativeFault` (`direct.py:2835–2838`). One wording slip: "That parent … untouched" (line 146) is not exact, because `_update_node` applies the parent's own changed props before `_mount_children` (`mountable_engine.py:622–630`). The Testing bullet (lines 511–514) does not depend on that wording and can be met. | Closed (wording note in §2; seam-contract residue in P3-1 and P3-2) |
| C-P2-4 (convergent S-P2-5) — core hook as an unsupported prerequisite | The route is now backend-local through existing seams. The hook moves to Findings 3 as optional. | **Re-traced.** Per-child values reach every call site through `MountedRef.mount_values` (`mountable_engine.py:1819–1824`; `mounts.py:26–36, 648–654`). Removed children are still arranged when the apply runs, because disposal is deferred in both modes, so the AppKit step 1 removal path (`native_host.py:375–379`) sees them. Disposal reaches `dispose` and `dispose_all`. No core change is proposed. | Closed (seam-description residue in P3-1) |
| C-P3-1 — incomplete Decisions table | Rows added for error handling, placement recovery, registry, the autoresizing flag, reorders, `stretch=0` and the hook route. | Checked line by line against the analysis's Adapter Requirements (216–245) and Backend Hook (247–366). Every departure is listed except one: requirement 3, "Deactivate it on … dispose" (analysis line 231). The design's `dispose` only drops the size record (line 181). | Closed except that item, re-filed as P3-4 with new probe evidence |
| C-P3-2 (convergent S-P3-2) — `stretch=0` rejected | 0 is accepted as "not weighted". | Lines 101 and 210–212. Qt `box_layout.py:58–62` calls `setStretch(index, int(stretch))`, so 0 is valid there too. | Closed |
| C-P3-3 — `Priority` mixes two domains, cites a phantom rule, and gives no author meanings | Split into `LayoutPriority` and `VisibilityPriority`. Real reason given. Meanings added. Import shown. | Lines 111–130, 102–103 and 67. | Closed (a related bool gap is in P3-3) |

## Changed-range analysis

- **Size of change.** `diff` between `fa53dfe` and the snapshot: +343 and −312 lines over one file. The old sections "Core: Mount Value Hook" (Problem, Interface, Computing the changes, Call sites, Ordering rules, Errors, Cost) and "`_mount_parent_released`" are removed.
- **Added or rewritten:**
  - Status and Scope (pyrolyze-appkit only).
  - "Where The Backend Hooks In".
  - Steps 1–6.
  - "Remount and `on_mount`".
  - Identity-checked records.
  - Size Props scope and sparse validation.
  - Per-mode Validation table.
  - Native Facts rows.
  - Testing (generic-backend section removed).
  - Nine Decisions rows.
  - Later Containers rewritten.
  - Findings 3–5.
- **Every change maps to a disposition** in the remediation plan or to its "Also Applied" list. I found no change outside the dispositions.
- **Architecture.** The removal of the core hook is the architectural change the plan itself declares and authorizes. My findings are not a new architectural root cause:
  - P2-1 is a local defect in the S-P2-3 remedy mechanism.
  - P3-1 to P3-6 are text or contract fixes.

## 0. Evidence base

- **Design.** Read in full. The Surface sections were read first and cold.
- **Analysis.** `dev-docs/AppKitLayoutMounts.md` (fa53dfe), in full.
- **Round-1 inputs.** Round-1 Consistency report in full. Round-1 Safety report: header and P2-2. Remediation plan in full.
- **Controlling documents:**
  - `dev-docs/AppKitNativeBackendPlan.md` 205–225, 268–320 and 390–430.
  - `dev-docs/AppKitNativeBackendPlan-Checkpoint.md` 43–54 (consult rule at 49).
  - `dev-docs/AppKitA1ContractChecks.md` 28–50 and 175–190 ("Seams Proved").
  - `dev-docs/README.md`.
  - `AGENTS.md`.
  - Core `dev-docs/ApiDesignRules.md` and `SemanticUiLibraryDesignRules.md` in full. `PackageStructureRules.md` headings.
- **Core code** (`src/pyrolyze/`):
  - `backends/mountable_engine.py`:
    - Direct seam: 210–303, `direct_patch_props` 333–407, `direct_remount_node` 409–465, `direct_sync_children` 479–540.
    - Updates: `_update_node` 542–640, `_live_value_differs` 652–673, `_mount_node` 709–718, `_remount_node` 720–742, `_replace_node_mountable` 744–781.
    - Prop application: `_apply_mount_props` 863–881, `_apply_changed_props` 904–923.
    - Child reconcile: `_mount_children` 1179–1215, `_try_incremental_mount_children` 1217–1312, `_mount_children_in_frame` 1314–1407, base `_apply_child_mount_states` 1409–1416.
    - Selector resolution: 1595–1683.
    - Disposal and states: `_dispose_node_subtree` 1696–1706, `_build_mount_states` and `_build_mount_states_from_attachments` 1788–1832, `_same_child_attachments` 2151–2167.
  - `backends/model.py`: `UiPropSpec` 80–89, `MountParamSpec` 133–137.
  - `backends/mounts.py`: 26–36, 640–654.
  - `runtime/direct.py`:
    - `_flush_pass` 1797–1815 (deferred disposals).
    - Selector-change resync 2255–2307 and 2334–2335.
    - Create, then on_mount, then parent sync: 2547–2592.
    - `_adopt_body` 2594–2628.
    - Remount and `after_swap`: 2660–2714.
    - `_recreate_natives` 2735–2783.
    - `_resolve_mount_point_for_create` 2785–2806.
    - `_sync_native_parent` 2833–2838, `_unmount_child_fiber` 2869–2898, `_release_native` 2917–2923.
- **AppKit code** (`src/pyrolyze_appkit/`):
  - `native_host.py`:
    - Engine methods: 47–395. The overridden methods are listed at lines 64–365. `_capture_native_placement` and `_restore_native_placement` 206–218. `dispose` and `dispose_all` 327–363. `_apply_child_mount_states` 365–395, with the early return at 369–371.
    - Host: `_apply` 444–447, `_publish` 449–479, `_clear_native_tree` 481–515.
  - `_proof_manifest.py` 1–113 (per-kind `views` spec; signatures derived from `spec.props`).
  - `_curated_generation.py` 20–80 (`_DESCRIPTORS`, `_HEADER`, `_literal`, `_mounts`).
  - Tests list, including `tests/test_direct_mode_appkit.py`, so a both-mode harness exists.
- **Qt comparison.** `pyrolyze-qt6/src/pyrolyze_qt6/box_layout.py` 15–66 (`stretch` via `mount_values_for`). Generated `facade.pyi` uses `minimumWidth` props.
- **Grep.** No backend in the workspace overrides `_resolve_selector_mount_point` or `direct_remount_node`. Only core defines them.
- **Native probes.** Throwaway scripts in the review scratch directory, not committed:
  - Stretch in a 600-point row with a 46-point gutter, at priority 749, 750 and 999: 1:1 gave **277/46/277**, 1:2 gave **185/46/369**. No view was ambiguous.
  - Defaults: distribution −1, `detachesHiddenViews` on, spacing `FLT_MAX`, visibility 1000. The flag is off after `addArrangedSubview:`. Hugging and compression 250/750; a label's hugging is 251.
  - Removal: spacing and visibility reset after leave-and-return and after the engine's reorder; hugging is kept.
  - Siblings: inserting or removing a sibling leaves other views' spacing and visibility intact.
  - Weight constraints: they stay active across the reorder with widths unchanged, and are deactivated when the anchor is removed.
  - Size constraints: a size constraint on a view **stays active and installed** after `removeArrangedSubview_` plus `removeFromSuperview`.
  - `customSpacingAfterView:` on a view that is not arranged raises `NSInternalInconsistencyException`.
  - Required `>=` 150 and `<=` 100 gives a width of 150.
  - Detaching a weighted child with visibility 0 and then reattaching it keeps the weight constraint active, giving a correct 177/46/353 with 24 points of custom spacing (relevant to Open Question 2).
  - The round-1 P2-2 counterexample was re-run (see the closure table).

## Surface section (read cold first)

- **Placement.**
  - Stack parameters go on `AK.mounts.views(...)`, which is where a Qt author sets `UI.mounts.widget(stretch=1)` (`box_layout.py:58`).
  - Size props go on every view kind.
  - Priority constants are in the hand-written `pyrolyze_appkit.layout`, and the Author View shows the import (line 67).
- **Names.**
  - `stretch` and `spacing_after` read clearly.
  - `hugging` and `compression` now carry an author-facing meaning (lines 102–103).
  - `visibility` is a priority, not a boolean. The table explains that, but validation does not stop `visibility=True`, which reads as "visible" and behaves as priority 1, the opposite (P3-3).
- **Defaults and "unmanaged".**
  - Every stack parameter defaults to `None`, meaning unmanaged (lines 94–98). Leaving out the whole `mount(...)` behaves the same (step 3 drops the record after restoring).
  - Size props are `float | None`. Leaving one out is sticky and an explicit `None` removes it (lines 157–158). This is now stated, and it matches core prop semantics (`mountable_engine.py:353–355, 571–573`).
- **Unset lifecycle.**
  - Set → change → `None` restores the recorded original for hugging and compression, and the AppKit defaults for spacing and visibility. Complete, except one Direct remount case (P2-1).
  - Size `None` deactivates and drops the constraint (line 180). Dispose does not deactivate (P3-4).
- **Cross-backend shape.**
  - A shared vocabulary is consciously declined (line 41).
  - `stretch` semantics now port from Qt.
  - Size-prop names differ from Qt's `minimumWidth`. That is consistent with declining a shared vocabulary, so not filed.
- **Inert size props on the root and plain-view children.** They are accepted silently, documented, and listed as Findings 5. Their outcome is deferred, so not filed.

## Problem, requirement provenance, and scope

- **Requested outcome.** The operator's request was "Create a detailed design doc for the appkit mount change". It asked for a design only. The document has no phasing and withholds implementation authority (lines 3–8). Conforms.
- **Component authorization.** The design changes pyrolyze-appkit only (lines 43–47). Core is reference only.
- **Necessity.** The round-1 unsupported core prerequisite is gone. I traced the backend-local route through the code (closure table, C-P2-4), and it is feasible in both modes.
- **Consult rule.**
  - Checkpoint line 49 and `AGENTS.md` ("Do not change shared lifecycle or compiler semantics without consultation") trigger on *changes* to shared runtime, which this design does not make.
  - Plan lines 289–291 and 424–425 sanction an AppKit-specific engine subclass with local overrides.
  - Within scope. However, the design under-states that it adds two new override points that no backend uses today, and it does not record their impact on the A1 seam map (P3-1).
- **Deferred items not re-litigated:**
  - mount selector values as the vehicle;
  - split and grid;
  - the *outcome* of root and plain-view size props;
  - the Findings 1–5 outcomes.

## 1. Findings

### [P2-1] The Direct remount re-capture rule misses an `on_mount` value equal to the applied value, so the modes still diverge

- **Location:** "Remount and `on_mount`", lines 371–377 ("if … the live value differs from `record.applied`, the engine takes the live value as the new original … both restore the handler's value when the stretch is removed").
- **Violated invariant:** the section's own goal, "To give both modes the same result" (line 371), and mode parity after the round-1 S-P2-3 remedy.
- **State sequence** (from the code order):
  - **Shared setup.** A child has `mount(AK.mounts.views(hugging=750))`. Its component's `on_mount` also sets axis hugging to 750. A create-only prop change forces a remount.
  - **Transactional.**
    1. `_remount_node` swaps and restores placement, then fires the held `on_mount` at once (`mountable_engine.py:739–742`). Live hugging is 750.
    2. The parent's apply comes afterwards. Step 3 records the original as **750** and skips the write.
    3. Later the author drops `hugging`. Step 3 restores **750**.
  - **Direct.**
    1. `direct_remount_node` calls `after_swap` before the held `on_mount` (`mountable_engine.py:457–462`). `after_swap` syncs the parent (`direct.py:2689–2690`).
    2. Step 3 records the original as **250**, the `NSView` default, and writes 750.
    3. `on_mount` then sets 750. The override compares live 750 with applied 750, sees no difference, and keeps the original at 250.
    4. Dropping `hugging` restores **250**.
  - **Variant:** a weighted child with no explicit hugging, whose `on_mount` sets 1. It ends the same way.
- **Impact:** the same source ends with different native hugging in the two runtime modes after a remount. The text claims parity that the mechanism does not deliver.
- **Remedy:** make the Direct override defer the arrival instead of comparing values afterwards.
  1. Around core's `direct_remount_node`, mark the node being remounted.
  2. In step 3, when the arriving view is that node's new mountable, skip recording originals and writing hugging and compression for it.
  3. After core returns, `on_mount` has fired. Run the normal arrival for that view: read the live value as the original, then write the effective value.
  4. If core raises, clear the mark. The root is retired anyway.
- **Closure test:**
  - Extend the Testing `on_mount` bullet. In both modes, an explicit `hugging=750` plus an `on_mount` setting 750, a forced remount, then `hugging` removed. Assert the live hugging is 750 in both modes.
  - Keep the existing 500 case.

### [P3-1] The design misdescribes its seams as ones "the AppKit engine already overrides", and does not record the new override points against the A1 seam map

- **Location:**
  - Status line 7: "it uses seams the AppKit engine already overrides".
  - Line 243: "all private engine methods that a backend may override".
  - The seam table at lines 245–253.
- **Violated invariant:** claims about current code must be accurate. Impacts on documents the design does not cite must be stated.
- **Evidence:**
  - `_AppKitEngine` (`native_host.py:64–365`) overrides `_apply_child_mount_states`, `_apply_mount_props`, `_apply_changed_props`, `dispose` and `dispose_all`.
  - It does **not** override `_resolve_selector_mount_point` or `direct_remount_node`. No backend in the workspace overrides either one.
  - `direct_remount_node` is a public Direct seam, not a private method.
  - `dev-docs/AppKitA1ContractChecks.md` "Seams Proved" (line 36) lists only `_apply_child_mount_states` as the placement seam, and line 181 requires that seam map to be reviewed independently before A2.
  - The Validation design also relies on two unwritten core properties:
    - every named-selector resolution goes through `_resolve_selector_mount_point` (true today, `mountable_engine.py:1628`);
    - Direct create-time resolution swallows the error (`direct.py:2805–2806`).
- **Impact:**
  - The A2 seam review would not see two new override points coupled to core internals.
  - A core refactor that resolves selectors some other way would silently bypass validation.
- **Remedy:**
  - Correct lines 7 and 243: two seams are new overrides, and one of them is public.
  - Add a sentence noting that the A1 seam map must be extended with them.
  - State the core routing assumption that the validation depends on.
- **Closure test:**
  - Doc check.
  - The existing invalid-`hugging` test in both modes, plus one Transactional case through the full path (`_flatten_native_mount_attachments`) and one through the incremental path. Together they pin the routing.

### [P3-2] The specified validation message names the child kind, which the chosen seam does not receive

- **Location:** Validation, line 139: "`… got 0 (child kind 'label')`".
- **Violated invariant:** the specified diagnostic must be producible at the specified seam.
- **Evidence:**
  - `_resolve_selector_mount_point(parent_spec, child_type, selector)` receives the native class (`mountable_engine.py:1626–1631`), not the kind.
  - `label` and `text` both map to `AppKit.NSTextField` (`_proof_manifest.py:57–58`), so the kind cannot be recovered.
  - Direct create-time resolution passes `UIElement(kind=kind, props={})` only to `_resolve_child_mount` (`direct.py:2799–2803`).
- **Impact:** an implementation cannot emit the message as written. A test that asserts it fails, or the message ends up naming `NSTextField`, which is ambiguous for authors.
- **Remedy:** either
  - override `_resolve_child_mount` (it receives the child element, so its kind) and validate there after calling super; or
  - change the message to name the parent kind and the native class.
- **Closure test:** a framework-free test that asserts the exact message for an invalid value on a `label` child, and on a `text` child.

### [P3-3] Booleans are rejected only for `stretch`, so `visibility=True` silently means priority 1 ("detach almost first")

- **Location:**
  - Stack Parameters table, lines 101–105. Only `stretch` says "not `bool`".
  - Testing line 483 says "`bool` rejected" without saying for which parameters.
- **Violated invariant:**
  - The table and the tests must agree.
  - Preserve semantic normalization at the boundary (`SemanticUiLibraryDesignRules.md`, "Preserve semantic normalization").
  - A misleading interface shape is a finding.
- **Reproduction:**
  - `mount(AK.mounts.views(visibility=True))`. `True` is an `int` equal to 1, inside the stated 0–1000 range, so validation accepts it.
  - `setVisibilityPriority:forView:` with 1 makes the view one of the first detached, the opposite of the author's intent.
  - `hugging=True` and `compression=True` likewise become 1.
- **Impact:** a plausible author mistake is silently inverted. Rejecting bools later would be a behavior change after release, though a narrow one.
- **Remedy:** state that every parameter rejects `bool` (and accepts `int` or finite `float` where a float is typed). Make the Testing bullet say so for each parameter.
- **Closure test:** a framework-free validation test that `True` and `False` raise `ValueError` for each of the five parameters.

### [P3-4] `dispose` drops a view's size record without deactivating its size constraints, contrary to the analysis, and the teardown test is ambiguous

- **Location:**
  - Line 181 ("`dispose` drops the view's size record").
  - Lines 410–413 (`dispose(native)`: weight constraints are deactivated, size records are only dropped).
  - Testing line 509 ("no `pyrolyze.` constraints … remain after … disposal and host teardown").
- **Violated invariant:**
  - Analysis requirement 3 (`AppKitLayoutMounts.md:229–232`): "Deactivate it on detach, replace and dispose."
  - Plan line 313: "Own and remove only constraints created by this backend."
  - This departure has no Decisions row.
- **Reproduction (native probe):**
  1. Arrange a view in a stack and activate `width >= 46` with identifier `pyrolyze.size.min_width`.
  2. `removeArrangedSubview_` plus `removeFromSuperview`, which is what `dispose` does (`native_host.py:339–348`).
  3. The constraint is still `isActive() == True`, and it is still in `view.constraints()`.
  - Step 6 deactivates it only for views that step 1 removed. Host teardown (`_clear_native_tree` → `dispose_all`) and stack disposal never pass through step 6.
- **Impact:**
  - A view the application kept (for example from `on_mount`) keeps a required backend width constraint after teardown.
  - The Testing bullet fails if it inspects disposed views.
- **Remedy:** `dispose` deactivates the view's size constraints before dropping the record, as it already does for a stack's weight constraints. Alternatively, state the departure in Decisions and narrow the test.
- **Closure test:** a native test that, after host teardown and after child removal, asserts no `pyrolyze.size.*` constraint is active on any formerly mounted view.

### [P3-5] Size Props says constraints are "created when the prop is set", but Testing requires "no constraint is created" on the root and plain-view children

- **Location:** line 174 against Testing lines 506–508.
- **Violated invariant:** the Testing section must be satisfiable as written.
- **State sequence:**
  1. `AK.view(min_width=46)` is the window root. `_apply_mount_props` runs at creation (`native_host.py:87`).
  2. Per line 174, the constraint is created then, and stays inactive because the view is never arranged.
  3. The test "no constraint is created" then fails against the record (`_SizeLayout.constraints`).
- **Impact:** the test cannot pass as written. Implementers get conflicting instructions.
- **Remedy:** pick one rule and make both places say it:
  - create constraints lazily when step 6 first activates them; or
  - change the test to "none is activated, and the flag and frame are unchanged".
- **Closure test:** the existing root and plain-view bullet, reworded to match.

### [P3-6] `dev-docs/README.md` still describes the design as covering "the core mount value hook", and as unreviewed

- **Location:** `dev-docs/README.md` lines 27–29 at `fa53dfe`. The working tree does not change it.
- **Violated invariant:** unstated impacts on documents the design does not cite. The README is the index of the repository's controlling documents.
- **Impact:** a reader of the index is told the design changes core PyRolyze, which this revision explicitly does not (lines 7–8, 39–40). It also says the design is "not yet reviewed".
- **Remedy:** update the README entry: stack parameters and size props, backend-local, under review. Also note that the A1 seam map needs extending (P3-1).
- **Closure test:** doc check.

## 2. Invariant analysis

**Verified against code**

- **Call sites.** The three `_apply_child_mount_states` sites and their timing are as the table at lines 233–237 says:
  - full reconcile at 1400, with removed children unmounted at 1365–1366 and disposed at 1401–1402 inside the deferred frame;
  - incremental at 1311, unconditional;
  - Direct at 537, only when the attachments differ (530–535).
- **Attachments.**
  - The attachment tuple is `(mountable, slot_id, mount_point, values)`.
  - `MountParamSpec(name, annotation, keyed, default_repr)`.
  - `_selector_values_satisfy_mount_point` rejects unknown names and accepts `default_repr='None'`.
- **Size props.** Props with `setter_kind=None` are skipped by `_apply_mount_props` and `_apply_changed_props` (875, 918) and by `_live_value_differs` (661). The sparse-update validation has a seam before any change on that view, in `_update_node` 622 and `direct_patch_props` 396. A remount passes the merged effective props (437–441, 613–618).
- **on_mount ordering.**
  - First mount: both modes fire `on_mount` before the parent sync (`mountable_engine.py:717`; `direct.py:2588`, with the owner sync afterwards).
  - Recreated children (`direct.py:2778–2781`) and adopted bodies (2622–2623) fire `on_mount` before their parent's sync.
  - Direct remount fires the held `on_mount` after `after_swap`. Transactional fires it before the parent apply.
  - These match the "Remount" section, apart from P2-1.
- **Departures.** A child never changes native parent while keeping its native object: reuse is per parent (`_take_reusable_child`), and Direct body adoption recreates the natives (`direct.py:2622`). Step 2's "nothing restored" holds.
- **Teardown.** `_clear_native_tree` runs `unmount` under `deferred_disposal`, then `dispose_all` (489–494), as stated.
- **Catalog.**
  - The `views` spec is built per kind. `_literal` needs `MountParamSpec` in `_DESCRIPTORS`, and `_HEADER` needs it imported, as stated.
  - Signatures are derived from `spec.props` (`_proof_manifest.py:97–100`), so the size props appear automatically.
  - `_mounts` emits one shared `AK.mounts.views` selector. On a plain `view` it is rejected by core's check, which is consistent with line 98.
- **Native Facts.** Every row I re-ran reproduced. Compression under squeeze at 749 is still unprobed, as the design states (Open Question 1).

**Minor inaccuracies, not filed**

- "That parent and its children are untouched" (line 146). The parent's own changed props were applied before `_mount_children` (`mountable_engine.py:622–630`). The Testing bullet does not depend on this.
- Step 5 rebuilds when the ordered `(child, weight)` pairs differ (line 347). A reorder of weighted children therefore triggers a rebuild, despite "A reorder alone needs no rebuild" (line 216). The rebuild is harmless and the result is the same.
- "The backend plan already reserves that module" (lines 258–260). Plan line 394 calls the module list "suggested … subject to the A1 proof".

**Testing satisfiability.** A both-mode harness exists (`tests/test_direct_mode_appkit.py`). Every bullet can be satisfied except the root and plain-view bullet (P3-5) and the teardown bullet, which depends on how it is read (P3-4). The `on_mount` bullet passes as written, but it misses the P2-1 case.

## 3. Risks and next action

- **Residual risks:**
  - compression resistance against 749 under squeeze (Open Question 1);
  - `detachesHiddenViews` interplay. My probe found weights and custom spacing survive detach and reattach, which supports Open Question 2.
  - the validation route's dependence on core resolution routing (P3-1).
- **Next action (author):**
  1. Replace the Direct remount compare-after rule with a deferred arrival for the replacement (P2-1).
  2. Fix the seam description and record the seam-map impact (P3-1). Fix the validation message seam (P3-2).
  3. Reject `bool` for all parameters (P3-3).
  4. Make `dispose` deactivate size constraints (P3-4), and settle when size constraints are created (P3-5).
  5. Update `dev-docs/README.md` (P3-6).
  6. Re-review at the revised hash.
