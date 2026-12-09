# AppKit Layout Mounts Design — Safety-AXIS REVIEW (Round 2 re-verdict)

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitLayoutMountsDesign.md`. This is HEAD `fa53dfebc8484e7ecabf018b6842cde7806f2142` plus the uncommitted revision 2, read from the snapshot with sha256 `27f8e0019e09cdf42a008efa93e406f2fbe729c93a187ace2c6c66779804ca75`. The live working-tree copy has the same hash. Status line: "Design, under review … does not authorize implementation". This is a re-verdict after remediation round 2, the last round allowed.

**Baseline:**
- `pyrolyze-appkit` `fa53dfebc8484e7ecabf018b6842cde7806f2142`.
- `pyrolyze` `2fc0425b107f80f3407bfecb0fba740acc704a74` (reference only).
- Sources were read from git-archive snapshots at the tuple.
- Inputs:
  - the remediation plan `AppKitLayoutMountsDesign-RemPlan-2.md` (sha256 `1e9a034f…8705c7b`, verified);
  - my round-2 report (`AppKitLayoutMountsDesign-ReviewSafety-1.md`);
  - the previous object (sha256 `b575c547…91b9a`), diffed against revision 2.
- The object hash, the plan hash and both repository HEADs matched at the start and at the end of the review.
- Headless native probes used PyObjC 12.2.2 on macOS 26.6.2, with throwaway scripts in the reviewer scratch area. No repository file was written.

**Date:** 2026-12-10

**Axis:** Safety: what the text allows to go wrong. This covers constraint and record lifecycle, mode parity, validation timing, failure paths, stuck states and blast radius. Independent, adversarial, read-only. Filed verbatim by the lane owner.

**Verdict: GO.** 0 P0, 0 P1, 0 P2, 2 P3. P2-1 and P3-1 to P3-4 from round 2 are all closed. The two new P3s are bounded text fixes, and neither is a new architectural root cause.

---

## Prior-finding closure table

| ID | Disposition claimed | Re-run / re-traced on revision 2 | Status |
| --- | --- | --- | --- |
| P2-1 (weight priority 749 pushes siblings out of the stack) | Priority 490, kept below 500. Adds a containment fact and test, the ratio row "490 to 999", and a corrected Decisions row and Open Question 1. | **Re-ran R8 at 490:**<br>• Row: label a 207, b 62, OK at x 254. All children are within the 300-pt row up to the controls' alignment insets (OK was at x 398 at 749). `GravityAreas` and `Fill` give the same result.<br>• Column version: a 240, b 40, OK at the bottom edge; all inside.<br>• Ratio rows at 490 in a row and a column: 1:1 gives 277/46/277 and 1:2 gives 185/46/369, with no ambiguity. Resizing the stack to 900 and to 300 keeps the ratio (427/46/427 and 127/46/127; 285/46/569 and 85/46/169).<br>• Squeeze (two long labels in a 120-pt row): weighted at 490 equals unweighted (207 and 213), so compression wins.<br>• 490 is below `WindowSizeStayPut` (500), and the root is frame- and mask-placed, so weights cannot resize the window. | **Closed** |
| P3-1 (Findings 4 exposure) | Findings 4 restates the real exposure. | The text now says a nested-stack parameter or a bad size prop raises inside the parent's child loop, after the removed children's `on_unmount`. That matches the trace through `mountable_engine.py:1366–1384` and `642`. | **Closed** |
| P3-2 (Direct remount, value equal to the applied one) | Hugging and compression arrival is deferred for the remounted child: mark the node, skip in step 3, then run the arrival after core returns. | Re-traced the original case, `on_mount` setting hugging 1 on a weighted child in Direct Mode:<br>1. `after_swap` → the parent sync skips hugging for the marked node.<br>2. The held `on_mount` sets 1.<br>3. After the return, the arrival reads 1 as the original and the write is skipped.<br>4. Removing the stretch restores 1, which equals Transactional.<br>The explicit `hugging=750` case is equivalent, and the 500 case is unchanged. If core raises, the mark is cleared and the root is retired. | **Closed** for the original sequence. A re-entrancy gap is filed as new P3-B. |
| P3-3 (validation message needs the kind) | Validation moves to an override of `_resolve_child_mount`, which receives `child.kind`. | `_resolve_child_mount` is called at `mountable_engine.py:507`, `522` (Direct sync), `1269` (incremental prepared list), `1602` (flatten) and `direct.py:2799` (Direct create, swallowed). It is the only caller of `_resolve_selector_mount_point`. Default-mount children carry no values. The kind is available on every path, so `label` and `text` can be told apart. | **Closed** |
| P3-4 (size constraints left active after a cascade disposal) | `dispose` deactivates size constraints, and creation is lazy. | Re-traced `column[row{view(min_width=46)}]` with the `row` then removed. The child's `dispose` now deactivates its size constraint before dropping the record. Native Facts records that AppKit leaves it active (my R3). The teardown test now checks "no backend constraint active on any formerly mounted view". With lazy creation, a never-arranged root or plain-view child never gets a constraint, so that test is satisfiable. | **Closed** |

Also checked from round 2:
- The `stretch` tuple now holds views, not `id`s.
- `dispose` marks the stretch set dirty when it drops a child record.

That closes the `id`-comparison residual noted in my round-2 invariant table.

## Changed-range analysis

`diff r2 r3` gives about 120 changed lines. Each hunk maps to a RemPlan-2 disposition or to an "Also Applied" item:
- **Status and review record:** bookkeeping.
- **Scope and status wording** about overriding core engine methods: C-P3-1.
- **`bool` rejection and the definition of "a number":** C-P3-3.
- **Validation via `_resolve_child_mount`**, plus the core routing assumption and the per-path tests: C-P3-2, S-P3-3, C-P3-1.
- **The "parent's own changed props were already applied" wording:** Also Applied.
- **Lazy size-constraint creation and dispose deactivation:** C-P3-5, S-P3-4.
- **Priority 490, the hugging-above-490 sentence, the Native Facts rows, Decisions and Open Question 1:** S-P2-1.
- **The reorder-rebuild sentence:** Also Applied.
- **The seam table split** into "already overridden" and "new", plus the A1 seam-map note: C-P3-1.
- **"suggests" for `placement.py`:** Also Applied.
- **`stretch` storing views:** Also Applied.
- **The remount deferral** (step 3 exception, the four-step procedure and the tests): C-P2-1 / S-P3-2.
- **The `dispose` dirty-marking:** Also Applied.
- **Open Question 2 with the detach probe result:** Also Applied.
- **Findings 4:** S-P3-1.

**Changes outside the dispositions:** none. One sentence inside the S-P2-1 disposition makes a native claim that does not hold under the default distribution (new P3-A).

**New architectural root cause: none.** The two new findings are a documentation inaccuracy and an unspecified re-entrancy property of the remount mark. The seam architecture and call graph are the ones reviewed in round 2.

## 0. Evidence base

**Documents:**
- The revision-2 object, read in full and diffed against revision 1.
- `AppKitLayoutMountsDesign-RemPlan-2.md`.
- My round-2 report.
- Controlling documents as in round 2: `AppKitNativeBackendPlan.md:219,400`, `AppKitNativeBackendPlan-Checkpoint.md:49` and `pyrolyze-appkit` `AGENTS.md:15`.

**Core code (`pyrolyze` at `2fc0425`):**
- `mountable_engine.py`:
  - `direct_remount_node` (409–465): the held `on_mount` fires in `finally` after `after_swap`.
  - `direct_sync_children` (479–540).
  - `_update_node` (542–650).
  - `_remount_node` and `_replace_node_mountable` (720–781).
  - `_try_incremental_mount_children` and `_mount_children_in_frame` (1217–1407).
  - `_resolve_child_mount` and `_resolve_selector_mount_point` (1595–1668).
- `runtime/direct.py`:
  - `_update_native_fiber` and `after_swap` (2660–2716): `after_swap` reconciles the remounted node's children, which can remount them, before syncing the parent.
  - `_recreate_natives` (2733–2783).
  - `_resolve_mount_point_for_create` (2785–2806).

**AppKit code:** `native_host.py`, as in round 2.

**Native probes** (headless, `layoutSubtreeIfNeeded`):

| # | Probe | Result |
| --- | --- | --- |
| Q1 | 1:1 and 1:2 weights at 490, in a row and a column; stack resized to 900 and to 300 | Exact ratios at every size, with no ambiguity. |
| Q2 | R8 containment at 490, in a row and a column, under `GravityAreas` and `Fill` | Contained. Row: b 62, OK at x 254. |
| Q3 | Squeeze: labels of about 202 and 210 points in a 120-pt row, unweighted and weighted 1:2 at 490 | Identical (207 and 213). The weights yield to compression. |
| Q4 | Three labels in a 600-pt row; a and b have hugging 1; c has an explicit hugging H; all weighted 1:1 at 490 | **`GravityAreas`:** H ≤ 249 gives 200/200/200. **H from 251 to 489 gives 32/32/32. H ≥ 491 gives 32/32/29.** The whole weighted set stops growing. **`Fill`:** H ≤ 489 gives 200/200/200, and H ≥ 491 gives 286/285/29 (c keeps its natural size and the others share the space). |

## Problem, requirement provenance, and scope

The requested outcome is unchanged: a design for the AppKit mount change. The design is design-only and has no phases.

The revision still needs no core change. Its two new override points are `_resolve_child_mount` (private) and `direct_remount_node` (a public Direct seam). Both sit in the AppKit engine subclass. The text now records that the A1 seam map must add them before A2. That matches the backend plan, which reserves consultation for seams that are missing, not for subclass overrides.

The text states and tests the routing assumption the validation depends on: every selector resolution goes through `_resolve_child_mount`. I confirmed it at `2fc0425` (five call sites, listed above).

No dependency or infrastructure prerequisite was added. No change reaches outside `pyrolyze-appkit`. Deferred items (split and grid, the outcome of root and plain-view size props, and the Findings outcomes, including distribution) were not re-litigated.

## 1. Findings

### [P3-A] "A value above 490 also beats the weights, so that child keeps its natural size" is false under the default `GravityAreas` distribution: a hugging of 251 or more on one weighted child stops every weighted sibling from growing

**Location:** Stretch step 2: "An explicit `hugging` value wins; a value above 490 also beats the weights, so that child keeps its natural size." Also the Decisions "Stretch priority" row: "the weights only share out free space".

**Violated invariant:** documented parameter semantics match the native result under the distribution the design ships. The design keeps `GravityAreas`.

**Reproduction (Q4, native):**
1. A 600-pt `row` with the default distribution holds labels a, b and c, all `stretch=1`.
2. Give c `hugging=750` (`LayoutPriority.high`).
3. Expected from the text: c keeps its natural size (29) and a and b share the free space.
4. Observed: a 32, b 32, c 29. The weighted siblings do not grow at all.
5. Any value from 251 to 489 gives 32/32/32. Only values of 249 or less keep the 200/200/200 stretch.
6. Under `Fill` the text is accurate (286/285/29).

The threshold is the stack's own growth pressure under `GravityAreas` (about 250), not 490.

**Impact:** an author who combines `stretch` with an explicit `hugging` on one child, as the parameter table invites, silently loses stretch on all the weighted siblings. There is no error and no log. The distribution decision itself is deferred (Findings 1). The defect is the inaccurate documented semantics, plus a missing test.

**Remedy:**
- State the real behavior under `GravityAreas`: an explicit `hugging` of about 250 or more on a weighted child stops the weighted set from growing. Under `Fill`, a value above 490 keeps only that child at its natural size.
- Add a Native Facts row for Q4.
- Either add the case to Findings 1 as further evidence, or have validation or documentation advise against explicit `hugging` of 250 or more together with `stretch`.

**Closure test:** a native test of the Q4 layout under the shipped distribution, asserting the documented widths.

### [P3-B] The Direct remount mark is not specified as re-entrant; a nested remount can clear the outer mark and record the backend's own value as the original

**Location:** "Remount and `on_mount`", steps 1–4 ("the engine marks the node being remounted … clears the mark").

**Violated invariant:** the recorded original is the value the child had before the backend first set it. RemPlan-2 rejected "always re-read live" because of exactly this hazard.

**State sequence (Direct, traced):**
1. A weighted `column` N inside a `row` R has a child C. One render changes the create-only `frame` of both N and C.
2. `direct_remount_node(N)` marks N.
3. N's `after_swap` runs `_reconcile_children(nf, …)` (`direct.py:2684–2687`). That calls `_update_native_fiber(C)`, which calls the nested `direct_remount_node(C)`. The nested call marks C and clears its mark on return. If the mark is a single engine slot, as core's own `_mount_handler_hold` is, N's mark is gone.
4. N's `after_swap` then syncs R. Step 3 is not skipped, so it records hugging 250 as the original and writes 1.
5. N's held `on_mount` does not touch hugging.
6. The arrival after the return "reads the live value as the original", which is now 1.
7. Later, `stretch` is removed and hugging "restores" to 1. N keeps stretching. The state is stuck until a remount.

**Impact:** a silent wrong restore in a reachable nested-remount case, in Direct Mode only.

**Remedy:**
- Specify the mark as a per-node set: add on entry, discard in `finally`, so nested calls cannot clear each other.
- Specify that the post-return arrival records an original only for a value that step 3 actually skipped.

**Closure test:** a Direct native test that changes `frame` on a weighted container and on its child in the same render, then removes `stretch`. Assert that hugging returns to the pre-stretch value.

## 2. Invariant analysis

| Invariant | Verdict |
| --- | --- |
| Weight never pushes a sibling out of the stack | Holds at 490 (Q2), in a row and a column, under both distributions. |
| Ratios hold when free space allows, across resize | Holds (Q1). |
| Compression beats the weights under squeeze | Holds (Q3). |
| Weights cannot resize the window | Holds by construction: 490 is below 500, and the root is frame- and mask-placed. |
| Explicit hugging semantics as documented | Violated under `GravityAreas` (P3-A). |
| Validation before native change, on every path | Holds. All five resolution sites go through `_resolve_child_mount`. Kind-aware messages are possible. Fallback semantics are as analysed in round 2. |
| `bool` rejected for all five parameters | Specified and tested. "Number" is `int` or a finite `float`. Under this definition non-builtin numeric types are rejected, which is acceptable. |
| Remount parity of originals | Holds for a single remount, a raising remount and a parent remount (children are recreated via `_recreate_natives` and fire `on_mount` before the owner's sync). A nested remount depends on re-entrancy (P3-B). |
| Size constraints exist and are active only while arranged | Holds. Creation is lazy, activation is in step 6 or on a change while arranged, and they are deactivated by step 6 and by `dispose` (including cascades and `dispose_all`). |
| Records and `id` reuse | Holds. Records hold and identity-check their native objects, the `stretch` tuple holds views, and `dispose` dirties the stretch set. |
| Constraint duplication | None. Sets are rebuilt as units, and a reorder of weighted children rebuilds to the same layout. |
| Blast radius | Only the AppKit engine subclass changes. Two new override points are recorded for the A1 seam map. No core or other-backend change. |

## 3. Risks and next action

**Residual risk:** validation depends on core routing every selector resolution through `_resolve_child_mount`. The per-path tests in the text guard this.

**Next action:** the lane may proceed to the family plan and checkpoint. P3-A and P3-B are text fixes the lane owner should apply in the next revision of the design. They are not blocking, and they need no further review round.
