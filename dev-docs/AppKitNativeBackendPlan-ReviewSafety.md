# AppKit Native Backend Plan — Safety-AXIS REVIEW

**Review object:** `pyrolyze-appkit` `dev-docs/AppKitNativeBackendPlan.md` at `5221aff1e34a6afba0766cb7ce4be750c17ad906`; design draft, not implementation acceptance; 2026-10-10.
**Baseline:** `pyrolyze-appkit`: `5221aff1e34a6afba0766cb7ce4be750c17ad906`; core `pyrolyze`: `858887b340273bca04272105263844636551b202`. Controlling documents read using `git show HEAD:`; numbered source inspections checked against relevant working-tree diffs.
**Date:** 2026-10-10
**Axis:** Safety: attack thread isolation, reentry, ownership, publication, placement, editing, recovery, and shutdown. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO** — three P2 findings block. I pre-commit to GO on a revision that resolves P2-1, P2-2, and P2-3 as specified. This concerns the draft contract, not an assertion that an implemented backend has failed.

---

## 0. Evidence base
- Read workspace `AGENTS.md`, `AGENTS_GWZ.md`, and the designated `review-loop/SKILL.md` process authority.
- Read AppKit `AGENTS.md`, `README.md`, `dev-docs/README.md`, and the complete controlling draft, lines 1–519. Concentrated attacks covered lines 196–309, A1–A5, and verification gates.
- Read core `dev-docs/ApiDesignRules.md`, `SemanticUiLibraryDesignRules.md`, `PackageStructureRules.md`, `LazyNativeBackendLoadingImplementationPlan.md`, and `LifecycleCompatibilityRetirement.md`.
- Read core `src/pyrolyze/api.py` (`UIElement`), `backends/model.py`, `backends/mounts.py`, `backends/mountable_engine.py`, `backends/pyside6/engine.py`, and `pyrolyze_native_pyside6.py`. Key mount-engine ranges: 130–260, 295–475, 539–620, and 900–909.
- Read core runtime `context_state_lcm/render_context.py`: 137–223 and 324–373; `subscription_binding.py`: 40–98; `subscription_expr_render.py`: 34–76; `_support.py`: 170–218; `completion_render.py`: 1–103; `render_attempt.py`: 90–146. Read `examples/run_grid_app_pyside6.py`, lines 26–57, for the existing flush/publication integration.
- Verified primary [PyObjC AppHelper documentation](https://pyobjc.readthedocs.io/en/latest/api/module-PyObjCTools.AppHelper.html), [Cocoa exception guidance](https://pyobjc.readthedocs.io/en/latest/notes/exceptions.html), and [Apple notification delivery semantics](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/Notifications/Articles/NotificationCenters.html). Modern Apple editing-delegate content could not be retrieved; no finding relies on its unavailable contents.
- Inspection only: `git show`, `git rev-parse HEAD`, `git status --short`, targeted `git diff`, `rg`, `sed`, and `nl`. No writes, installs, builds, tests, or GUI execution.
- Both HEADs matched the exact tuple at start and end. Core retained the excluded `uv.lock` modification. AppKit began clean and ended with two untracked reviewer-prompt files; neither was read or created by this reviewer. The committed object did not move.

## 1. Findings
### [P2-1] Background notification handoff is absent from the thread-isolation contract
**Location:** AppKit `dev-docs/AppKitNativeBackendPlan.md:198–212`, `361–365`, and `466`. Core evidence: `src/pyrolyze/runtime/context_state_lcm/subscription_binding.py:51–69`, `subscription_expr_render.py:62–75`, and `render_context.py:324–373`.

**Violated invariant:** Background producers must not mutate the render graph, subscription revision state, or invalidation scheduler concurrently with main-thread lifecycle work. Posting only reconciliation, or only the eventual flush, is too late.

**State sequence:** A main-thread render owns an active lifecycle attempt. A worker invokes an external-store subscription notification. The existing `notify()` immediately increments `resource.revision` and calls `mark_slot_call_refresh_only()`. Expression delivery then marks call-site contexts and queues invalidation before `_flush_poster` is called. Installing `AppHelper.callAfter` only as the flush poster still permits these earlier runtime mutations on the worker. Omitting the poster can instead leave the invalidation pending indefinitely. The draft defines neither notification ingress nor an explicit restriction rejecting worker-delivered subscriptions.

**Impact:** The stated main-thread evaluation rule does not establish thread isolation. A background subscription/Grip notification can interleave with selection, publication, or retirement despite every native mutation occurring on main.

**Required correction:** Make notification ingress mandatory and separate from optional off-thread element submission. Marshal delivery before the existing runtime notification callback executes, or explicitly restrict supported sources to main-thread notification delivery with an actionable failure policy. Define main-thread ownership of context construction, subscription selection/retirement, invalidation, transaction begin/completion, and host publication. Do not imply that `set_flush_poster` alone provides this isolation.

**Closure test:** Specify an A1/A5 narrow regression delivering a worker notification while a main-thread attempt is paused, and another after subscription retirement. Assert no runtime mutation before main-thread ingress, subsequent accepted publication, and stale-delivery rejection. Include the supported Grip adapter path, or explicitly document its unsupported delivery mode.

### [P2-2] Main-thread confinement leaves recursive native reconciliation legal
**Location:** AppKit `dev-docs/AppKitNativeBackendPlan.md:207–225` and `271–297`. Core evidence: `src/pyrolyze/backends/mountable_engine.py:194–209`, `415–475`, and `539–592`.

**Violated invariant:** A host must not recursively apply a second native update while its first update holds partially reconciled nodes, child pools, or placement state.

**State sequence:** Outer update B begins reconciling children, retaining a local child pool while the parent's recorded child list still represents A. A native attachment/editing operation delivers a synchronous notification to a live bridge. Its application callback requests synchronous reconciliation C on the same host. C consumes the old recorded state and updates or disposes nodes also held by B. B resumes and installs its own child list and properties, overwriting C or referring to nodes C disposed. All operations are on main, and no exception is necessary. Synchronous notification delivery is documented by [Apple](https://developer.apple.com/library/archive/documentation/Cocoa/Conceptual/Notifications/Articles/NotificationCenters.html).

**Impact:** Native hierarchy, logical mount state, and latest callback selection can disagree. Exception containment and weak connection tokens do not serialize live, legitimate reentry.

**Required correction:** Define a backend-local non-reentrant apply boundary covering mount, update, replacement, disposal, and shutdown. Specify whether recursive submissions are rejected or deferred, and how mutation-generated notifications are suppressed or deferred without losing genuine user events. Revalidate connection tokens before deferred delivery; preserve ordering and the accepted lifecycle boundary.

**Closure test:** Specify a narrow fault regression that delivers a live notification inside a native placement operation and requests another update and shutdown. Assert no recursive engine entry, deterministic terminal outcomes, no overwrite of a later accepted update, and no callback into disposed nodes.

### [P2-3] Closed-host rejection does not settle work whose dispatcher never runs
**Location:** AppKit `dev-docs/AppKitNativeBackendPlan.md:202–219` and `378–381`.

**Violated invariant:** Every accepted queued submission must reach exactly one terminal completion even when shutdown prevents its dispatch callback from executing.

**State sequence:** A worker submits B and receives its completion carrier. B is posted to main but has not executed. The host closes and its owned event loop stops before B's callback runs. The clause governing work “reaching a closed host” never executes. B therefore has neither a mounted result nor the promised closed-host error. A submission racing shutdown has the same gap unless admission and closure share a defined boundary. `callAfter` returns immediately; it supplies dispatch, not completion settlement. [PyObjC AppHelper](https://pyobjc.readthedocs.io/en/latest/api/module-PyObjCTools.AppHelper.html).

**Impact:** Waiters can remain blocked indefinitely and queued element/callback references can survive teardown. Checking closed state only inside dispatched work is insufficient.

**Required correction:** If off-thread submission remains available, require atomic admission-versus-close ordering, host tracking of pending completions, and shutdown settlement independent of future run-loop execution. Specify dispatch-posting failure and apply-exception completion, plus cancellation/no-op behavior for late callbacks. Removing the optional entry also closes this finding if its exclusion is explicit.

**Closure test:** Specify regressions for accepted-but-undispatched work followed by shutdown with no further dispatcher execution, submission racing closure, posting failure, and apply failure. Assert exactly one terminal result per accepted submission and no native operation from late callbacks.

## 2. Invariant analysis
### Main Thread And Event Loop Contract
The placement of native construction, reads, attachment, disposal, event delivery, and reactive evaluation on main is sound as a destination rule. It is not yet a complete thread-isolation contract: P2-1 leaves background subscription/Grip ingress undefined, and P2-2 leaves same-thread reentry undefined. This review does not assume Grip itself is thread-safe or inspect another repository.

Lifecycle transactions must remain owned and completed on the runtime's designated thread; moving a prepared element batch does not move or authorize an active transaction. The draft correctly preserves accepted render-to-host publication and disclaims whole-runtime thread safety. It should explicitly connect those restrictions to notification ingress.

The immutable-handoff limitation is accurately disclosed: `UIElement` has mutable property dictionaries and potentially mutable values. Prohibiting mutation after handoff is a legitimate initial caller obligation, not a deep-copy guarantee. It does not protect scheduler state, callback captures, or independently changing resources.

Submission order is expressly required, but A1 must define admission order across concurrent producers and main-thread direct calls. Shutdown and error completion remain incomplete under P2-3. Callback error containment is correctly required; the same terminal-result discipline must cover queued apply and notification-flush failures.

Other attacks failed at the draft-contract level: ownership requires strong bridge records, weak dispatch owners, stale-token protection, explicit disconnection, and preservation of external delegate state. Placement requires both arranged and visible detachment, retained ordering, nested-stack coverage, and backend-only constraint ownership. Editing requires native-value comparison, preserved composition, explicit clearing, and A4 resolution of deferred-assignment supersession.

Failed native application is not falsely advertised as atomic. A1 explicitly owes recovery/rebuild behavior; A5 prohibits applying rejected render results. Shared replacement and partial-construction paths warrant fault injection, but the draft's explicit disposal and recovery obligations prevent treating those unimplemented proofs as additional findings.

## 3. Risks and next action
Constructor admission, delegate retention, native lifetime observation, composition ordering, and partial-apply cleanup remain A1–A5 proof obligations, not demonstrated runtime guarantees. Deferred catalog, publishing, version, licensing, and GUI-acceptance decisions were not findings.

**Next action:** Amend the draft with mandatory notification ingress, a non-reentrant host mutation boundary, and terminal queue settlement; add their closure sequences to the appropriate checkpoints, then obtain the focused Safety re-verdict before relying on this plan for thread isolation.
