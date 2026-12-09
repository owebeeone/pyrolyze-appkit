# AppKit Layout Mounts Design Review Checkpoint

Status: **design accepted at the `AppKitLayoutMountsDesign.md` revision with
sha256 `27f8e0019e09cdf42a008efa93e406f2fbe729c93a187ace2c6c66779804ca75`,
on `pyrolyze-appkit` `fa53dfebc8484e7ecabf018b6842cde7806f2142` and core
Pyrolyze `2fc0425b107f80f3407bfecb0fba740acc704a74`, after both round-2
reviewers reported GO on their re-verdicts. This accepts the design only.**

After that hash, only the design's status block and the `dev-docs/README.md`
entry changed, to record this acceptance. The reviewed revision was never
committed. It was reviewed from read-only snapshots pinned by hash.

## Review Ledger

| Pass | Object | Consistency | Safety | Disposition |
| --- | --- | --- | --- | --- |
| Round 1 | `fa53dfe` | NO-GO: four P2, three P3 | NO-GO: five P2, three P3 | [Remediation 1](AppKitLayoutMountsDesign-RemPlan-1.md). The core hook was dropped in favor of a backend-local route, an architectural change, so fresh reviewers were used. |
| Round 2 | sha256 `b575c547…` | NO-GO: one P2, six P3. All round-1 findings closed. | NO-GO: one P2, four P3. All round-1 findings closed. | [Remediation 2](AppKitLayoutMountsDesign-RemPlan-2.md). No architectural change, so the same reviewers re-verdicted. |
| Round 2 re-verdict | sha256 `27f8e001…` | **GO**: one new P3. All round-2 findings closed. | **GO**: two new P3. All round-2 findings closed. | Accepted. The P3s are carried forward. |

**Rounds.** Two remediation rounds were used, the maximum. No reviewer
classified any finding as a new architectural root cause, so the cap did not
stop the lane.

**Defects found in review.** Thirteen findings were blocking (P2):

| Round | P2 found | Shared root causes |
| --- | --- | --- |
| Round 1 | 9 | 4, each found by both reviewers |
| Round 2 | 2 | 1, also found as a P3 by the other reviewer |

The single P2 in round 2 that no one shared was the stretch priority: 749 let a
weight push a sibling out of the stack. Both round-1 reviewers had missed it,
and the lane owner reproduced it before remediation.

Escaped implementation defects are not applicable, because nothing is
implemented.

**Blind convergence.** The highest-confidence findings were found
independently by both axes:

- **Round 1:**
  - a reorder resets spacing and visibility;
  - size props turning off `translatesAutoresizingMaskIntoConstraints`;
  - validation ran after placement;
  - the core hook was an unproven prerequisite;
  - `stretch=0`.
- **Round 2:**
  - parity of Direct remount originals;
  - the validation message's kind;
  - `dispose` leaving size constraints active.
- **Re-verdict:** the nested-remount mark.

## Open Findings Carried Into The Family Plan

These are non-blocking P3s from the re-verdicts. Plan step L0.1 folded both
into the design text, with their tests. They await a focused re-check of
those two findings.

The L0.1 probe measured the `GravityAreas` threshold at 250, not about 251,
and widths of 47, 46 and 47 for its labels. The widths depend on the labels'
natural sizes, so the 32/32/32 below probably came from other labels. The design
records the measured values.

| ID | Root cause | Correction | Test |
| --- | --- | --- | --- |
| Consistency-2 P3-1 / Safety-2 P3-B (convergent) | The Direct remount mark is not specified as re-entrant. A nested remount inside `after_swap` can clear the outer mark, so the outer child records the backend's own value as its original. | Hold the marks as a per-node set: add on entry, discard in `finally`. Record an original after the return only for values that step 3 skipped. | Direct native test: remount a weighted container and its child in one render, then remove the parameter. The pre-stretch value must come back. |
| Safety-2 P3-A | "A hugging above 490 beats the weights, so that child keeps its natural size" holds under `Fill` but not under the default `GravityAreas`. There, a hugging of about 251 or more on one weighted child stops every weighted sibling from growing (probe: 32/32/32 in a 600-point row). | State the real behavior under the shipped distribution, add a Native Facts row, and add the case to Findings 1 (distribution) as evidence. | Native test of the three-label layout under the shipped distribution, asserting the documented widths. |

## Filed Evidence

**Reports.** Each is filed verbatim from the reviewer's final output:

- [Round 1 Consistency](AppKitLayoutMountsDesign-ReviewConsistency.md)
- [Round 1 Safety](AppKitLayoutMountsDesign-ReviewSafety.md)
- [Round 2 Consistency](AppKitLayoutMountsDesign-ReviewConsistency-1.md)
- [Round 2 Safety](AppKitLayoutMountsDesign-ReviewSafety-1.md)
- [Re-verdict Consistency](AppKitLayoutMountsDesign-ReviewConsistency-2.md)
- [Re-verdict Safety](AppKitLayoutMountsDesign-ReviewSafety-2.md)

**Prompts.** Round 1 and round 2 prompts were generated from the review-loop
template. They are filed as `AppKitLayoutMountsDesign-Prompt{Consistency,Safety}.md`
and `-1.md`, with machine-specific paths removed. The re-verdict requests were
sent to the same round-2 reviewers. Each named:

- the revised hash;
- RemPlan-2;
- the previous snapshot;
- the required closure table and changed-range analysis.

**Lane-owner checks.**

- Reproduced the 749 overflow and the 490 containment natively before
  remediation 2.
- Confirmed that the round-2 object and plan hashes matched the live tree
  throughout.
- Confirmed that no filed document contains a machine-specific absolute path.

No implementation, core test or GUI check ran. The native facts come from
headless PyObjC 12.2.2 probes on macOS 26.6.2, run by the reviewers and the
lane owner.

## Next Gate

Before any implementation, a family plan and checkpoint under the
[backend plan](AppKitNativeBackendPlan.md). It must:

- fold in the two carried P3s;
- add `_resolve_child_mount` and `direct_remount_node` to the A1 seam map, which
  must be reviewed before A2;
- carry Open Questions 1 to 3 into native tests.

The optional core hook, the core double-`on_unmount` report and the other
items in the design's Findings section need separate decisions.

These records were committed in `pyrolyze-appkit` on the owner's instruction;
nothing was pushed. The family plan is drafted as
[AppKitLayoutMountsPlan.md](AppKitLayoutMountsPlan.md).

## L0.1 Re-check

A focused re-check of the L0.1 revision (design commit `84d0404`) by one
fresh reviewer returned **GO**:
[report](AppKitLayoutMountsDesign-ReviewRecheck-L0.md). All three carried
findings (Consistency-2 P3-1, Safety-2 P3-A and P3-B) are closed. It filed
three new P3 text findings: N-1, the nested-remount test bullet named the
wrong node; N-2, the probe row did not state stack spacing 0; and N-3, small
gaps around the `GravityAreas` text and the plan's 251 threshold. The lane
owner corrected all three in the design and the plan during L2. L2.5's nested
remount test already gives the container its own `on_mount`, as N-1 asks.
