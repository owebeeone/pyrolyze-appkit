<!-- Filed verbatim from the re-checker's final output. The only edit: the
machine-specific scratch directory is written as <scratch>/. -->

# Re-check: L0.1 closure of carried P3s (AppKit layout mounts design)

**Object:** `pyrolyze-appkit` commit `84d0404b10fbd00d66d53a66cf28ec885a1c6663`, `dev-docs/AppKitLayoutMountsDesign.md` sha256 `77e721a6d5444c3fa297b31ca14cc00bbf34e5a80c37e762a13911ab97cea8ac`. The working tree is clean under `dev-docs/`.
**Scope:** I re-checked Consistency-2 P3-1, Safety-2 P3-B and Safety-2 P3-A against the L0.1 revision. The check was read-only. The only file I wrote is a scratch probe.
**Sources:**
- `dev-docs/AppKitLayoutMountsDesign-Checkpoint.md`, section "Open Findings Carried Into The Family Plan".
- `dev-docs/AppKitLayoutMountsDesign-ReviewConsistency-2.md` (P3-1) and `dev-docs/AppKitLayoutMountsDesign-ReviewSafety-2.md` (P3-A, P3-B).
- `git show 84d0404 -- dev-docs/AppKitLayoutMountsDesign.md`.
- For context: `dev-docs/AppKitLayoutMountsPlan.md` (L2.5, L3.1), `dev-docs/AppKitA1ContractChecks.md` (seam rows), and core `mountable_engine.py`, which has no `dispose`. That confirms the seam-table note that `dispose` and `dispose_all` are AppKit's own methods.

**Probe:** `<scratch>/p3a_probe.py`, run with `.venv/bin/python` (PyObjC 13.1) in a headless window. It builds a 600-point `NSStackView` row of three labels: "Alpha", "Beta", "Gamma". It adds weight constraints `ci.width == c1.width` at priority 490. Two labels get hugging 1; the special label (index 0, 1 or 2) gets an explicit hugging. It reads alignment widths after `layoutSubtreeIfNeeded`.

## Closure table

| Finding | Verdict | Evidence |
| --- | --- | --- |
| Consistency-2 P3-1 / Safety-2 P3-B (convergent): the remount mark is not re-entrant | **Closed** in the specification text. The test bullet that goes with it has a new P3 (N-1 below). | Remount steps 1–4 (design lines 427–446):<br>• The marks are held as a set of nodes.<br>• Each call adds its own node and discards it in `finally`.<br>• Step 2 records which of hugging and compression it skipped.<br>• The arrival after return runs only for skipped values.<br>• A paragraph states that a nested remount cannot clear the outer node's mark.<br>This matches both remedies: Consistency's "set keyed by node identity" and Safety's "add on entry, discard in finally; record only skipped values".<br>I re-traced Safety's 7-step sequence (N marked, nested C added and discarded, N still in the set, R's sync skips N, arrival after N returns) and Consistency's X/Y sequence. Both now record the value `on_mount` left. Mode parity holds.<br>The seam-table and status edits in the same commit are accurate. Core `MountableEngine` has no `dispose`, and `native_host.py:327,353` has the AppKit methods. |
| Safety-2 P3-A: "above 490 beats the weights" is false under `GravityAreas` | **Closed** for the main claim, the numbers, the Findings 1 evidence and the test bullet. Two text nits are filed as N-2 and N-3. | Stretch step 2 (lines 242–251) now states:<br>• Under `GravityAreas`, 250 to 490 stops every weighted sibling from growing.<br>• Below 250 the weights share the free space.<br>• Above 490 the child keeps its natural size, with the anchor caveat.<br>• Under `Fill`, a hugging up to 490 does not stop the weights.<br>Native Facts row (line 552), Findings 1 evidence (lines 676–680) and the Testing bullet (lines 602–606) were added.<br>The probe run with stack spacing 0 reproduces every stated number, within sub-point rounding:<br>• `GravityAreas`, hugging 1 to 249: 200/200/200 for the special label at each index.<br>• Hugging 250, 251, 300, 489 and 490, on any one label: 46.5/46.5/46.5. Stated as 47/46/47, about 140 of 600.<br>• Above 490 (491, 500, 750) on the third label: 46.5/46.5/46.5.<br>• Above 490 on the anchor: 34.5/34.5/46.5. Stated as 35/34/47.<br>• `Fill`, 1 to 490: 200/200/200.<br>• `Fill`, above 490 on the third label: 277/276.5/46.5. Stated as 277/277/46.<br>• `Fill`, above 490 on the anchor: 34.5/34.5/531.<br>The threshold is exactly 250: 249 stretches and 250 does not. The checkpoint's note that Safety's "about 251" was off by one is confirmed. |

## New findings

### [P3] N-1: The nested-remount test bullet checks the wrong node, so it cannot catch the defect it is meant to guard

- **Location:** Testing, design lines 598–601: "Direct Mode only: a weighted container and its weighted child remounted in the same render … the child's live hugging is its pre-stretch value, not 1." Plan L2.5 uses the same wording.
- **Problem:** The node at risk is the outer container X, the weighted child of row R. A nested remount of X's child Y could clear X's mark. Y's own mark is set and cleared correctly under any implementation, so asserting on Y detects nothing.
- **A defect the bullet would miss:** a single-slot mark combined with the new "arrival only for skipped values" rule.
  1. Y's discard clears the slot, so X is no longer marked.
  2. R's sync records X's original before X's `on_mount` runs.
  3. If X has no `on_mount`, that original is still the pre-stretch value, so even an assertion on X passes.
  4. The divergence only shows when X's `on_mount` sets hugging. Consistency-2's closure test does exactly that: X with `hugging=750`, an `on_mount` that sets 750, then the assertion that X's live hugging is 750 after removal.
- **Remedy:**
  - Make X the subject of the assertion: "the container's live hugging".
  - Give X an `on_mount` that sets a hugging value different from the backend's, and assert that value after removal.
  - Optionally also assert on Y.
- **Related inconsistency:** plan L2.5 says "in both modes … each removal restores the `on_mount` value", but the design bullet says "Direct Mode only … pre-stretch value, not 1". Align the two when fixing this.

### [P3] N-2: The Native Facts row leaves out the stack spacing, and the numbers depend on it

- **Location:** design line 552, and the Testing bullet at lines 602–606, which says "widths match the measured ones".
- **Evidence:** the stated widths only hold with `spacing=0`. With `NSStackView`'s default spacing of 8 (the `row` kind does not force 0), the same probe gives:
  - `GravityAreas`, below 250: 194/195/194.
  - `Fill`, above 490 on the third label: 269/268/46.
  - The "free space stays empty" and "equal and fill the row" shapes still hold.
- **Impact:** an L3.1 test written against the stated numbers on a default `row` will fail. That could mislead the implementer into "fixing" correct code.
- **Remedy:** add "spacing 0" (`AK.row(spacing=0)`) to the row's setup column. Alternatively, have the test assert relations (equal widths, sum equal to row width minus spacing) rather than absolute numbers.

### [P3] N-3: Minor text gaps around P3-A

- **Above 490 under `GravityAreas`:** Stretch step 2 says only that the child keeps its natural size. Under `GravityAreas` the free space still stays empty above 490. The probe shows 46.5/46.5/46.5 on the third label, and 46.5/28/46.5 with the special label in the middle. A reader could infer the siblings grow there. Findings 1 ("250 or more") is correct, so this is incompleteness, not a contradiction. Suggest adding "and under `GravityAreas` the free space still stays empty".
- **Stretch step 1:** "Below 500 the weights only share out free space" (line 238) is unchanged. Under `GravityAreas` with hugging 250 or more, the weights do something else: they widen narrower siblings (Beta goes from 28 to 46.5) while leaving the free space empty. Safety-2 cited this phrase as part of the P3-A location. It is still loosely true about not overflowing the stack, but it now reads against step 2.
- **Plan L3.1:** says "hugging 251 or more", but the measured threshold is 250. A test at 251 passes but misses the boundary value.

## Verdict

**GO.** All three carried findings are closed in the design's specification and stated native facts. The PyObjC 13.1 probe reproduced every number, given spacing 0. The new findings are non-blocking P3s:
- N-1 should be fixed in the Testing bullet and plan L2.5 before L2.5 writes its nested-remount test.
- N-2 and N-3 are text touch-ups to make before L3.1.