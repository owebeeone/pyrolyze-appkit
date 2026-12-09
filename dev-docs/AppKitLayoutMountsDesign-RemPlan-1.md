# AppKit Layout Mounts Design: Remediation Plan 1

**Object:** `dev-docs/AppKitLayoutMountsDesign.md`, reviewed at
`fa53dfebc8484e7ecabf018b6842cde7806f2142` (core Pyrolyze
`2fc0425b107f80f3407bfecb0fba740acc704a74`).

**Round-1 verdicts:**
- [Consistency](AppKitLayoutMountsDesign-ReviewConsistency.md): NO-GO, with four P2 and three P3. The reviewer pre-committed to GO on P2-1 to P2-4.
- [Safety](AppKitLayoutMountsDesign-ReviewSafety.md): NO-GO, with five P2 and three P3. The reviewer pre-committed to GO on P2-1 to P2-5.

**Remediation:** one merged revision of the design, the working-tree revision of the same file that follows `fa53dfe`. There is no patch series. No implementation, and no change outside `pyrolyze-appkit/dev-docs`.

## Blind Convergence

The two reviewers found five root causes independently. These are the highest-confidence findings of the round.

| Root cause | Consistency | Safety |
| --- | --- | --- |
| A reorder resets `spacing_after` and `visibility`, and the design said reorders need no work | P2-1 | P2-1 |
| Size props turn off `translatesAutoresizingMaskIntoConstraints` on frame-placed views | P2-2 | P2-4 |
| Validation runs after placement, and the stated failure outcome is false | P2-3 | P2-2 |
| The core hook was made a prerequisite without showing that the backend-local route fails | P2-4 | P2-5 |
| `stretch=0` is rejected despite the claimed Qt parity | P3-2 | P3-2 |

Two findings were raised by one reviewer only:
- Safety P2-3, the Direct remount `on_mount` ordering.
- Safety P3-1, sparse min/max validation.

## Dispositions

Every finding is accepted. None is disputed.

| ID | Disposition | Where in the revision | Closure test |
| --- | --- | --- | --- |
| C-P2-1 / S-P2-1 | After any stack placement change, the backend re-asserts managed spacing and visibility from its records. A native fact row records that the engine's remove-and-insert reorder resets them. The sentence "`order_changed` needs no work" is removed. | Applying step 4; Native Facts rows; Testing reorder bullet | Native test: a keyed reorder `[A,B,C]` → `[B,C,A]` and back, both modes. Both values hold on every child. |
| C-P2-2 / S-P2-4 | The backend never changes `translatesAutoresizingMaskIntoConstraints`. Size props take effect only on arranged children of a stack, whose flag the stack has already turned off. They are inert on the root and on plain-`view` children, which is documented and listed as a follow-up. "Hold in every container" is removed. A Decisions row is added. | Scope; Size Props; Applying step 6; Native Facts; Decisions; Findings 5 | Native tests: size props on a stack child (active while arranged, dropped on `None` and on removal). On the root and a plain-`view` child: no constraint, the flag and frame unchanged, and the frame follows the container after a resize. |
| C-P2-3 / S-P2-2 | Stack values are validated in an AppKit override of `_resolve_selector_mount_point`. In Transactional Mode core runs it before any child update or placement for that parent. In Direct Mode it runs in the parent sync before placement. The Validation section now states the real outcome per mode: Transactional clears the tree, and Direct retires the root. The design no longer promises to keep the old UI. | Validation table; Testing invalid-`hugging` bullet | Both modes: an invalid `hugging` on an arriving child. Transactional: raised before the stack or its children change, then the tree is cleared. Direct: the arrangement is unchanged, then the root is retired. |
| C-P2-4 / S-P2-5 | The AppKit route is now backend-local, through existing seams: `_resolve_selector_mount_point`, `_apply_child_mount_states`, the prop-apply overrides, `direct_remount_node`, `dispose` and `dispose_all`. The early return is limited to placement. The core hook moves to Findings 3 as an optional proposal behind the core owner's gate. The design no longer changes `pyrolyze`. | Status; Scope; "Where The Backend Hooks In"; Decisions; Findings 3 | Design review: the AppKit section stands without any core change. |
| S-P2-3 | The engine overrides `direct_remount_node`. After the held `on_mount` fires, if a managed hugging or compression value differs from the applied one, the live value becomes the new original and the applied value is written again. This gives Transactional parity. | "Remount and `on_mount`"; Testing `on_mount` bullet | Native test in both modes: `on_mount` sets hugging 500 on a weighted child. After first mount and after a forced remount, the live value is 1. After the stretch is removed, it is 500. |
| C-P3-1 | The Decisions table gains rows for error handling, placement recovery, constraint registry, the autoresizing flag, reorders, `stretch=0` and the hook route. The departure-sentinel row becomes moot because the hook is gone, and the departure-flag row says so. | Decisions | Line-by-line check of the analysis's Adapter Requirements and Backend Hook sections against the table. |
| C-P3-2 / S-P3-2 | `stretch` accepts 0 as "not weighted", the same as `None`. | Stack Parameters; Stretch; Decisions | Framework-free test: `stretch=0` is accepted, and changing a weight to 0 rebuilds the stretch set without the child. |
| C-P3-3 | `Priority` is split into `LayoutPriority` and `VisibilityPriority`. The phantom "enum rule" citation is dropped, replaced by the real reason (the parameters take any number in range). Author-facing meanings are added for `hugging` and `compression`. The Author View shows the import. | Named priorities; Stack Parameters table; Author View | Doc check, plus the existing native constant test. |
| S-P3-1 | Size-prop updates are merged into the view's size record and validated as a set before any prop of the view changes. | Size Props › Validation; Testing | Framework-free test: `min_width=50, max_width=100`, then only `min_width=150`, raises before any change. |
| S-P3-3 | Closed by removal: `_mount_parent_released` is no longer part of this design. Size records are dropped in `dispose` and `dispose_all`. The naming and once-only concerns are carried into Findings 3 for any future core proposal. | Replacement and disposal; Findings 3 | Design review: there is no release hook, and records are cleaned in `dispose` and `dispose_all`. |

## Also Applied

These are minor notes from the reports, not filed as findings:
- The generated module's imports must include `MountParamSpec` (Consistency, minor note).
- A sentence on prop omission versus explicit `None` for size props (Consistency, Surface).
- Records hold their native object and check identity on lookup, so `id` reuse cannot match a stale record (Safety, invariant table).
- Open Question 2 is extended to a weighted child that is detached and reattached (Safety, residual risk).
- The core double-`on_unmount` path on a failed Transactional publish is recorded as Findings 4. It is attributed to the reviewer and not confirmed by the lane owner.

## Re-review

The revision changes the architecture of the design, removing the core hook and moving the AppKit seams. Under the review-loop rules the next round therefore uses two fresh reviewers that replace the first two.

Each fresh reviewer inherits every round-1 finding on its axis. It re-runs each original counterexample against the revised text, including native probes where the original used one, and reports a prior-finding closure table and a changed-range analysis.

This is remediation round 1 of a maximum of two.
