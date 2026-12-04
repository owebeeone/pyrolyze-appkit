# AppKit Native Backend Plan — Safety-AXIS REVIEW

**Review object:** AppKit `dev-docs/AppKitNativeBackendPlan.md` at `8125e4643d25bf58d9cb77706c51ae38cb199e57`; amended design draft, remediation round 1; no implementation or GUI acceptance.
**Baseline:** AppKit `8125e4643d25bf58d9cb77706c51ae38cb199e57`; core Pyrolyze `858887b340273bca04272105263844636551b202`. Reviewed committed documents and interfaces using `git show HEAD:`.
**Date:** 2026-10-10
**Axis:** Safety: attack notification ingress, main-thread dispatch, reentry, ownership, publication, placement, editing, cleanup, and shutdown. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: GO** — zero open findings. All three prior Safety P2 findings close at the draft-contract level. This verdict does not certify executable regression results or backend implementation.

---

## 0. Evidence base

- Read workspace `AGENTS.md`, `AGENTS_GWZ.md`, and the designated review-loop skill.
- Read AppKit `AGENTS.md`, `README.md`, `dev-docs/README.md`, the complete committed plan, prior `dev-docs/AppKitNativeBackendPlan-ReviewSafety.md`, and merged `dev-docs/AppKitNativeBackendPlan-RemPlan-1.md`. Neither current-round peer report nor peer prompt was read.
- Concentrated plan inspection: lines 194–355, 409–491, and 531–560, covering the amended runtime contract, implementation gates, and lifetime checks.
- Read core controlling documents: `dev-docs/ApiDesignRules.md`, `SemanticUiLibraryDesignRules.md`, `PackageStructureRules.md`, `LazyNativeBackendLoadingImplementationPlan.md`, and `LifecycleCompatibilityRetirement.md`.
- Inspected core interfaces: `src/pyrolyze/api.py:28–36`; `backends/model.py`; `backends/mountable_engine.py`, particularly construction/replacement, lines 330–620, and subtree disposal; `backends/mounts.py:1–380`; `backends/pyside6/engine.py`; and `pyrolyze_native_pyside6.py`.
- Inspected runtime notification and publication paths: `runtime/context_state_lcm/subscription_binding.py`, `subscription_expr_render.py`, `completion_render.py`, `render_attempt.py:90–146`, `render_context.py:137–223` and `324–373`, `_support.py:179–216`, and `examples/run_grid_app_pyside6.py:26–57`. All paths in this bullet are beneath core `src/pyrolyze/` except the example.
- Verified primary documentation: immediate-return main-thread dispatch and application termination behavior in [PyObjC AppHelper](https://pyobjc.readthedocs.io/en/latest/api/module-PyObjCTools.AppHelper.html); synchronous, posting-thread notification delivery in [Apple Notification Centers](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/Notifications/Articles/NotificationCenters.html); [Cocoa exception boundaries](https://pyobjc.readthedocs.io/en/latest/notes/exceptions.html); and initializer keyword ordering in [PyObjC instantiation](https://pyobjc.readthedocs.io/en/latest/notes/instantiating.html).
- Commands were inspection-only: `cat`, `rg --files`, `git show`, numbered `sed` inspections, `git status --short`, and `git rev-parse HEAD`. No writes, Git mutations, installations, builds, tests, or GUI execution.
- Both HEADs matched the exact tuple at beginning and end. Final status showed two untracked reviewer-prompt files in AppKit and the excluded core `uv.lock` modification. None formed part of the reviewed object.

### Prior-finding closure table

Fresh replacement reviewer independently retraced each original Safety counterexample against the amended text.

| Prior ID | Counterexample replay and amended prohibition | Disposition |
| --- | --- | --- |
| P2-1 | Worker notification during a paused render would previously increment subscription revision before posting a flush. Lines 202–221 now require wrapping before subscription, enqueue-only worker ingress, main-thread generation validation, and delivery after the outer boundary. Retired-generation delivery is discarded. A1 lines 423–427 and A5 lines 487–490 require the paused-attempt, retirement, Grip-path, and error-recovery checks. | Closed for plan review; executable proof remains required. |
| P2-2 | Notification inside placement previously permitted recursive update C while update B retained partially reconciled children. Lines 248–258 now reject synchronous recursion before engine entry, defer asynchronous work and shutdown, suppress mutation feedback, and revalidate deferred events. A1 lines 427–431 explicitly requires the update/shutdown interleaving, no overwrite, and no disposed-node callback. | Closed for plan review; executable proof remains required. |
| P2-3 | Admitted work previously remained pending when close stopped dispatch. Lines 235–246 now require shared admission/close ordering, registered completions, dispatcher-independent close settlement, posting/apply error settlement, reference release, and inert late callbacks. A2 lines 450–454 names every original failure sequence. | Closed for plan review; executable proof remains required if queued submission is exposed. |

## 2. Invariant analysis

**Notification isolation and retirement.** Attacked synchronous delivery during subscribe, worker delivery during evaluation, and delivery after retirement. The wrapper must exist before subscription begins; runtime callbacks cannot execute on workers or inside an active outer boundary. Generation validation prevents queued records from reviving retired subscriptions. If the supported Grip path lacks a backend-local seam, A1 must stop for consultation rather than weaken shared semantics.

**Reentry and shutdown.** Attacked notification-driven update and close during attachment, replacement, and disposal. The non-reentrant rule covers all these mutations, not merely public update calls. Deferred close immediately prevents admission, waits for the active apply’s observable outcome, and then settles remaining work. A direct main-thread call cannot bypass previously admitted submissions. These attacks require violating explicit clauses to reproduce the original failures.

**Completion and cancellation.** Attacked stopped dispatch, admission racing close, posting failure, apply failure, late callbacks, and cancellation during mutation. Exactly-one terminal settlement is host-owned, not delegated to `callAfter`. Cancellation cannot interrupt native mutation or certify unapplied work. Joining another application cannot authorize terminating its loop.

**Ownership and delayed delivery.** Attacked retaining the generic engine-capturing dispatcher, weak native delegate retention, stale identity reuse, and external delegate replacement. Lines 322–337 require strongly owned connection records, weak dispatch-owner references, lifetime verification, stale-token protection, explicit disconnection, and preservation of externally owned state. Proxy collection alone cannot satisfy the native lifetime gate.

**Placement and failed application.** Attacked arranged-only removal, nested-stack position drift, replacement placement loss, and exceptions after partial construction or attachment. The plan requires physical hierarchy verification, both forms of detachment, placement capture/restoration, and backend-only constraint cleanup. It does not claim the shared engine is exception-atomic: native apply recovery must be specified in A1. Rejected or unpublished lifecycle candidates cannot be applied.

**Editing and interface shape.** Attacked redundant text writes, explicit clearing, composition interrupted by programmatic assignment, and an older deferred assignment overwriting newer input. Native-state comparison, editing-state preservation, composition deferral, and A4 supersession rules are explicit obligations. Author signatures remain provisional until A1; the draft does not freeze an option with an unstated default or substitute a generic lifecycle `close()` protocol for backend teardown.

No new concrete Safety root cause was established. Accordingly, no new architectural root enters the bounded-loop ledger.

## 3. Risks and next action

The ingress seam, native ownership graph, initializer compatibility, partial-apply recovery, and deferred-text supersession remain unproved implementation obligations. This GO must not be reused as evidence that those mechanisms already work. Deferred catalog, publishing, licensing, version-freeze, and GUI-acceptance outcomes were not treated as defects.

**Next action:** File this report and merge the independent round verdicts. If that merge permits proceeding, execute A1’s seam proof and fault sequences; stop before A2 if the required backend-local boundaries cannot be demonstrated.
