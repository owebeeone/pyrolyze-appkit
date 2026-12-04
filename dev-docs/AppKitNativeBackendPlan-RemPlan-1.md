# AppKit Plan Remediation 1

Status: proposed corrections; originating counterexamples require independent
re-verification. Plan acceptance only, not runtime implementation acceptance.

Baseline: AppKit `5221aff1e34a6afba0766cb7ce4be750c17ad906`, core
`858887b340273bca04272105263844636551b202`.

Both independent axes returned NO-GO. There was no duplicate root cause across
axes. Merge: four P2 blockers and one nonblocking P3, all accepted for correction.

| Origin and ID | Disposition | Closure requirement |
| --- | --- | --- |
| Consistency P2-1 | Retain existing default Darwin Cocoa dependency; remove nonexistent native extra and define installation matrix | Compare plan with metadata; A6 inspects markers/extras and normal versus intentionally incomplete installs |
| Consistency P3-1 | Separate test commands by owning repository | Inventory each existing core operand; AppKit future tests remain explicitly future obligations |
| Safety P2-1 | Mandatory backend-local notification ingress before runtime callbacks; main-thread ownership and generation validation | Re-run paused-attempt and retired-subscription counterexamples; A1/A5 require Grip-path proof and observable error recovery |
| Safety P2-2 | Non-reentrant host mutation; synchronous recursion rejected, queued events/close deferred | Re-run placement notification requesting update/close; require token revalidation and no recursive entry or stale overwrite |
| Safety P2-3 | Atomic admission/close with pending-completion tracking and dispatcher-independent settlement | Re-run undispatched close, closure race, posting/apply errors, and late callbacks; require exactly one terminal outcome |

The amendment changes the host mutation and notification boundary, so fresh
Consistency and Safety reviewers replace the initial pair per review-loop step
5.5. Each inherits its axis's original counterexamples and reports a closure
table. No third concurrent reviewer. This is remediation round 1 of at most 2;
public API shape remains provisional at A1, with no API freeze claimed.

The inherited core lockfile stays excluded. No backend code, shared runtime,
compiler, package dependency metadata, push, or GUI acceptance is authorized
by this review checkpoint. Exact revised tuple is recorded in re-review prompts.
