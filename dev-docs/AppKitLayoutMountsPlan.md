# AppKit Layout Mounts Family Plan

**Status:** draft plan, not reviewed. It plans the implementation of the
accepted [layout mounts design](AppKitLayoutMountsDesign.md) and does not
itself authorize implementation. It sits under the
[backend plan](AppKitNativeBackendPlan.md) as the family plan the design's
[checkpoint](AppKitLayoutMountsDesign-Checkpoint.md) names as the next gate.

**Requested by:** the project owner, 2026-12-10, continuing from the accepted
design ("Commit and continue").

## Scope

Deliverables:

- the `views` stack parameters of `row` and `column`: `stretch`, `hugging`,
  `compression`, `spacing_after`, `visibility`;
- the four size props on every AppKit view kind;
- `pyrolyze_appkit.layout` with `LayoutPriority` and `VisibilityPriority`;
- catalog and generated library updates that publish them;
- the tests listed in the design's [Testing](AppKitLayoutMountsDesign.md#testing)
  section, plus the tests this plan adds for the carried findings.

Components that may change: `pyrolyze-appkit` only (source, tests, generated
library, dev-docs). The one core change, the `doc` field on `UiPropSpec` and
`MountParamSpec`, was made and released separately as `pyrolyze` 0.1.3 on the
owner's instruction (2026-12-10); this family uses it and requires
`pyrolyze>=0.1.3`.

Reference only: core `pyrolyze`, at `2fc0425` or a later revision that keeps
the call paths the design relies on; `pyrolyze-qt6`, `pyrolyze-tk`,
`pyrolyze-dearpygui`. No core change is planned. If a step finds that one is
needed, it stops and reports, as the backend plan requires for shared runtime
changes.

Out of scope, as in the design: `split`, `grid`, size props on the root and on
plain `view` children, a shared layout vocabulary, and every item in the
design's [Findings](AppKitLayoutMountsDesign.md#findings-outside-this-design).

## Where This Family Fits

The design overrides engine seams that the backend plan's A1 seam map governs,
and it extends A3's retained stack placement. So:

- **Phase L0** changes documents only. It can start now.
- **Phase L1** is framework-free or generation-only. It can start now and does
  not depend on A1 acceptance.
- **Phase L2** adds the engine overrides. Its steps can be developed once L1
  lands, but none is accepted until the A1 seam-map review has covered the two
  new override points that L0 records.
- **Phase L3** is the family's acceptance. It does not claim A3 acceptance. If
  A3 is still open, L3's placement tests are added to A3's evidence, not
  counted as A3 acceptance.

The engine today lives in `src/pyrolyze_appkit/native_host.py` (`_AppKitEngine`).
The design puts the stack value logic in a new `src/pyrolyze_appkit/placement.py`.
This plan keeps `placement.py` free of AppKit imports: it works only through
the native objects passed to it (anchors, constraint objects, `setActive_`),
so its pure parts are testable without a native toolkit. That is a plan
choice, not a design requirement.

## Phases And Steps

LOC figures are aspirational budgets, source and tests together.

### Phase L0: Carried Corrections And Seam Map

Milestone: the design and the seam map say what L2 will build.

| Step | Goal | Files | Budget |
| --- | --- | --- | --- |
| L0.1 | Fold the two carried P3s into the design text. Remount marks become a per-node set (add on entry, discard in `finally`, and after the return record an original only for values step 3 skipped). The hugging-above-490 sentence states the `GravityAreas` behavior: a hugging of about 251 or more on one weighted child stops all its weighted siblings from growing. Add the Native Facts row and the evidence to Findings 1. | `dev-docs/AppKitLayoutMountsDesign.md`, its checkpoint | 60 |
| L0.2 | Add `_resolve_child_mount` (validation) and `direct_remount_node` (Direct remount deferral) to the seam map, beside `_apply_child_mount_states`, marked as pending the seam-map review. | `dev-docs/AppKitA1ContractChecks.md` | 30 |

L0.1 changes an accepted design. The change is the correction the reviewers
asked for, so it needs only a focused re-check of those two findings, not a
new review round. L0.1 and L0.2 are independent.

### Phase L1: Foundations

Milestone: values can be named, validated and published without AppKit.

| Step | Goal | Files | Budget |
| --- | --- | --- | --- |
| L1.1 | `pyrolyze_appkit.layout`: the two constant classes. Framework-free test that the module imports without AppKit. The native check of the values against AppKit is in L3.1. | `src/pyrolyze_appkit/layout.py`, a test | 80 |
| L1.2 | Pure validation in `placement.py`: one function for a `views` parameter mapping (ranges, `bool` rejected, `stretch=0` accepted, finite numbers, message with the child kind), and one for a merged size-prop set (negative, non-finite, min greater than max per axis). Framework-free tests for every bound, `True`/`False` on all five parameters, the `label` and `text` messages, and the sparse `min_width` case. | `src/pyrolyze_appkit/placement.py`, a test | 250 |
| L1.3 | Catalog and generation: five `MountParamSpec` entries on the `views` mount point of `row` and `column`; four size `UiPropSpec` entries on every kind, with no setter; `MountParamSpec` added to the generator's closed vocabulary and imports; regenerate the library. Tests: generated-library signatures show the size props; core's selector check rejects an unknown `views` parameter. | `_proof_manifest.py`, `_curated_generation.py`, `_generated/`, tests | 200 |

The three steps share no files and can run in parallel. L1.2 does not import
the catalog; it takes plain mappings.

### Phase L2: Engine Wiring

Milestone: both runtime modes apply, update, restore and clean up every value.

| Step | Goal | Needs | Budget |
| --- | --- | --- | --- |
| L2.1 | Validation seam: override `_resolve_child_mount` to call core and then L1.2's validator for the `views` mount point of a stack. Native tests through each resolution path: Transactional full reconcile, Transactional incremental reconcile, Direct create, Direct selector change. The failure outcomes match the design's mode table: Transactional clears the tree; Direct retires the root, with the stack arrangement unchanged. | L1.2, L1.3 | 250 |
| L2.2 | Stack records and apply steps 1 to 4 in `_apply_child_mount_states`: the early return skips placement only; departures drop records; arrivals record hugging and compression originals and write effective values; removal of a parameter restores; spacing and visibility re-asserted after any placement change. `dispose` and `dispose_all` drop stack records. Native tests: each parameter applied, changed, set to `None`, child removed; the `[A, B, C]` to `[B, C, A]` reorder and back. | L1.3 | 450 |
| L2.3 | Size props: `_SizeLayout` records, `_apply_mount_props` and `_apply_changed_props` merge and validate before any prop changes, constraints created lazily while arranged, `dispose` deactivates them. Exposes one function that L2.2's apply calls for step 6. Native tests: constraints while arranged, updated, dropped on `None` and removal; no constraint on the window root or a plain `view` child, whose frame still follows a resize. | L1.2, L1.3 | 350 |
| L2.4 | Stretch: weight constraints at priority 490 rebuilt as a set, hugging 1 for weighted children without an explicit `hugging`, `pyrolyze.stack.stretch` identifiers. Native frame tests in a row and a column: 1:1 and 1:2, reweight, add and remove a weighted child, remove the anchor c1, `stretch` to 0, reorder. | L2.2 | 350 |
| L2.5 | Direct remount: override `direct_remount_node` with the per-node mark set from L0.1, deferring hugging and compression arrival until after `on_mount`. Native tests in both modes: `on_mount` setting hugging 500 on a weighted child; `on_mount` setting the value the backend applies (1, and 750 with `hugging=750`); Direct only: a weighted container and its child remounted in one render, each with its own `on_mount` hugging. Each removal of the parameter restores the `on_mount` value. | L2.2, L0.1 | 300 |

L2.2 and L2.3 can run in parallel: L2.3 owns `_SizeLayout`, the prop overrides
and its helper; L2.2 owns `_StackLayout` and `_apply_child_mount_states`.
Whichever lands second adds the one-line step-6 call and its test. L2.4 and
L2.5 both build on L2.2 and touch different methods, so they can run in
parallel after it.

### Phase L3: Family Acceptance

Milestone: the design's open questions are settled by native evidence, and the
family passes review.

| Step | Goal | Needs | Budget |
| --- | --- | --- | --- |
| L3.0 | Author documentation: set `doc` on the four size props and the five stack parameters; AppKit's generator emits method docstrings from them (group modules and `facade.pyi`); regenerate; require `pyrolyze>=0.1.3`. First confirm the compiler and generated-package admission accept a docstring in a generated `@pyrolyze` classmethod; if not, emit docstrings in `facade.pyi` only. | pyrolyze 0.1.3 | 150 |
| L3.1 | Native tests for the open questions and the carried P3: compression resistance beats the 490 weights under squeeze; the 300-point containment row in a row and a column; restoring `MustHold` re-attaches a child detached with `detachesHiddenViews` on; a value is written only when the live value differs; the three-label `GravityAreas` case with one weighted child at hugging 249, 250, 490 and 491, with stack spacing 0; the `layout` constants against live AppKit. | L2.4, L2.5 | 300 |
| L3.2 | Leak and teardown checks: no `pyrolyze.`-identified constraint stays active, and no record remains, after child removal, replacement, disposal of a stack with its children, and host teardown, in both modes. | L2.3, L2.4 | 200 |
| L3.3 | The file compare layout from the design's Author View as the canonical compiled fixture: equal editors and a fixed 46-point gutter, retained across rerenders and a resize. | L2.4 | 150 |
| L3.4 | Record the results: the A1 seam map's two new rows lose "pending" if the seam-map review accepted them; the design's Open Questions are answered or kept open with evidence; a family checkpoint (`AppKitLayoutMountsPlan-Checkpoint.md`) with revision, environment, commands and results. | L3.1 to L3.3 | 80 |

L3.1, L3.2 and L3.3 are independent of each other.

## Review Gates

- **This plan:** reviewed before L2 starts, if the owner wants a plan review.
  L0 and L1 do not depend on it.
- **L0.1:** a focused re-check of the two carried findings.
- **Family acceptance after L3:** a dual review. The family adds engine
  override points and a user-facing surface (mount parameters, size props,
  named constants), so the Consistency reviewer's prompt includes the Surface
  section: read the generated signatures and docstrings cold, then the design.
  Native results and source-only results are reported separately, as the
  backend plan requires; skipped native tests do not count.

## Commands

From this repository, with core Pyrolyze beside it, as in the A1 record:

```sh
PYTHONPATH=src:../pyrolyze .venv/bin/python -m pytest -q
```

Regeneration uses the checkout-provided core tools, as recorded in the A1
contract checks. Core's own regression selection from the backend plan is run
separately and reported separately.

## Risks

- **Core call paths move.** The validation seam relies on every resolution
  path calling `_resolve_child_mount`. L2.1's per-path tests are the guard; a
  failure there stops the family rather than adding a second validation point.
- **Native facts change with macOS or PyObjC.** The facts were probed on macOS
  26.6.2 with PyObjC 12.2.2. L3.1 records the environment, and a different
  result reopens the design question it answers.
- **The 490 priority under squeeze.** If compression resistance does not win in
  L3.1, the stretch priority returns to the design as an open decision; it is
  not tuned inside an implementation step.

## Progress

**2026-12-10: L0 and L1 implemented, not committed, not reviewed.** Each step
had its own implementer and a separate read-only checker that tried to break
it. All five checks passed with minor findings only, which the lane owner
fixed. Suite from this repository: 202 passed (78 before L1), no skips. Core
`pyrolyze` is unchanged.

| Step | Result |
| --- | --- |
| L0.1 | Both carried P3s folded into the design. A fresh probe corrected the checkpoint's numbers: under `GravityAreas` the cutoff is a hugging of 250, not about 251; the widths depend on the labels (47/46/47 for the probe's labels, not 32/32/32). The focused re-check of the two findings is still pending. |
| L0.2 | The A1 contract checks gain a "Planned Seams (Not Proved)" table, pending the seam-map review. |
| L1.1 | `pyrolyze_appkit.layout` with framework-free tests. |
| L1.2 | `pyrolyze_appkit.placement` validation with framework-free tests, including an int too large for a float, which raises `ValueError`. |
| L1.3 | The catalog carries the five `views` parameters on `row` and `column` and the four size props on every kind; the library is regenerated. `tests/fixtures/native_form.py` gained the size props too, because a test requires its signatures to match the catalog. |

Corrections made to the design along the way:

- `dispose` and `dispose_all` are the AppKit engine's own methods, not core
  seams. The design's seam table and status sentence now say so.
- The stretch text bounds the `GravityAreas` hugging behavior to 250 to 490;
  above 490 the explicit child keeps its natural size under either
  distribution.

Open points found during L1:

- **Size-prop docstrings.** The design's Catalog section says the size props'
  docstrings say they take effect inside a `row` or `column`. `UiPropSpec`
  has no docstring field and the generator emits no docstrings, so the
  generated surface cannot say it. Only a source comment records it.
  **Decided 2026-12-10:** the owner chose a core field. `pyrolyze` 0.1.3 adds
  `doc` to `UiPropSpec` and `MountParamSpec`; L3.0 uses it.
- **PyObjC version.** This checkout's `.venv` has PyObjC 13.1; the design's
  earlier native facts were probed with 12.2.2. The new `GravityAreas` row is
  tagged 13.1. L3.1 records the environment for every native result.

**2026-12-10: L2 implemented, not reviewed.** The steps ran one after another,
because all of them change `_AppKitEngine`. After each step a separate
read-only checker tried to break it in both modes and re-ran the suite. Suite:
291 passed, no skips (202 after L1). The stub-Cocoa Direct test is unchanged
and green. Core `pyrolyze` is unchanged, and `placement.py` and `layout.py`
still import no AppKit.

| Step | Result |
| --- | --- |
| L2.1 | `_resolve_child_mount` override; the tests record which core method raised on each of the four paths. Check: pass. |
| L2.2 | Stack records and apply steps 1 to 4 in `placement.py`, called from `_apply_stack_values`. Values are written only when the live value differs beyond a relative 1e-6, because AppKit stores priorities as 32-bit floats. Check: pass. |
| L2.3 | Size props: merged validation before any prop changes, lazy constraints while arranged, step 6, disposal. Check: pass. |
| L2.4 | Weight constraints at 490, rebuilt as a set; frame tests in rows and columns, and row containment. Check: pass. |
| L2.5 | `direct_remount_node` with a per-node mark set. The first check failed it: the nested-remount test gave no node an `on_mount`, so it could not catch a cleared outer mark. After one fix round the container and child each set their own hugging, and the second check passed. |

The L0.1 re-check returned GO
([report](AppKitLayoutMountsDesign-ReviewRecheck-L0.md)). Its three P3 text
findings, and the L2.1 finding that Direct create-time resolution gets no
selectors under `with mount(...)`, are corrected in the design and in this
plan.

Coverage gaps the checkers found, for L3.2 (behavior is correct; no test
fails if the code is removed):

- step 6's deactivation of size constraints on views that step 1 removed
  (every removed view is also disposed, which deactivates them anyway);
- `dispose` deactivating a stack's weight constraints (by then AppKit has
  already deactivated them, because the children left first);
- the effective hugging of 1 for `stretch > 0` with `hugging` unset, outside
  the stretch frame tests;
- after a failed `dispose`, `dispose_all` drops that view's size record but
  its constraints can stay active; the design asks only that records are
  cleared;
- a weighted child disposed outside an apply leaves its stack record marked
  dirty, with no active constraint, until the stack's next apply.

Observed outside scope, not confirmed: in Direct Mode, the nested remount ran
the inner label's `on_mount` on three native objects in one run. That is core
behavior; it may be worth a separate look.

**2026-12-10: L3.0 to L3.3 implemented, L3.4 recorded.** The results,
environment, findings and next gate are in the
[family checkpoint](AppKitLayoutMountsPlan-Checkpoint.md). Suite: 345 passed,
1 strict xfail for a core docstring gap. The design's Open Questions are
answered there and in the design.

**2026-12-10: family acceptance review, round 1, and remediation 1.** The
dual review of `b48ee05` returned Consistency NO-GO (one P2) and Safety GO,
and the Safety review's seam-map section proved the A1 Planned Seams rows.
[Remediation plan 1](AppKitLayoutMountsPlan-RemPlan-1.md) documents the P2
limitation (owner decision), corrects the generated documentation, adds
native tests for the single-weight patterns and for removal after late
arrival, and updates the documents. The engine code does not change. Suite:
349 passed, 1 strict xfail. The checkpoint records the native and source-only
split and the re-verdict state.

**2026-12-10: family accepted.** Both re-verdicts of remediation 1 reported GO
([Consistency](AppKitLayoutMountsPlan-ReviewConsistency-1.md),
[Safety](AppKitLayoutMountsPlan-ReviewSafety-1.md)). The acceptance statement
and follow-ups are in the [family checkpoint](AppKitLayoutMountsPlan-Checkpoint.md).
