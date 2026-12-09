# AppKit Layout Mounts Design — Consistency-AXIS REVIEW (Round 2 re-verdict)

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitLayoutMountsDesign.md`. This is the uncommitted revision 2 on top of HEAD `fa53dfebc8484e7ecabf018b6842cde7806f2142`, read from a read-only snapshot with sha256 `27f8e0019e09cdf42a008efa93e406f2fbe729c93a187ace2c6c66779804ca75`. The `dev-docs/README.md` entry also changed; its sha256 is `2550c4b3b67e8ee3309d93af95df9017654e2d36414570adccf959330b635dd7`. Status: "Design, under review". Remediation round 2 of 2 (the last). Date 2026-12-10.

**Baseline:**
- pyrolyze-appkit `fa53dfe`. pyrolyze `2fc0425b107f80f3407bfecb0fba740acc704a74`, reference only.
- At the start and at the end I checked:
  - the object hash and the README hash;
  - that the live copies of both files match the snapshots byte for byte;
  - the RemPlan-2 hash (`1e9a034f…`);
  - both HEADs.
  All matched.
- Code was read from git-archive snapshots at the tuple. The previous object is the round-2 snapshot (`b575c547…`).

**Date:** 2026-12-10

**Axis:** Consistency, re-verdict. I checked the revision against its controlling graph and re-checked my round-2 findings P2-1 and P3-1 to P3-6. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: GO** — 0 P0, 0 P1, 0 P2, 1 P3 (new, non-blocking). Every round-2 Consistency finding is closed. I found no new architectural root cause.

---

## Prior-finding closure table

| ID | Disposition claimed (RemPlan-2) | Verified on r3 | Status |
| --- | --- | --- | --- |
| P2-1 (convergent with Safety P3-2) — the Direct remount re-capture missed an `on_mount` value equal to the applied value | Mark the node, skip hugging and compression in step 3, then run the normal arrival after core returns | **Original counterexample re-traced:** `hugging=750`, with an `on_mount` that also sets 750, then a forced remount, then `hugging` removed.<br>• Core replaces the mountable in place on the same node object (`mountable_engine.py:758–772`). `direct.py:2700` passes `nf.mounted`, and `direct_sync_children` gets that same node from `ch.mounted` (`direct.py:2827–2828`). So the mark is visible to the parent apply during `after_swap` (`direct.py:2689–2690`).<br>• The arrival runs after the held `on_mount` (`mountable_engine.py:457–462`). It records 750 as the original, and removing the parameter restores 750, which matches Transactional (`mountable_engine.py:739–742`, then the parent apply).<br>• Same result for the variant where a weighted child's `on_mount` sets hugging 1. The 500 case is unchanged.<br>• Testing lines 568–571 add both cases in both modes. | Closed. A nested-remount gap in the new mark is filed as P3-1 below; it does not reopen this finding. |
| P3-1 — seams misdescribed; A1 seam map not updated; routing unpinned | Seam table marks which overrides are existing and which are new. Seam-map obligation stated. Routing assumption stated and tested. | • Lines 6–10, 51–52 and 272–286 are accurate. `_apply_child_mount_states`, `_apply_mount_props`, `_apply_changed_props`, `dispose` and `dispose_all` are existing overrides (`native_host.py:253–365`). `_resolve_child_mount` (private, `mountable_engine.py:1616`) and `direct_remount_node` (public, 409) are new.<br>• Lines 282–286 cite `AppKitA1ContractChecks.md`.<br>• Routing re-traced: every selector resolution goes through `_resolve_child_mount` (507, 522, 1269, 1602; `direct.py:2799`), and `_resolve_selector_mount_point` has only one caller (1628).<br>• Testing lines 579–582 cover all four paths. | Closed |
| P3-2 (convergent with Safety P3-3) — the message needs the kind, but the seam received only the native type | Move validation to `_resolve_child_mount` | • `_resolve_child_mount(parent_spec, child, selectors)` receives the `UIElement`, so `child.kind`.<br>• The Direct create-time call passes `UIElement(kind=kind, props={})` (`direct.py:2801`), so the kind is present there too.<br>• Fallback is unchanged: the override validates core's first match after core has chosen it.<br>• Testing lines 540–543 assert the message for `label` and for `text`. | Closed |
| P3-3 — `bool` accepted for float parameters, so `visibility=True` meant priority 1 | Every parameter rejects `bool`. "A number" means an `int` or a finite `float`. | Lines 107–116 apply the rule to all five parameters. Testing line 540 asserts it for each. The table and the tests now agree. | Closed |
| P3-4 (convergent with Safety P3-4) — `dispose` left size constraints active | `dispose` deactivates them. Native Facts row. Decisions note. Teardown test reworded. | • **Probe re-run:** a `width >= 46` constraint stays active and installed after `removeArrangedSubview_` plus `removeFromSuperview`. That matches the new Native Facts row (line 514).<br>• `dispose` now deactivates first (lines 202, 460–465). Decisions line 599 states it.<br>• The teardown test (lines 577–578) checks every formerly mounted view, including a stack removed with its children. | Closed |
| P3-5 — "created when set" contradicted "no constraint is created" | Lazy creation on first activation | • Lines 192–206 and 319: setting a prop only records its value. Constraints are created by the stack's apply step, or on a change while the view is arranged.<br>• The root and plain-view children are never arranged (root via `native_host.py:444–447`; plain `view` via `setSubviews_` at 390–393), so "no constraint is created" (line 575) can be met.<br>• A Transactional remount inserts the new view through `_restore_native_placement` before the parent apply. Its constraints are then created in step 6, which is consistent. | Closed |
| P3-6 — `dev-docs/README.md` stale | Entry rewritten | `README.md` lines 28–31 now say: stack parameters and size props, backend-local, no core change, two override points to record, under review. | Closed |

**Other-axis convergence.** Safety P3-2, P3-3 and P3-4 map to my P2-1, P3-2 and P3-4. All three are closed from the Consistency side, as recorded above.

## Changed-range analysis

I diffed the r2 snapshot against r3, and the README at `fa53dfe` against r3. Every hunk maps to a RemPlan-2 disposition or to its "Also Applied" list:

- **Status and review-record links.** C-P3-1, and record-keeping.
- **Scope line 51:** "which the backend plan allows". C-P3-1. This is consistent with plan lines 289–291 and 424–425.
- **Stack Parameters: "a number" and the `bool` rule.** C-P3-3.
- **Validation:** the `_resolve_child_mount` seam, the routing paragraph, and the reworded "parent's own changed props". C-P3-1 and C-P3-2, plus Also Applied.
- **Size Props:** lazy creation and dispose deactivation. C-P3-5 and C-P3-4.
- **Stretch:** priority 490, the "below 500" rule, hugging above 490 beating the weights, and reorder rebuilds. S-P2-1, plus Also Applied.
- **Seam table and A1 seam-map paragraph.** C-P3-1.
- **Wording:** "suggested module list". Also Applied.
- **Records:** `_StackLayout.stretch` holds views, and size constraints are created on first activation. Also Applied, and C-P3-5.
- **Step 3 exception, and Remount steps 1–4.** C-P2-1.
- **Replacement and disposal:** deactivation, and marking the stretch set dirty. C-P3-4, plus Also Applied.
- **Native Facts:** three new rows and a ratio row covering 490 to 999. C-P3-4, S-P2-1, and Also Applied for Open Question 2.
- **Testing:** the `bool` and message cases, containment, compression at 490, equal-value `on_mount`, the teardown rewording, and the four resolution paths. Each one maps to a disposition.
- **Decisions:** the registry row and the stretch-priority row. C-P3-4 and S-P2-1.
- **Open Questions 1 and 2.** S-P2-1, plus Also Applied.
- **Findings 4.** S-P3-1.
- **README.** C-P3-6.

**Changes outside the dispositions:** none.

**New architectural root cause:** none. The validation seam moved up one call, within the same resolution step. The remount deferral is local to the AppKit engine. The priority change is a constant plus its rationale. None of these changes the call graph or a core interface. The one new finding (P3-1) concerns how the mark is specified, not the architecture.

**Surface items that changed:**
- The `bool` rule closes the inverted-`visibility` trap.
- Priority 490 is not set by authors directly, but it shows through the statement "a hugging above 490 beats the weights".
  - A probe with weight 490 against hugging 489, 490 and 491 gave weight-wins, weight-wins (no ambiguity at the tie) and hugging-wins. So the line-235 rule holds at the tie, including for `LayoutPriority.drag_cannot_resize_window`.
- The seam table is internal.
- No defaults changed, and no unset path changed.

## 0. Evidence base

- **Documents.**
  - Full r2 and r3 diff. README diff.
  - RemPlan-2 in full.
  - Safety round-2 report headers (P2-1 and P3-1 to P3-4).
  - `dev-docs/AppKitA1ContractChecks.md` lines 31–36 and 181.
  - Backend plan lines 289–291 and 424–425.
- **Core code** (`src/pyrolyze/`):
  - `backends/mountable_engine.py`:
    - `direct_remount_node` 409–465.
    - `_replace_node_mountable` 744–781.
    - `_remount_node` 720–742.
    - Resolution 1595–1683.
    - Callers of `_resolve_child_mount`: 507, 522, 1269, 1602.
  - `runtime/direct.py`:
    - Remount and `after_swap` 2660–2714.
    - Children reconcile 2255–2307.
    - Entry collection 2823–2831.
    - Create-time resolution 2785–2806.
- **AppKit code:**
  - `native_host.py`: existing overrides 253–395; host 444–447.
  - `_proof_manifest.py` 57–58 (`label` and `text` share `NSTextField`).
- **Native probes** (headless, macOS 26.6.2, PyObjC 12.2.2; throwaway scripts in the review scratch directory, not committed):
  - Ratio: at priorities 490, 500 and 749, 1:1 gave **277/46/277** and 1:2 gave **185/46/369**. No view was ambiguous.
  - Containment: a 300-point row holding a long label, a short label and an OK button, with the two labels weighted 1:1 and hugging 1. At 490 and 500, b was 87 and the button was at x 254. At 501 and 749, b grew to 165 and the button was at x 332. That held under both `GravityAreas` and `Fill`. The flip between 500 and 501 that the design reports reproduces. My label widths differ from the design's row because the text differs.
  - Hugging against a 490 weight: 491 beats the weight; 489 and 490 do not; no ambiguity at any value.
  - Size constraint after removal: still active (P3-4 re-run).

## Problem, requirement provenance, and scope

- **Requested outcome.** Still one design document, with no phasing and no implementation authority.
- **Components changed.** Only pyrolyze-appkit `dev-docs`: the design and the README entry. Core is untouched, and no prerequisite is added.
- **New overrides.** The two new override points are AppKit-subclass overrides. The plan sanctions those (plan lines 289–291 and 424–425). The checkpoint's consult rule (line 49) applies to *changes* in shared runtime, which this design does not make. The design now states that the seam map must record the two points before A2.
- **Deferrals respected.** The outcome of root and plain-view size props, split and grid, and the outcomes of Findings 1–5.

## 1. Findings

### [P3-1] The Direct remount mark is not specified as safe for nested remounts

- **Location:** "Remount and `on_mount`" steps 1–4 (lines 410–421). Each step refers to "the mark" in the singular.
- **Violated invariant:** the parity the section promises (lines 423–427) must also hold when one remount happens inside another remount's `after_swap`.
- **State sequence (Direct):**
  1. Weighted child X of row R is a `column` with `hugging=750` and an `on_mount` that sets 750. In one render, X's `frame` changes, and so does the `frame` of its child Y. `frame` is `CREATE_ONLY_REMOUNT` on every kind (`_proof_manifest.py:29–30`).
  2. `direct_remount_node(X)` marks X. Inside X's `after_swap`, `_reconcile_children(nf=X, …)` (`direct.py:2685–2688`) patches Y. That calls `direct_remount_node(Y)`, which marks Y and clears the mark on return.
  3. Only then does X's `after_swap` sync R (`direct.py:2689–2690`).
  4. If the mark is a single slot, X is no longer marked at that point. Step 3 records X's original as 250, before X's `on_mount` has run. Transactional records 750.
- **Impact:** the P2-1 divergence comes back for the nested case under a plausible reading of the text. The trigger is narrow: two frame-driven remounts in one render. A reader who implements the mark as a set does not hit it.
- **Remedy:** say that marks are held per node, in a set keyed by node identity, or saved and restored around each call. Each mark's arrival must run when that node's own call returns.
- **Closure test:** a native Direct test. Remount X and its child Y in the same render, with X set up as above. Remove `hugging` from X and assert that its live hugging is 750.

## 2. Invariant analysis

- **Parity.** Transactional and Direct now record originals at the same point relative to `on_mount` for:
  - first mount (fires before the parent sync in both modes);
  - Transactional remount (fires before the parent apply);
  - Direct remount (arrival deferred until after `on_mount`).
  The one exception is P3-1's nested case under a single-slot reading.
- **Validation coverage.** All four resolution paths go through the override. The Direct create-time call swallows the error, so it surfaces at the sync. Raising on a match does not change which selector is chosen.
- **Size constraint lifecycle.**
  - Created only for arranged views.
  - Deactivated by step 6 on removal and by `dispose`.
  - Never created for the root or for plain-view children.
  - The probe confirms why `dispose` must deactivate them.
- **Stretch.**
  - 490 keeps the stack's content inside its bounds and reproduces the reported ratios.
  - Open Question 1 (compression under squeeze) is still left to native tests, as stated.
  - A reorder that rebuilds the weight set is now described accurately.
- **Testing.** Every bullet can now be satisfied with the existing both-mode harness (`tests/test_direct_mode_appkit.py`).

## 3. Risks and next action

- **Residual risks:**
  - compression resistance against the 490 weights under squeeze (Open Question 1);
  - restoring `MustHold` after a detach (Open Question 2);
  - the nested-remount mark (P3-1).
- **Next action:** P3-1 does not block. The lane owner may fold the one-sentence "per-node mark" fix and its test into the design, or carry it to the family plan. No further review round is needed on the Consistency axis.
