# AppKit Layout Mounts Design — Safety-AXIS REVIEW (Round 2)

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitLayoutMountsDesign.md`. This is HEAD `fa53dfebc8484e7ecabf018b6842cde7806f2142` plus one uncommitted revision, read from the review snapshot with sha256 `b575c547bdcfeb340e8e0b58341b099084e3aafd670584c7916083266e091b9a`. The live working-tree copy has the same hash. Status line: "Design, under review … does not authorize implementation". Draft-stage design review, remediation round 1 of 2.

**Baseline:**
- `pyrolyze-appkit` `fa53dfebc8484e7ecabf018b6842cde7806f2142`.
- `pyrolyze` `2fc0425b107f80f3407bfecb0fba740acc704a74` (reference only).
- Sources were read from git-archive snapshots at the tuple. `pyrolyze-qt6` was used for comparison only.
- Round-2 inputs: the remediation plan `AppKitLayoutMountsDesign-RemPlan-1.md` (sha256 `d6ededfe…cce89db`, verified) and both round-1 reports.
- The object hash, the plan hash and both repository HEADs were checked at the start and at the end of the review, and all matched.
- Headless native probes used PyObjC 12.2.2 on macOS 26.6.2, with throwaway scripts in the reviewer scratch area. No repository file was written.

**Date:** 2026-12-10

**Axis:** Safety: what the text allows to go wrong. This covers constraint and record lifecycle, mode parity, validation timing, failure paths, stuck states and blast radius. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO.** 0 P0, 0 P1, 1 P2, 4 P3. I pre-commit to GO on a revision that resolves P2-1 as specified.

---

## Prior-finding closure table

Round-1 Safety findings, re-traced against the revised object:

| ID | Disposition claimed | Verified on revised object | Status |
| --- | --- | --- | --- |
| S-P2-1 (reorder drops `spacing_after` and `visibility`) | Step 4 re-asserts managed spacing and visibility after any placement change. Native Facts rows were added. | Re-ran N1. The engine's `removeArrangedSubview_` plus `insertArrangedSubview_atIndex_` reorder `[a,g,b]→[g,b,a]` reset g and b to `UseDefault` and 1000. Hugging (300 and 1) and the 749 weight (185/46/369) survived. Applying the step-4 write-back gave `(24, 900)` on all three. In a remount, `_restore_native_placement` inserts outside step 1, but step 1 then removes the old view, so "arrangement changed" still triggers step 4. A neighbour insert or remove leaves a sibling's custom spacing intact (probed). | **Closed** |
| S-P2-2 (validation after placement; false failure text) | Validation moves into a `_resolve_selector_mount_point` override. A per-mode outcome table was added. | Traced:<br>• Transactional full path: `_flatten_native_mount_attachments` (`mountable_engine.py:1350`) runs before the removed-child unmount (1366), before the child mount/update loop (1369–1384) and before apply (1400).<br>• Transactional incremental path: the prepared loop (1253–1273) resolves before any `update`. A reused entry keeps its already-validated values.<br>• Direct: `direct_sync_children` resolves at 507/522 before apply at 537. `_resolve_mount_point_for_create` swallows the error (`direct.py:2805`), as the text says.<br>The outcome rows match `_publish`/`_clear_native_tree` and `_sync_native_parent`→`_NativeFault`. The "keeps old UI" promise is gone. | **Closed** for stack parameters. A residual exposure misstatement is filed as P3-1. |
| S-P2-3 (Direct remount records the original before `on_mount`) | AppKit overrides `direct_remount_node` and re-captures a differing live value after the held `on_mount`. | Traced `direct_remount_node` (`mountable_engine.py:452–462`). `after_swap`→`_sync_native_parent` runs, then the held `on_mount` fires in `finally`, and the override runs after the return. It receives `parent` and the replaced `node.mountable`. If `after_swap` raises, the override never runs, but the root is retired by the `_NativeFault`, so no inconsistent state survives. The original 500 case is now corrected in Direct and matches Transactional (`_remount_node` 720–742). | **Closed** for the original counterexample. A residual equal-value gap is filed as P3-2. |
| S-P2-4 (size props turn off TAMIC) | The backend never changes TAMIC. Size props take effect only on stack-arranged children and are inert on the root and on plain-`view` children. | Re-ran N4. A constraint that is created but never activated on a frame-placed, autoresizing child leaves TAMIC on, and the width follows the container (300 after the parent resize). The round-1 hazard still reproduces only if TAMIC is turned off: width 100, still 100 after removal, TAMIC stuck off. The text forbids that path. N5 (root) no longer applies, because root props are inert. | **Closed** |
| S-P2-5 (core hook made a prerequisite without demonstrated need) | The design is backend-local, the core hook moves to Findings 3, and `pyrolyze` is reference only. | Verified. Every seam named in "Where The Backend Hooks In" exists, and the AppKit engine already overrides `_apply_child_mount_states`, `_apply_mount_props`, `_apply_changed_props`, `dispose`, `dispose_all` and `direct_patch_props` (`native_host.py`). There is no core edit, so the consult rule (`AppKitNativeBackendPlan-Checkpoint.md:49`, plan line 219) is not triggered. | **Closed** |
| S-P3-1 (sparse min/max) | Merge into the size record, then validate as a set before any change. | Re-ran N6: required `>=150` and `<=100` give width 150 silently, both constraints active. The text now validates the merged set first. Direct `direct_patch_props` assigns `node.effective_props` only after `_apply_changed_props` returns (`mountable_engine.py:400`), so a raise leaves the effective props unchanged. | **Closed** |
| S-P3-2 (`stretch=0` rejected) | 0 is accepted as "not weighted". | Stack Parameters table, Effective values and the Testing bullet all agree. | **Closed** |
| S-P3-3 (`_mount_parent_released` shape) | Closed by removal. Records are dropped in `dispose`/`dispose_all`. | There is no release hook in the design, and the concerns are carried to Findings 3. | **Closed** |

Consistency findings that the remediation plan maps as convergent with Safety:

| ID | Convergent with | Closed from the Safety perspective? |
| --- | --- | --- |
| C-P2-1 | S-P2-1 | Yes (see above). |
| C-P2-2 | S-P2-4 | Yes. The plain-view collapse and stuck-TAMIC sequence is not reachable under the text. |
| C-P2-3 | S-P2-2 | Yes. The "leave the stack unchanged" test is replaced by per-mode outcome assertions that are satisfiable. |
| C-P2-4 | S-P2-5 | Yes. |
| C-P3-2 | S-P3-2 | Yes. |

## Changed-range analysis

I diffed `git show fa53dfe:dev-docs/AppKitLayoutMountsDesign.md` (564 lines) against the snapshot (595 lines): 356 insertions, 325 deletions. It is effectively a rewrite of the architecture sections.

**Removed:**
- "Core: Mount Value Hook" (Problem, Interface, Computing the changes, Call sites, Ordering, Errors, Cost).
- `_mount_values_changed` and `_mount_parent_released`.
- The core test block.
- The `pyrolyze` entry in the component list.

All of these are within the S-P2-5 / C-P2-4 disposition.

**Added or rewritten, each traced to a disposition:**
- Status and review record.
- Scope (`pyrolyze-appkit` only, root and plain-view inertness).
- The per-mode Validation table (S-P2-2).
- Size Props activation and merged validation (S-P2-4, S-P3-1).
- "Where The Backend Hooks In" (S-P2-5).
- Records now hold the native object and check identity on lookup (Also Applied).
- `_apply_child_mount_states` steps 1–6 (S-P2-1, S-P2-4).
- "Remount and `on_mount`" (S-P2-3).
- Replacement and disposal (S-P3-3).
- `stretch=0` (S-P3-2).
- `LayoutPriority`/`VisibilityPriority` (C-P3-3).
- Decisions rows (C-P3-1).
- The Open Question 2 extension and Findings 3–5.

**Changes not named in any disposition:**
1. `_ChildLayout` drops `original_spacing_after` and `original_visibility`, and step 2 no longer restores anything on departure. This is a consequence of removing the hook. It is safe because no native view changes parent today; the text states that invariant and requires a test for it.
2. The Native Facts row "Ratio constraint priority 749, 750 or 999 — the same result in every case tried" replaces round 1's "749 was not itself probed". Open Question 1 is narrowed to "compression vs 749 under squeeze". This change carries the defect filed as P2-1. The 749 choice itself is unchanged from round 1, so this is a latent defect that both round-1 reviewers missed, not one introduced by the remediation.
3. The validation error example still names "child kind 'label'". In the new seam this text has become unimplementable (P3-3).

**New architectural root cause: none.** The backend-local seam architecture holds under every lifecycle sequence I built (section 2). The findings below concern a constant, two parity and lifecycle corner cases, and text accuracy.

## 0. Evidence base

**Object and controlling documents**
- The object, read in full, and the round-1 object.
- The remediation plan and both round-1 reports.
- `dev-docs/AppKitNativeBackendPlan.md` lines 197, 219, 398–400.
- `dev-docs/AppKitNativeBackendPlan-Checkpoint.md:49`.
- `pyrolyze-appkit` `AGENTS.md:15` ("Do not change shared lifecycle or compiler semantics without consultation").

**Core (`pyrolyze` at `2fc0425`), `src/pyrolyze/backends/mountable_engine.py`:**
- `mount`/`update`/`unmount` (168–226).
- `direct_patch_props` (333–407).
- `direct_remount_node` (409–465).
- `direct_sync_children` (479–540).
- `_update_node` (542–650): `child_nodes` is assigned only after `_mount_children` returns, at 642.
- `_remount_node` (720–742).
- `_replace_node_mountable` (744–781).
- `_apply_mount_props` and `_apply_changed_props` (863–923): props with `setter_kind=None` are skipped.
- `_mount_children` with its deferred-disposal frame (1200–1215).
- `_try_incremental_mount_children` (1217–1312).
- `_mount_children_in_frame` (1314–1407).
- `_flatten_native_mount_attachments`, `_resolve_child_mount`, `_resolve_selector_mount_point` and `_selector_values_satisfy_mount_point` (1595–1682).
- `_dispose_node_subtree` (1696–1706).
- `_same_child_attachments` (2151–2167).

**Core, other files:**
- `src/pyrolyze/api.py`: `MountSelector` is a frozen dataclass, and `values` takes part in equality.
- `src/pyrolyze/runtime/direct.py`:
  - selector-change resync (2255–2306)
  - `_mount_emitted_item` (2540–2590)
  - `_adopt_body` (2593–2625)
  - `_update_native_fiber` and `after_swap` (2660–2716)
  - `_recreate_natives` (2733–2783)
  - `_resolve_mount_point_for_create` (2785–2806)
  - `_sync_native_parent` (2833–2838)

**AppKit (`pyrolyze-appkit` at `fa53dfe`), `src/pyrolyze_appkit/native_host.py`:**
- Engine `__init__` (47–62).
- `direct_patch_props` and `deferred_disposal` (131–158).
- Placement capture and restore (206–217).
- Prop wrappers (253–264).
- `dispose`/`dispose_all` (327–363).
- `_apply_child_mount_states` (365–395).
- `_attach_direct_root`/`_apply`/`_publish`/`_clear_native_tree` (432–515).

**AppKit, `src/pyrolyze_appkit/_proof_manifest.py`:** `label` and `text` are both `NSTextField`, `button` and `toggle` are both `NSButton`, and every kind has a `CREATE_ONLY_REMOUNT` `frame`.

**Native probes** (headless, `layoutSubtreeIfNeeded`):

| # | Probe | Result |
| --- | --- | --- |
| R1 | N1/N2 re-run: engine reorder `[a,g,b]→[g,b,a]` | g and b reset to spacing `UseDefault` and visibility 1000. a kept 24/900 because it was not moved. Hugging kept. Weight active, 185/46/369. Step-4 write-back restores `(24,900)` on all three. |
| R2 | Insert a view before B, then remove B: does neighbour A keep its custom spacing? | A keeps 24 through both. |
| R3 | N3 re-run: anchor `removeFromSuperview` | Weight constraint inactive. A single-view `pyrolyze.size.min_width` stays **active** on the orphan. |
| R4 | N6 re-run: required `>=150` and `<=100` | Width 150, both active, nothing logged. |
| R5 | N4 re-run, design path: constraint created but never activated on a frame-placed autoresizing child | TAMIC stays on. The frame follows the parent resize (300). |
| R6 | Visibility `NotVisible`, and separately `setHidden_`, on the weighted anchor c1 (1:2) | c1 stays in `arrangedSubviews` and `detachedViews` and keeps its superview. The weight stays active, and b fills (554). `customSpacingAfterView_` on the detached view returns `FLT_MAX` and does not raise. After reattach the weight is active and the 1:2 ratio holds. **This answers Open Question 2 favourably.** |
| R7 | TAMIC-on 300-pt stack with two children each required `>=200` | Children 200 and 200 at x = 0 and 200. They overflow the stack silently: no log, no ambiguity. |
| R8 | **Row 300 pt: label a (intrinsic ≈202), label b (≈14), button "OK"; a and b weighted 1:1 with hugging 1** | Unweighted: a 207, b 18, OK at x=210 (fits). **Weight priority 749 (and every priority from 501 to 749): b becomes 206 and OK sits at x=398, entirely outside the 300-pt stack.** At priority 500, 490 or 300: b 62 and OK at x=254 (contained). `Fill` distribution at 749 also overflows. |
| R9 | The Native Facts 1:2 cases at priorities 749, 490 and 250 | Identical: views 185/46/369, labels alignment 185/369. |
| R10 | Two long labels (≈202 and ≈210) in a 120-pt row | Both overflow unweighted, which is the status quo. 749 gives the same overflow. |

**Commands:** read-only inspection (`sed`, `grep`, `git show`, `git diff --no-index` against a scratch copy, `git rev-parse`, `git status`, `shasum`) and the probes above. No core tests were run.

## Problem, requirement provenance, and scope

**Requested outcome.** The operator asked: "Create a detailed design doc for the appkit mount change", developing `AppKitLayoutMounts.md`. That analysis chose mount-selector values for child layout parameters, which is protected and not re-litigated here. Standing rules: a design request gets a design only, with no phasing. Out-of-scope discoveries are recorded, not implemented. The revision complies with both. It is design-only, has no phases, and carries a separate Findings section.

**Necessity and prerequisites.** The round-1 unsupported prerequisite (the core hook) is gone. I checked the design's own argument against the code: the backend-local route works.
- **Value delivery.** `_apply_child_mount_states` is called unconditionally on both Transactional paths (1311, 1400). In Direct Mode it is called whenever the attachments differ (537). Attachments include `frozendict` values (`_same_child_attachments` 2164), and a selector-value change triggers a parent resync (`direct.py:2267–2271`).
- **Early return.** The early return the analysis cited is AppKit's own code (`native_host.py:369–370`), which the design limits to step 1.
- **Disposal.** Disposal reaches the engine through `dispose_mountable=self._dispose_unless_deferred` and `dispose_all`.
- **Remount ordering.** It is fixed with an AppKit override of `direct_remount_node`, a method the engine is designed to provide. No shared runtime or compiler change is needed, so the consult rule is not triggered.

**Component authorization.** All proposed edits are in `pyrolyze-appkit`: `placement.py` (reserved by the plan at line 400), `layout.py`, the manifest, the generator and engine overrides. `pyrolyze` and the other backends are reference only. The claim "no other backend is affected" holds trivially, because nothing outside AppKit changes. No scope creep was found.

**Deferred items** (not filed as to outcome): split and grid, root and plain-view size-prop outcome, and Findings 1–5 outcomes. Shape aspects of these were still checked.

## 1. Findings

### [P2-1] Weight priority 749 pushes siblings out of the stack whenever a weighted child's content exceeds its share; the planned test would accept it

**Location:**
- Stretch step 1 ("The priority is 749 … so a child's default compression resistance (750) wins when the stack is squeezed").
- Decisions row "Stretch priority | … | 749 | … content is not crushed to honor a weight".
- Native Facts row "Ratio constraint priority 749, 750 or 999 | The same result in every case tried".
- Open Question 1.
- Testing bullet "compression resistance winning over the 749 weights under squeeze".

**Violated invariant:** a weighted layout must not push any arranged child outside the stack in a configuration whose unweighted layout fits. In other words, stretch may only distribute free space.

**Reproduction (R8, native):**
1. A 300-pt `row` contains label a ("x"×30, intrinsic ≈202), label b ("yy", intrinsic ≈14) and an unweighted button "OK".
2. Unweighted, everything fits: a 207, b 18, OK at x=210.
3. Mount a and b with `views(stretch=1)` as designed: hugging 1, plus the constraint `b.width == a.width` at priority 749.
4. After layout, a keeps 207 (compression intact), b grows to 206, and OK moves to x=398. OK is completely outside the 300-pt stack and invisible.
5. The result is identical at every priority from 501 to 749, and under `Fill` distribution.
6. At priority ≤500 (490 and 300 tried) the layout is contained (b 62, OK at x=254).
7. The same priorities reproduce every ratio row in Native Facts exactly (R9: 185/46/369, label alignment 185/369).

This is not a squeeze. The window is wide enough for the content. The weight at 749 beats the stack's own containment, which measured between 500 and 501. Compression resistance does "win" (a is not crushed), so the planned test passes while the layout is broken. No log is emitted.

**Impact:** any stretch layout whose weighted children have uneven intrinsic sizes can silently push trailing controls off-screen. Labels, text fields and buttons are the common case. Both runtime modes are affected. The design's own acceptance test cannot detect it, and the Native Facts row tells implementers the priority does not matter.

**Remedy:**
- Choose the weight priority below the stack's containment priority. The probes show 490 (`LayoutPriority.drag_cannot_resize_window`) keeps every Native Facts ratio and contains the R8 layout.
- Alternatively, keep a higher priority and add an explicit containment mechanism, stating which.
- Record the containment threshold as a Native Facts row.
- Correct the "749, 750 or 999" row and the Decisions rationale.
- Reframe Open Question 1 as "weights must yield to stack containment, and compression must still win".
- State the consequence for explicit `hugging`: an explicit hugging above the chosen priority beats the weight, which is consistent with "an explicit `hugging` value wins".

**Closure test:** a native test, in rows and columns, of the R8 layout. Assert that every arranged child's frame lies within the stack bounds and that the 1:1 ratio holds when free space allows it. Keep the existing ratio frame assertions at the chosen priority.

### [P3-1] Findings 4 says selector-resolution validation keeps a bad layout value off the double-`on_unmount` path, but nested stacks and size props reach it

**Location:** Findings 4 ("Validating at selector resolution keeps a bad stack parameter from reaching it"). Size Props › Validation ("takes the same host failure path").

**Violated invariant:** the design's statements about its own exposure to a known lifecycle defect are accurate.

**State sequence** (Transactional, traced in `mountable_engine.py`):
1. Render 1: `column[ row{ label A }, label X ]`.
2. Render 2: X is removed, and A gets `mount(AK.mounts.views(hugging=0))`.
3. The column takes the full path: flatten (valid), then `_unmount_node_subtree(X)` (1366–1367).
4. The column then updates `row` in its child loop (1369–1384). The row's own selector resolution raises `ValueError`.
5. The exception leaves the column's frame before `_dispose_node_subtree(X)` (1401–1402), and before `_update_node` assigns `child_nodes` (642). The column node still lists X.
6. `_publish` runs `_clear_native_tree` → `engine.unmount(root)`, which runs X's `on_unmount` a second time.

The same sequence happens with no nesting when the raise is a size-prop `ValueError`. That validation runs inside the child update loop (`_apply_changed_props` or creation), which comes after the removed siblings' `on_unmount`.

**Impact:** an author's bad layout value can make application `on_unmount` handlers run twice. The design tells the core owner and implementers that it cannot. The outcome (a core fix) is deferred. The accuracy of the exposure claim is not.

**Remedy:**
- Replace the sentence with the real exposure: a bad stack parameter on a direct child does not reach the path, but a nested-stack parameter or a size-prop error raised while an ancestor's removed children are pending does.
- Cite the sequence above in Findings 4.

**Closure test:** a doc check. Optionally, a native Transactional test of the sequence above that records `on_unmount` calls, marked as expected-failing against the core issue.

### [P3-2] Direct remount parity breaks when `on_mount` sets the value the backend already applied

**Location:** "Remount and `on_mount`": "if … the live value differs from `record.applied`, the engine takes the live value as the new original".

**Violated invariant:** Transactional and Direct Mode end with the same native value and the same recorded original (the invariant behind S-P2-3).

**State sequence:** a weighted child (`stretch=1`, so the effective hugging is 1) has an `on_mount` that sets hugging 1, or an explicit `hugging=H` together with an `on_mount` that sets H. A create-only `frame` change remounts it.
- **Transactional:** `on_mount` fires before the parent apply. The arrival records original 1 and the write is skipped. Removing the stretch later restores 1.
- **Direct:** the `after_swap` sync records 250 and writes 1. `on_mount` writes 1. The override sees live 1 equal to applied 1 and does nothing. Removing the stretch later restores **250**.

**Impact:** a narrow mode divergence in restored values. It is bounded to handler values that equal the applied value.

**Remedy:** in the `direct_remount_node` override, always re-read the live hugging and compression of the replacement after core returns and take them as the original, whether or not they differ, then re-write `applied` only if needed. Alternatively, record the original lazily, only after the held `on_mount`. Open Question 3 should mention this case.

**Closure test:** extend the planned `on_mount` test with a handler that sets hugging 1 on a weighted child, run through a forced remount in both modes. Assert the restored value after the stretch is removed.

### [P3-3] The specified validation message needs the child's kind, which the chosen seam does not receive

**Location:** Validation: "`ValueError` naming the parameter, the value and the child's kind, for example `… (child kind 'label')`", raised "in an AppKit override of `_resolve_selector_mount_point`".

**Violated invariant:** a specified diagnostic can be produced by the specified mechanism.

**Evidence:**
- `_resolve_selector_mount_point(parent_spec, child_type, selector)` (`mountable_engine.py:1643–1648`) receives the child's native type, not its kind.
- In `_proof_manifest.py`, `label` and `text` are both `NSTextField`, and `button` and `toggle` are both `NSButton`, so the kind cannot be recovered from the type.
- `_resolve_child_mount(parent_spec, child, selectors)` (1616) does receive `child.kind`, including in Direct create (`UIElement(kind=kind, props={})`) and in `direct_sync_children`.

**Impact:** an implementer must either drop the kind from the message or guess it, which yields "label" for a `text` child. This weakens diagnosability of the one error that blanks the window (Transactional) or retires the root (Direct).

**Remedy:** override `_resolve_child_mount` instead, or in addition. It wraps the same resolution, is called on exactly the same paths, and has the child's kind. Otherwise, name the native type in the message.

**Closure test:** the framework-free validation test asserts the exact message for a `text` child with `hugging=0`.

### [P3-4] Size constraints are left active on views that are disposed with their parent, contradicting the "no `pyrolyze.` constraints remain" test

**Location:** Size Props ("`dispose` drops the view's size record"). Replacement and disposal ("`dispose(native)` … drops … the `_SizeLayout` for any view"). Testing ("no `pyrolyze.` constraints and no records remain after removal, replacement, disposal and host teardown").

**Violated invariant:** a backend-owned constraint does not outlive its view's place in the tree. This is the deactivate half of the activate/deactivate pair. Weight constraints are deactivated in `dispose`; size constraints are not.

**State sequence:**
1. `column[ row{ view(min_width=46) } ]`.
2. The next render removes the `row`.
3. The column's step 1 removes the row. The row's child is disposed through `_dispose_node_subtree` → `dispose(child)`, which runs `removeArrangedSubview_` and `removeFromSuperview`. Step 6 never runs for the child, because the row's own apply is not called on disposal.
4. R3 shows that a single-view size constraint stays **active** on the removed view.
5. The design's `dispose` only drops the record, so `pyrolyze.size.min_width` stays active on the orphan.

The same happens in host teardown (`dispose_all`).

**Impact:**
- There is no layout effect, because the view has left the tree.
- The specified teardown test fails, or passes only if it inspects records rather than constraints.
- The lifecycle pair is incomplete for any later reuse of the object, such as an application that holds the view from `on_mount`.

**Remedy:** `dispose` deactivates the view's size constraints before dropping its `_SizeLayout`, matching what it already does for a stack's weight constraints.

**Closure test:** the planned teardown test. After a parent disposal and after host teardown, assert that no previously created `pyrolyze.size.*` constraint reports `isActive()`.

## 2. Invariant analysis

| Invariant | Verdict |
| --- | --- |
| Validation before any native change (stack parameters) | Holds on every path. Transactional full: flatten comes first. Transactional incremental: the prepared loop comes first. Direct sync: resolution comes before apply. Direct create swallows the error and the sync re-raises it. A remount re-resolves through the parent's sync. Raising instead of returning `None` only skips fallback selectors when the parent is a `row`/`column` and the values name real parameters with bad values. That is consistent with core's own `TypeError`/`RuntimeError` raises in the same method. A `view` parent still falls back. |
| Validation before change (size props) | Holds per view: merged, then validated, before super. It is not before sibling changes: see P3-1 for the lifecycle consequence. |
| Value-only change reaches AppKit | Holds. Transactional is unconditional. Direct `_same_child_attachments` compares values, and the selector-change resync is at `direct.py:2267`. The early return is limited to step 1. |
| Reorder keeps spacing and visibility | Holds through step 4 (R1, R2). |
| Weights across reorder, anchor removal, reweight, `stretch=0` | Holds: R1, N3 and the dirty rebuild. Detach and reattach of the anchor keep the weights (R6). |
| Weight priority vs. stack containment | **Violated** (P2-1). |
| Required size vs. required size or stack edges | min > max is rejected by merged validation, and AppKit would choose silently (R4). Required minimums whose sum exceeds a TAMIC-fixed stack overflow and clip silently (R7). That is author-controlled, inherent to Required, and not filed. |
| Constraint outlives child | Weight constraints are deactivated by AppKit on `removeFromSuperview` and by `dispose` for a stack. Size constraints are deactivated by step 6 on removal, but not on parent-cascade disposal (P3-4). |
| Duplicate constraints | None. The stretch set is rebuilt as a unit, and size constraints are one per prop. |
| Record outlives object / `id` reuse | Holds. Records hold and identity-check their native object. Departures are processed while core's old attachments still hold the departing view, and every child disposal (Transactional 1401, Direct deferred flush, remount deferral 778) comes after the parent apply. `dispose_all` clears all records. One gap: `_StackLayout.stretch` stores bare `id`s for comparison, and `dispose` drops a child record without marking the stretch set dirty. I found no reachable sequence where a disposal precedes its parent's apply. `_adopt_body` releases old roots under a container that is being replaced. Not filed; storing the views and dirtying on `dispose` would remove the dependency. |
| Departing view never re-enters another container | Holds today. Transactional child pools are per parent. Direct `_adopt_body` and `_recreate_natives` build new objects. The text requires a test for it. |
| Mode parity of record and restore | Holds for the first mount, the parent remount (`_recreate_natives` fires the child's `on_mount` before the owner's sync) and the child remount with a differing value. Broken for equal values (P3-2). |
| Exception mid-apply | Values are pre-validated. A residual native raise takes the host path: Transactional clears and rebuilds, and `dispose_all` clears the records. Direct retires the root. No stuck state survives. If `after_swap` raises, the root is retired and the skipped override is harmless. |
| Root and plain-view inertness | Holds without side effects (R5). It is silent at runtime, which is documented on the props. Its outcome is deferred. |
| Blast radius and core gating | No core change. Other backends are untouched. The consult rule is not triggered. |

## 3. Risks and next action

**Residual risks** (not filed):
- The design depends on private core seams (`_resolve_selector_mount_point`, `direct_remount_node`, `_apply_child_mount_states`). A future core path that resolves selectors elsewhere would bypass validation silently. The planned invalid-value tests in both modes are the guard and should stay.
- The squeeze behaviour where two long weighted labels overflow is the status quo even without weights (R10).

**Next action** (the lane owner revises the text; no implementation):
- **P2-1:** pick the weight priority by a containment probe (490 works in every probed case), and correct the Native Facts row, the Decisions rationale, Open Question 1 and the test.
- **P3-1 to P3-4:** text fixes as specified.

Re-review then checks P2-1, plus the P3 items if they are revised.
