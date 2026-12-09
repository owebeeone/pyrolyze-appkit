# AppKit Layout Mounts Family: Remediation Plan 1

Round 1 of the family acceptance review (plan Review Gates, "Family acceptance
after L3") reviewed `pyrolyze-appkit` `b48ee05` with core `pyrolyze`
`988395f`.

- [Consistency review](AppKitLayoutMountsPlan-ReviewConsistency.md):
  **NO-GO**, with one P2 and six P3s. The reviewer pre-committed to GO on a
  revision that resolves P2-1 by either option.
- [Safety review](AppKitLayoutMountsPlan-ReviewSafety.md): **GO**, with four
  P3s. Its A1 seam-map review proved all the Planned Seams rows.

**Blind convergence.** Consistency P3-5 and Safety P3-4 independently found
the same gap: the checkpoint does not report native and source-only results
separately, as `AppKitNativeBackendPlan.md` requires.

## Owner decision

P2-1 is resolved by option (b): document the limitation. The owner decided
this on 2026-12-10 ("documenting the limitation for P2-1 is fine"). Option (a),
having the backend hold unweighted siblings at a preferred size, is recorded in
the design's Findings as a follow-up. It is not implemented.

## Patch shape

All findings are merged into one patch on `b48ee05`. The patch changes
documents, the `doc` strings in `_proof_manifest.py`, one heading in
`_curated_generation.py`, the regenerated `_generated/` library, and tests.
Nothing in the engine (`native_host.py`, `placement.py`, `layout.py`) changes.
The patch is not architectural, so the same two reviewers re-verdict it.

The patch is built on a clean copy of `b48ee05`, because uncommitted demo
catalog work in the live tree touches the same files. It is applied to the
live tree when it lands.

## Dispositions

| ID | Disposition | Closure test |
| --- | --- | --- |
| C-P2-1 | Option (b). The design's `stretch` row and its Stretch section state the precondition: an unweighted sibling keeps its size only if it has an intrinsic size along the axis or size props. Siblings without an intrinsic size, such as an editable `text` or a plain `view`, are not held, and with a single weighted child the result is not determined. The design gives the two patterns that work: weight every expanding child, or give the unweighted sibling size props. "This matches Qt" is qualified, and so is the Decisions row about `stretch=0`. Native Facts records the reviewer's measured table. The `stretch` `doc` carries the precondition in one line. Findings gains the option (a) follow-up. | New native tests in `tests/test_layout_mounts_stretch.py`, run in both modes. In a 600-point row with a 46-point gutter and spacing 0: (1) weighted `label` with an unweighted `label` gives the weighted child the free space; (2) weighted `text` with an unweighted `text` held by `min_width`/`max_width` gives the weighted child 600 − 46 − that width; (3) two `text` children weighted 3 and 1 split the free space 3:1. A docstring assertion checks the precondition text. |
| C-P3-1 | `_SIZE_NOTE` adds: leaving the prop out of a later render keeps the current value; unset by default. | Docstring text assertion. |
| C-P3-2 | The generated heading names the selector as `mounts.views(...)`, passed through `mount()`, without the `AK` alias. The `doc` strings name `pyrolyze_appkit.layout.LayoutPriority` and `pyrolyze_appkit.layout.VisibilityPriority`. | Docstring text assertions. |
| C-P3-3 | Each stack `doc` carries the design table's valid values: `stretch` an integer of 0 or more, `spacing_after` a finite number of 0 or more, `hugging`/`compression` 1 to 1000, `visibility` 0 to 1000. The `stretch` `doc` says it sets the child's axis hugging to 1 unless `hugging` is given. The size note says values are 0 or more and the minimum may not exceed the maximum. | Docstring text assertions. |
| C-P3-4 | The design's status block is updated: implemented at `b48ee05`, L0.1 re-check GO, family acceptance under review. The "no core change" clauses (Status, Scope out-of-scope list, Core section) are qualified as "beyond the 2026-12-10 amendment's `doc` field". The amendment lists the clauses it supersedes. In `dev-docs/README.md`, the family entry is updated to match and links the family checkpoint. | Documentation; the reviewer re-reads it. |
| C-P3-5 + S-P3-4 | The checkpoint reports native-gated and other results separately (175 native-gated, all run, none skipped, 142 of them in the family's files; 171 other, 170 passed and 1 strict xfail). It removes the incorrect sentence and records the revision as `b48ee05` plus this patch. | Documentation; numbers re-derived on the patched copy. |
| C-P3-6 | (a) `MacOSReleaseRun.md` states the core floor as `pyrolyze` 0.1.3. (b) The family checkpoint states that L3's placement tests are offered as A3 evidence, and the backend checkpoint gains a one-line pointer. | Documentation. |
| S-P3-1 | Option (b). The design's general restoration rule and Open Question 3 say that hugging and compression restore the value recorded on arrival, while `spacing_after` and `visibility` restore AppKit's defaults (`UseDefault` spacing, `MustHold` visibility), with the reason: the engine already resets custom spacing on any reorder, so a recorded original would not survive anyway. | Native test in both modes for the reviewer's S5 sequence, asserting hugging is restored to the app's 300 and spacing to `UseDefault`. |
| S-P3-2 | Each stack `doc` replaces "None leaves it unmanaged" with: removing a value restores what the child had before (spacing and visibility: AppKit's default), overwriting changes made since. | Docstring text assertions. |
| S-P3-3 | `_SIZE_NOTE` and the design's Size Props section say the constraints are required: in a root stack they can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. | Docstring text assertion. |
| A1 rows | L3.4's rule: the Safety review proved the three Planned Seams rows (and the two extended rows), so `AppKitA1ContractChecks.md` marks them proved by that review, citing it. | Documentation. |

## Process

1. Apply the patch to the clean copy of `b48ee05`. Regenerate the library with the recorded generator command. Run the full suite on the copy.
2. Send the patch, this plan and the patched copy's hash to the same two reviewers for re-verdict. Their reports are filed as `-ReviewConsistency-1.md` and `-ReviewSafety-1.md`.
3. When both report GO, apply the patch to the live tree. Its uncommitted demo catalog work is regenerated together with it. Then mark acceptance in the family checkpoint.
