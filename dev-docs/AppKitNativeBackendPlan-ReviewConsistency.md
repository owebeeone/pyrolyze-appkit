# AppKit Native Backend Plan — Consistency-AXIS REVIEW

**Review object:** `pyrolyze-appkit` commit `5221aff1e34a6afba0766cb7ce4be750c17ad906`, `dev-docs/AppKitNativeBackendPlan.md`; design draft, reviewed 2026-10-10.
**Baseline:** AppKit `5221aff1e34a6afba0766cb7ce4be750c17ad906`; core Pyrolyze `858887b340273bca04272105263844636551b202`. Plan read using `git show HEAD:`; supporting files inspected in the corresponding checkouts.
**Date:** 2026-10-10
**Axis:** Consistency against controlling documents, actual interfaces, repository ownership, and checkpoint satisfiability. Independent, adversarial, read-only. The other axis runs in parallel; nothing here relies on it. Filed verbatim by the lane owner.

**Verdict: NO-GO** — one P2 finding blocks; one P3 finding is nonblocking. I pre-commit to GO on a revision that resolves P2-1 as specified, provided the remaining reviewed contract is unchanged.

---

## 0. Evidence base

- Verified both repository HEADs using `git rev-parse HEAD` at review start and end. Both matched the exact baseline throughout.
- Read workspace `AGENTS.md`, `AGENTS_GWZ.md`, and the designated review-loop process authority. No current-round peer report was accessed.
- Read AppKit `AGENTS.md`, `README.md`, `dev-docs/README.md`, `pyproject.toml:1–38`, and the complete controlling plan, lines 1–519.
- Read core `dev-docs/ApiDesignRules.md`, `SemanticUiLibraryDesignRules.md`, `PackageStructureRules.md`, `LazyNativeBackendLoadingImplementationPlan.md`, and `LifecycleCompatibilityRetirement.md` in full.
- Inspected core descriptor model, engine construction/update/event/disposal/placement seams, PySide6 adapter and host, `api.py:1–55`, and unified factory. Relevant engine ranges: `mountable_engine.py:88–210,295–338,375–477,594–622,900–911`.
- Inspected grouped generator, lazy resolver, runtime package admission, core build admission, package configuration, and generated-artifact inclusion. Used `rg --files` to verify test ownership.
- Consulted primary [PyObjC construction documentation](https://pyobjc.readthedocs.io/en/latest/notes/instantiating.html) and [AppHelper documentation](https://pyobjc.readthedocs.io/en/latest/api/module-PyObjCTools.AppHelper.html). Apple stack-removal documentation returned only a JavaScript requirement; its semantics were not independently verified here.
- `git status --short`: AppKit clean; core showed only the explicitly excluded `uv.lock` modification. No installs, builds, tests, edits, or Git mutations were performed.

## 1. Findings

### [P2-1] A6 requires an undefined native dependency extra

**Location:** AppKit `dev-docs/AppKitNativeBackendPlan.md:313–318,354,373,426–429,468`; context: AppKit `pyproject.toml:12–19`.

**Violated invariant:** An installation option must have a defined name and default behavior, and its acceptance matrix must distinguish realizable configurations.

**Counterexample:** A6 requires installation “with and without the optional extra,” but the draft never names that extra or states whether Cocoa is installed by default. The scaffold instead declares Cocoa as a normal dependency on Darwin; its only extras are `dev` and `test`. A default macOS installation therefore resolves Cocoa, and selecting either declared extra does not create the native-enabled/native-disabled distinction described by A6.

**Impact:** The release checkpoint has no unambiguous installation matrix. Implementers can retain default Cocoa installation or move it behind an extra while each believing they followed the draft. Missing-native-dependency evidence also becomes confused with a supported dependency-free installation.

**Required correction:** Define the dependency shape explicitly. Either retain platform-conditional default installation and replace the nonexistent-extra gate, or name a native extra and specify that default installation excludes Cocoa. State how dependency-free source checks and runtime dependency diagnostics are exercised. Version selection remains deferred.

**Closure/regression test:** Review the revised text against declared package metadata. Require A6 evidence to inspect wheel dependency markers and extras, then exercise the named installation configurations and their expected import/runtime outcomes. This draft finding closes through an explicit, internally consistent contract; backend implementation is not required now.

### [P3-1] The regression command uses core test paths from the wrong repository

**Location:** AppKit `dev-docs/AppKitNativeBackendPlan.md:482–487`.

**Violated invariant:** Verification commands must identify the repository that owns their paths.

**Counterexample:** Line 482 places all listed commands in the AppKit repository. Line 486 names `tests/test_mountable_engine_generic.py`, `tests/test_mount_point_runtime.py`, and `tests/test_generated_backend_libraries.py`. Inspection confirms these files belong to core Pyrolyze; AppKit currently owns only `tests/test_package.py`. Adding the promised `tests/appkit` does not supply those core regression files.

**Impact:** Following the documented command produces missing-path collection errors rather than the required core regression evidence.

**Required correction:** Separate AppKit and core commands, naming each owning repository and its environment prerequisites. Do not copy core tests into AppKit to make the command work.

**Closure/regression test:** Check every explicit test operand against its stated repository using a read-only file inventory; later checkpoint evidence must record separate AppKit and core results.

## 2. Invariant analysis

- **Engine reuse:** The constructor/type checks and event closure capture described by the draft match the inspected engine. Backend-local overrides and A1 stop conditions prevent an unsupported seam from being silently treated as proven.
- **Public surface and ownership:** The single author facade, explicit registration, and separate runtime helpers agree with the API and semantic-library rules. Separate package ownership is permitted by the package rules; no reverse core dependency is proposed.
- **Lifecycle:** The draft preserves the accepted runtime boundary, rejects unpublished render results, and explicitly disclaims atomic native rollback. No retired runtime activation route is prescribed.
- **Native construction and scheduling:** Primary PyObjC documentation confirms direct construction with ordered initializer keywords and main-thread dispatch through `callAfter`. The draft correctly requires separate completion evidence rather than treating dispatch as completed application.
- **Scope and acceptance:** Five native UI classes are consistently distinguished from application infrastructure and later expansion. Native skips cannot satisfy acceptance; A7 is not automatic implementation authorization.
- **Generation:** Inventory admission and bounded lazy groups are required, not claimed implemented. Source-only generation compatibility remains an A1 proof obligation rather than a demonstrated capability.

## 3. Risks and next action

Hatchling integration with core’s source/archive admission machinery still needs an explicit implementation seam: the inspected existing build wrapper is setuptools-specific and resides outside the installed core source package. Likewise, ordinary generated shards import their native framework, so PyObjC-free descriptor/source checks need proof of the curated generation route. These are unresolved implementation obligations, not additional findings against a draft that requires admission and gates grouping compatibility.

The 316-class measurement was not independently reproduced; native GUI behavior and all explicitly deferred outcomes remain unaccepted.

**Next action:** Revise the dependency contract and repository-qualified verification instructions, then obtain a focused Consistency re-verdict on the revised exact tuple.
