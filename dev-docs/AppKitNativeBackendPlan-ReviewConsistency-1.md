# AppKit Native Backend Plan — Consistency-AXIS REVIEW

**Review object:** AppKit `dev-docs/AppKitNativeBackendPlan.md` at `8125e4643d25bf58d9cb77706c51ae38cb199e57`; design draft, remediation round 1, reviewed 2026-10-10.
**Baseline:** AppKit `8125e4643d25bf58d9cb77706c51ae38cb199e57`; core Pyrolyze `858887b340273bca04272105263844636551b202`. Controlling plan and prior review/remediation read using `git show HEAD:`; supporting sources inspected in the named repositories.
**Date:** 2026-10-10
**Axis:** Consistency against controlling documents, actual interfaces, package ownership, and satisfiability of A1–A6 evidence. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: GO** — zero new findings; both inherited Consistency findings close at design-document scope. This does not accept backend implementation, packaging execution, or native GUI behavior.

---

## 0. Evidence base

- Verified both HEADs with `git rev-parse HEAD` at start and end. Each matched the exact baseline; neither moved.
- Read workspace `AGENTS.md`, `AGENTS_GWZ.md`, and the designated review-loop skill. No current-round peer report or prompt was read.
- Read AppKit `AGENTS.md`, `README.md`, `dev-docs/README.md`, and `pyproject.toml` completely.
- Read committed `dev-docs/AppKitNativeBackendPlan.md:1–609`, prior `AppKitNativeBackendPlan-ReviewConsistency.md`, and merged `AppKitNativeBackendPlan-RemPlan-1.md`.
- Read core `dev-docs/ApiDesignRules.md`, `SemanticUiLibraryDesignRules.md`, `PackageStructureRules.md`, `LazyNativeBackendLoadingImplementationPlan.md`, `LifecycleCompatibilityRetirement.md`, and developer-documentation precedence instructions.
- Inspected core `src/pyrolyze/backends/model.py`; `mountable_engine.py:1–230,290–340,375–480`; `pyside6/engine.py:1–170`; native PySide6 host; `api.py:1–60`; and unified factory.
- Inspected `runtime/slot_call_semantics.py:1–230`, `runtime/context_state_lcm/subscription_binding.py:1–162`, and `context_base.py:95–155`.
- Inspected grouped generator `pyrolyze_tools/generate_grouped_native_library.py:1–180`, lazy resolver `src/pyrolyze/backends/lazy_library.py:1–180`, runtime generated-package admission, and `pyrolyze_build_backend.py:1–180`.
- Read primary PyObjC construction and AppHelper documentation. Used `rg` inventories to verify all three named core regression test operands.
- `git status --short` showed two untracked AppKit review prompts and the excluded core `uv.lock` modification. These were not treated as reviewed content. No writes, builds, installs, tests, or Git mutations were performed. Unsuccessful exploratory searches were followed by searches locating the actual runtime package paths.

### Prior-finding closure

This fresh same-axis reviewer independently replayed each original counterexample by inspection, as required for a draft-only review.

| Prior finding | Original counterexample replay | Revised evidence | Disposition |
| --- | --- | --- | --- |
| Consistency P2-1 | A default Darwin install resolves Cocoa; neither declared development extra creates a native-enabled/native-disabled distinction. | Plan `366–374,505–510` now agrees with metadata: default Darwin dependency, no native extra, normal platform installs, and deliberately incomplete dependency-diagnostic environments. | Closed at plan scope. A6 execution remains required. |
| Consistency P3-1 | Running core test operands from AppKit cannot find the owning files. | Plan `562–578` explicitly separates repository/environment ownership. Read-only inventory confirms all three operands exist in core. AppKit tests remain explicitly future commands. | Closed at plan scope. No tests executed. |

## 2. Invariant analysis

- **Notification isolation:** The attack that a main-thread flush poster alone suffices fails against the amended contract. Core `subscription_binding.py:51–72` increments revision and invalidates inside the subscription callback. Plan `202–223` explicitly intercepts before that callback, including subscribe-time delivery, and requires generation/live-connection validation. `ExternalStoreRef.subscribe` supplies a callable wrapping seam; actual Grip integration remains an A1 proof, with consultation required if backend-local integration fails.
- **Non-reentrant mutation:** Recursive update or close during placement cannot be interpreted as authorized immediate engine entry. Plan `252–262` rejects synchronous recursion, defers asynchronous work and shutdown, closes admission immediately, and revalidates deferred event connections. A1 `423–432` requires the corresponding placement/update/shutdown counterexample.
- **Admission versus closure:** An admitted item whose dispatcher never runs is explicitly settled by close, not left dependent on another run-loop callback. Plan `239–250` supplies shared admission/close synchronization, registration before posting, terminal-state checks, and exactly-once settlement. A2 `450–454` requires undispatched closure, races, posting/apply failures, and late dispatch evidence.
- **Engine feasibility:** The described type resolution and constructor invocation match `mountable_engine.py:295–338`; existing event dispatch captures engine and mountable as stated. Local subclass/hook proofs are required rather than assumed. PyObjC documents direct construction and ordered initializer keywords, consistent with the A1 obligation. [PyObjC construction](https://pyobjc.readthedocs.io/en/latest/notes/instantiating.html).
- **Dispatch versus completion:** The plan does not mistake posting for successful application. AppHelper documents immediate return from main-thread dispatch; the draft independently requires completion and closure handling. Its prohibition on terminating somebody else’s application also matters because `stopEventLoop` can terminate `NSApplication`. [AppHelper documentation](https://pyobjc.readthedocs.io/en/latest/api/module-PyObjCTools.AppHelper.html).
- **Ownership and public shape:** One author facade, explicit metadata, and separate runtime helpers agree with the controlling API rules. Core has no proposed reverse dependency. Window closure is paired with backend resource disposal, without reviving a generic lifecycle protocol. Optional queued submission is distinguished from mandatory notification ingress.
- **Evidence progression:** A1 proves compatibility before expansion; A2–A4 progressively extend one canonical fixture; A5 requires accepted-runtime integration; A6 requires packaged behavior. Native skips cannot satisfy acceptance. Five UI classes, supporting infrastructure, and optional A7 expansion remain distinct.

## 3. Risks and next action

Hatchling integration with existing build admission remains unproved: core’s current build wrapper delegates to setuptools and its offline tooling is outside the installed runtime package. Framework-free descriptor/source checks also need a demonstrated curated generation route. The draft requires these results rather than claiming the existing scaffold already provides them.

The 316-class inventory, notification bridge, composition behavior, native lifetimes, and GUI interactions were not executed or independently reproduced. No new architectural root cause was established for the bounded-loop ledger.

**Next action:** Proceed to the bounded A1 compatibility/seam proof, retaining its stop-for-consultation conditions and recording unresolved packaging obligations. This GO accepts the amended design only.
