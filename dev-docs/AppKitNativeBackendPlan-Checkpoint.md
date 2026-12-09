# AppKit Review Checkpoint

Status: **design accepted at AppKit
`8125e4643d25bf58d9cb77706c51ae38cb199e57` and core Pyrolyze
`858887b340273bca04272105263844636551b202` after both replacement reviewers
reported GO; this accepts the plan only**.

## Review Ledger

| Pass | Object | Consistency | Safety | Disposition |
| --- | --- | --- | --- | --- |
| Initial | AppKit `5221aff1e34a6afba0766cb7ce4be750c17ad906` | Ohm: NO-GO, one P2 and one P3 | Bacon: NO-GO, three P2 | One merged correction, all findings accepted |
| Remediation 1 | AppKit `8125e4643d25bf58d9cb77706c51ae38cb199e57` | Nash: GO, both inherited findings closed | Archimedes: GO, all three inherited findings closed | Accepted design only |

Core remained at the tuple above for both passes. Initial reviewers were
independent and peer-blind. Replacement reviewers were required because the
amendment defined notification ingress and the non-reentrant mutation boundary;
they inherited and independently retraced every prior finding on their axes.
No current-round report was shared between peers. No surface freeze was claimed.

One remediation round used, of a maximum two. Four P2 and one P3 discovered
at draft review; zero open findings and zero new roots in remediation. There
was no duplicated root across initial axes. Implementation escaped-defect counts
are not applicable: backend implementation has not begun.

## Filed Evidence

- [Initial Consistency report](AppKitNativeBackendPlan-ReviewConsistency.md)
- [Initial Safety report](AppKitNativeBackendPlan-ReviewSafety.md)
- [Merged remediation](AppKitNativeBackendPlan-RemPlan-1.md)
- [Consistency closure report](AppKitNativeBackendPlan-ReviewConsistency-1.md)
- [Safety closure report](AppKitNativeBackendPlan-ReviewSafety-1.md)
- Initial and remediation prompts are filed beside these reports using the
  `AppKitNativeBackendPlan-Prompt` naming prefix.

Reports are filed verbatim. Machine-specific execution paths were removed from
filed prompt copies, not from reviewer testimony. The lane owner additionally
verified the three named core test operands belong to core, dependency metadata
declares default Darwin Cocoa with only development extras, and patch whitespace
checks pass. No native tests, runtime regressions, or GUI checks ran in this
documentation review. Earlier scaffold build checks do not prove this design.

## Next Gate

A1 must prove constructor and mount-engine compatibility, native ownership,
background Grip ingress before runtime mutation, stale-notification rejection,
reentry protection, and partial-native-apply recovery. Queued submission, if
included, must prove exactly-once settlement independent of dispatcher survival.
Stop before A2 and consult if required seams demand shared runtime/compiler
changes. Build admission integration and framework-free source checks remain
explicit proof obligations; no release, version, or full catalog acceptance.

The inherited core `uv.lock` remains excluded and unchanged. Review records
and plan checkpoints are committed locally through GWZ; no push is authorized.

Layout mounts family: accepted separately (see the
[family checkpoint](AppKitLayoutMountsPlan-Checkpoint.md)). Its placement
tests are offered as A3 evidence; they are not A3 acceptance.
