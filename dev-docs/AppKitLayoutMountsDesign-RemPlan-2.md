# AppKit Layout Mounts Design: Remediation Plan 2

**Object:** `dev-docs/AppKitLayoutMountsDesign.md`, reviewed at revision 1. That is
`fa53dfe` plus the uncommitted revision with sha256
`b575c547bdcfeb340e8e0b58341b099084e3aafd670584c7916083266e091b9a`. Core
Pyrolyze is `2fc0425b107f80f3407bfecb0fba740acc704a74`.

**Round-2 verdicts.** The fresh reviewers replaced the round-1 reviewers.

- [Consistency](AppKitLayoutMountsDesign-ReviewConsistency-1.md): NO-GO, one P2 and six P3. It pre-committed to GO on P2-1. It closed every round-1 Consistency finding, except one Decisions item, which it re-filed as P3-4.
- [Safety](AppKitLayoutMountsDesign-ReviewSafety-1.md): NO-GO, one P2 and four P3. It pre-committed to GO on P2-1. It closed every round-1 Safety finding.

Both reviewers classified their findings as **no new architectural root
cause**, so the two-round cap is not triggered.

This is remediation round 2, the last one allowed. It is one merged revision of
the design, plus the `dev-docs/README.md` entry. There is no implementation.

## Blind Convergence

| Root cause | Consistency | Safety |
| --- | --- | --- |
| The Direct remount re-capture compares the live value with the applied value. So an `on_mount` value equal to the applied value keeps the pre-`on_mount` original, and the modes diverge. | P2-1 | P3-2 |
| The specified validation message needs the child kind, but `_resolve_selector_mount_point` receives only the native type. `label` and `text` share `NSTextField`. | P3-2 | P3-3 |
| `dispose` drops the size records without deactivating the constraints. A single-view constraint stays active after `removeFromSuperview`, which was probed. | P3-4 | P3-4 |

The two reviewers rated the first root cause at different severities. It is
handled as the P2.

## Lane-Owner Verification

Safety P2-1 was reproduced independently before remediation, with a native
probe under PyObjC 12.2.2 on macOS 26.6.2.

**Overflow case.** A 300-point row holds a long label, a short label and an OK
button. The two labels are weighted 1:1 with hugging 1.

| Weight priority | Button position | Short label width |
| --- | --- | --- |
| 749 or 501 | x=398, outside the row | 206 |
| 500 or 490 | x=254, inside the row | 62 |

Both `GravityAreas` and `Fill` behaved the same.

**Ratio case.** The 1:2 row gave widths 185/46/369 at all four priorities, with
no ambiguity.

## Dispositions

Every finding is accepted, and none is disputed.

| ID | Disposition | Where | Closure test |
| --- | --- | --- | --- |
| S-P2-1 | The weight priority becomes 490 (`LayoutPriority.drag_cannot_resize_window`), with the stated rule that it must stay below 500. The design adds a Native Facts containment row and changes the ratio row to "490 to 999". It also corrects the Decisions rationale, reframes Open Question 1, and states that an explicit hugging above 490 beats the weights. | Stretch; Native Facts; Decisions; Open Questions | A native containment test in a row and a column: every frame is inside the stack, and the ratio holds when free space allows. Plus the compression-under-squeeze test at 490. |
| C-P2-1 / S-P3-2 | The Direct remount now defers the remounted child's hugging and compression arrival until after `on_mount`. The engine marks the node, step 3 skips that node's hugging and compression, and after core returns the engine runs the normal arrival: read live as the original, then write. The mark is cleared on error. This follows the Consistency remedy. The Safety alternative, "always re-read live", would record the backend's own applied value as the original when `on_mount` does not touch it, so it is not used. | Applying step 3; Remount and `on_mount`; Testing | A native test in both modes. `on_mount` sets the applied value, hugging 1 on a weighted child and 750 with explicit `hugging=750`. Force a remount, then remove the parameter. The live value must be 1 and 750 respectively. The 500 case is kept. |
| C-P3-1 | The text now says which seams AppKit already overrides and which two are new: `_resolve_child_mount` is private and `direct_remount_node` is a public Direct seam. It records that the A1 seam map must add them. It also states the core routing assumption the validation depends on. | Status; Validation; Where The Backend Hooks In | Doc check, plus an invalid-value test through each resolution path: Transactional full, Transactional incremental, Direct create and Direct selector change. |
| C-P3-2 / S-P3-3 | Validation moves to an override of `_resolve_child_mount`, which receives the child element and so its kind, on every resolution path. | Validation | A framework-free test of the exact message for a `label` child and for a `text` child. |
| C-P3-3 | Every parameter rejects `bool`. "A number" is defined as an `int` or a finite `float`. | Stack Parameters; Testing | A framework-free test that `True` and `False` raise for each of the five parameters. |
| C-P3-4 / S-P3-4 | `dispose` deactivates a view's size constraints before dropping its record. A Native Facts row records that AppKit leaves them active. The Decisions registry row notes deactivation on dispose. The teardown test checks that no backend constraint is active on any formerly mounted view, including a stack removed with its children. | Size Props; Replacement and disposal; Native Facts; Decisions; Testing | The native teardown test as reworded. |
| C-P3-5 | Size constraints are created lazily, on first activation by the stack's apply step or on a change while the view is arranged. A view that is never arranged never gets one, so the root and plain-view test, "no constraint is created", is satisfiable. | Size Props; Records | The existing root and plain-view native test. |
| C-P3-6 | The `dev-docs/README.md` entry no longer mentions the core hook. It says the design is backend-local, adds two override points the A1 seam map must record, and is under review. | `dev-docs/README.md` | Doc check. |
| S-P3-1 | Findings 4 now states the real exposure. A direct child's bad stack parameter is caught before removal. A nested stack's parameter, or a bad size prop, raises inside the parent's child loop after the removed children's `on_unmount`. | Findings 4 | Doc check. |

## Also Applied

These are minor notes from the round-2 reports, not filed as findings.

- **Validation wording.** "That parent … untouched" now says the parent's own changed props were already applied. (Consistency §2)
- **Reorder rebuilds.** The text states that a reorder of weighted children rebuilds the stretch set, because the anchor may change, and that the result is the same layout. (Consistency §2)
- **Module wording.** "The backend plan reserves `placement.py`" becomes "suggests". (Consistency §2)
- **Stretch records.** `_StackLayout.stretch` now stores child views instead of `id`s, and `dispose` marks the stack's stretch set dirty when it drops a child record. (Safety, invariant table)
- **Open Question 2.** It records the detach and reattach probe result, which found weights and custom spacing intact. (Both reviewers)

## Re-review

The changes since revision 1 are limited to these dispositions:

- a constant and its rationale;
- the remount deferral;
- the validation seam, moved from `_resolve_selector_mount_point` to `_resolve_child_mount`;
- dispose deactivation and lazy creation;
- the `bool` rule;
- text corrections and the README entry.

None of these changes an interface, the architecture or the call graph that
round 2 reviewed. The validation seam is the same resolution step, wrapped one
call higher. Under the review-loop rules the re-verdict therefore goes to the
**same two round-2 reviewers**, with their context intact. Each checks its own
counterexamples on the revised tuple and reports a prior-finding closure table
and a changed-range analysis.

This is the last remediation round allowed. If a reviewer finds a new
architectural root cause, the lane stops and the decision passes to the
operator.
