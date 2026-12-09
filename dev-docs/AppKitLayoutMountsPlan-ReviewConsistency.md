# AppKit Layout Mounts Family: Consistency Review (with Surface section), round 1

> Filed verbatim by the lane owner, except that absolute local paths are replaced by `<scratch>` (the lane owner's scratch directory) and `<workspace>` (the workspace root), as the repository forbids committed absolute paths (Safety re-verdict N-P3-1).

**Reviewer axis:** Consistency, with the required Surface section
**Verdict:** **NO-GO**. One P2 is open (P2-1). I pre-commit to GO on a revision that resolves P2-1 as specified.
**Findings:** 1 P2, 6 P3. The P3s do not block.

## Tuple

| Item | Start | End |
| --- | --- | --- |
| `pyrolyze-appkit` `b48ee05` | `b48ee05876a0dd051d7b8384bf7b616da6c686e2` | same |
| `pyrolyze` `988395f` | `988395f57ed45c7f2a412b64e85b0b92a693f352` | same |
| Snapshot vs commit | `placement.py`, `native_host.py` and `AppKitLayoutMountsDesign.md` in the snapshot are byte-identical to `git show b48ee05:` | same |

The tuple did not move. I did not read the live `pyrolyze-appkit` working tree. Probes are under `<scratch>/l3review/probes-consistency/`. Probes ran on the workspace venv: macOS 26.6.2 arm64, Python 3.12, PyObjC 13.1. Their PYTHONPATH was `src:../pyrolyze/src:../pyrolyze`, set from the snapshot directory.

## Suite result

Full suite, run on the snapshot with the mandated command: **345 passed, 1 xfailed, 0 skipped** (55 s). This matches the checkpoint. The xfail is `test_generated_method_docstring_is_visible_through_inspect`, which is strict.

Native and source-only results are reported separately below. I classified tests by marker, using the probe `split_plugin.py`. A test counts as native if it carries a `skipif` whose reason names darwin or native AppKit.

- **Native (marker-carrying): 175 collected, 175 passed, 0 skipped.** Files: `test_layout_mounts_*` (142), `test_native_proof` (18), `test_native_host` (7), `test_native_store_publication` (4), `test_direct_mode_appkit` (2, one of them the stub-Cocoa test), `test_grip_appkit_demo` (2).
- **Source-only (unmarked): 171 collected, 170 passed, 1 xfailed, 0 skipped.** Files: `test_placement_validation` (108), `test_generated_appkit_library` (19), `test_contracts` (12), `test_layout_constants` (9), `test_notification_ingress` (9), `test_proof_manifest` (8), `test_appkit_lifecycle_catalog` (4), `test_package` (2).

No native test was skipped, so no skip is counted toward acceptance.

## Surface section (read cold first)

**What I read, in order:** `_generated/facade.pyi`, then `generated_library.py`, `layout.py` and the generated docstrings. For comparison I then read `pyrolyze-qt6` `_generated/facade.py`, which has the same `mounts` class shape, and `box_layout.py`, which shows Qt's `stretch` mount value. Only after that did I read the design.

**Where things sit.**
- Per-child parameters go through `mount(AK.mounts.views(...))`, the same selector pattern Qt uses (`QT.mounts.widget(stretch=...)`). A user would look there.
- The size props are ordinary keyword props on every kind, which is where a user would expect them.
- The named priorities live in `pyrolyze_appkit.layout`. Nothing in the generated API names that module (see P3-2).

**One-line summaries read cold.**
- `hugging`, `compression` and `visibility` are clear and state their ranges.
- `stretch` does not say it must be an integer. It also does not say it silently lowers hugging to 1 (see P3-3).
- `spacing_after` does not say it must be 0 or more.
- The size props say "None removes the constraint" but do not say what leaving them out does (see P3-1).
- `row` and `column` have no documentation for `spacing` or `frame`. Those props predate the family and are outside this object.

**Lifecycle pairs.**
- Stretch and the other stack parameters can be removed either by leaving them out or by passing `None`; both restore the original value.
- Size props are removed only by an explicit `None`. Leaving them out keeps them (P3-1). The pair exists, but its two halves use different idioms and only one is documented.

**Defaults.**
- Stack parameters default to `None`, meaning "unmanaged". The docs imply this rather than state it.
- The size props' default (no constraint, shown as `MISSING` in the signature) is not stated.

**First-day walkthrough.** Probes `walkthrough.py`, `single_stretch.py`, `single_stretch_fill.py` and `omission.py`. The task was a two-column row with one stretching child and a fixed-width gutter, then removing the stretch and the size limit.

1. Writing it from `facade.pyi` alone required three guesses:
   - what `AK` refers to;
   - where `LayoutPriority` lives;
   - whether `stretch=1` alone makes that child take the free space.
2. **Result with `text` columns** (`AK.text` main with `stretch=1`, an `AK.view(min_width=46, max_width=46)` gutter, an unweighted `AK.text` side), 600-point row:
   - Fresh mount: widths `[554.0, 46.0, 0.0]`. The side column vanishes.
   - After a branch switch recreated the natives, the same layout gave `[0.0, 46.0, 554.0]`, with hugging still `[1.0, 250, 250]`. The weighted column vanished instead.
   - See P2-1.
3. **Result with `label` columns:** `[532.5, 46.0, 29.5]`, as expected.
4. **Undo, by leaving things out at the same call sites** (`omission.py`, `same natives True`):
   - The stretch is removed (hugging back to 250).
   - The gutter keeps `pyrolyze.size.min_width` and `pyrolyze.size.max_width` active.
   - Only `min_width=None, max_width=None` removed them. See P3-1.

## Common check: problem, necessity and authorized scope

**Requested outcome.** The L0 to L3 family in `pyrolyze-appkit`, plus the core `doc` field. That field was authorized verbatim ("a targeted pyrolyze release 0.1.3 that has the UI doc change … continue with l3 suggestion 4") and released as `f622110`/`988395f`. Its fields are `UiPropSpec.doc` and `MountParamSpec.doc`, default `None` (`model.py:90-92, 141-143`).

**Prerequisites.**
- The `pyproject.toml` floor `pyrolyze>=0.1.3,<0.2` is necessary, because `_proof_manifest.py` passes `doc=` to both specs.
- `tests/fixtures/native_form.py` changed, which the plan explains at line 175 (a signature-match test). That is justified.
- I found no other core change and no edit outside `pyrolyze-appkit`.

**Supported route.** Plan L3.0 required first confirming that the compiler accepts a docstring in a generated `@pyrolyze` method, with a fallback of emitting it in `facade.pyi` only. The compiler accepts it but moves it into the private body. The strict xfail records that, and the docstrings in the group modules are therefore inert at runtime. This is not a scope defect, and the checkpoint records it as a core follow-up.

**Conclusion.** No unauthorized expansion and no unsupported prerequisite. The core docstring defect is recorded only in the AppKit checkpoint ("Suggested follow-up"); `988395f` has no core-side TODO. That is acceptable under the prompt, but nothing in core tracks it.

## Design-to-code agreement (quoted checks)

| Design rule (line at `b48ee05`) | Code | Agrees |
| --- | --- | --- |
| "Every parameter is non-keyed and defaults to `None`" (113) | `MountParamSpec(name, TypeRef(annotation), keyed=False, default_repr='None', doc=doc)` (`_proof_manifest.py`) | Yes |
| `stretch` "an integer of 0 or more"; reject `bool` (122, 128) | `if not isinstance(value, int) or value < 0: … "must be an integer of 0 or more"`; bool checked first (`placement.py:49-55`) | Yes |
| Message example `views mount parameter 'hugging' must be between 1 and 1000, got 0 (child kind 'label')` (165) | `f"views mount parameter {name!r} {rule}, got {value!r} (child kind {child_kind!r})"` (`placement.py:43-46`); `test_placement_validation.py:84-88` pins it for `text` | Yes |
| Validation in a `_resolve_child_mount` override for the `views` point of `row` or `column` (159-161) | `if parent_spec.kind in ('row', 'column') and mount_point.name == 'views': validate_views_params(...)` (`native_host.py`) | Yes |
| Priority 490, `LayoutPriority.drag_cannot_resize_window` (244-245); identifier `pyrolyze.stack.stretch` (474) | `_STRETCH_PRIORITY = LayoutPriority.drag_cannot_resize_window`; `_STRETCH_IDENTIFIER = "pyrolyze.stack.stretch"` (`placement.py:405-406`) | Yes |
| `pyrolyze.size.*` identifiers (475) | `_SIZE_IDENTIFIER = "pyrolyze.size."` (`placement.py:482`) | Yes |
| Hugging 1 for `stretch > 0` without `hugging` (368) | `elif stretch: effective["hugging"] = 1.0` (`placement.py:165-185`) | Yes |
| Early return skips placement only; steps 2-6 still run (380-381) | `_place_stack_children` returns `None` when the order matches; `_apply_stack_values` always runs (`native_host.py`) | Yes |
| Size props merged and validated before any prop changes (229-231) | `sizes = self._merge_size_props(...)` runs before `super()._apply_*_props` | Yes |
| Direct remount: per-node mark set, discarded in `finally`, deferred arrival afterwards (438-453) | `self._remount_marks[key] = node … finally: del self._remount_marks[key]`, then `arrive_axis_value` only if still arranged | Yes |
| `dispose_all` clears records "even after a partial failure" (504) | `try: … finally: self.stack_layouts.clear(); self.size_layouts.clear()` | Yes |
| "Children without a weight … keep their intrinsic size or their size props. This matches Qt" (264-266) | Not met for siblings without an intrinsic axis size | **No: P2-1** |

**A1 seam map, "Planned Seams" rows, checked against core `988395f`:**
- `_resolve_child_mount` is called from `direct_sync_children` (`mountable_engine.py:507, 522`), `_try_incremental_mount_children` (1269), `_flatten_native_mount_attachments` (1602) and `_resolve_mount_point_for_create` (`direct.py:2799`, which swallows errors at 2805-2806, as the design says).
- `direct_remount_node` is at 409.
- `_apply_mount_props` and `_apply_changed_props` are at 863 and 904.
- `_apply_child_mount_states` is at 1409.

All rows are accurate.

**Checkpoint claims checked against the tests:**
- 277/46/277 at 600 and 377/46/377 at 800: `test_layout_mounts_compare_fixture.py:150-182`.
- The 250 cutoff: `_HUGGINGS = (249, 250, 490, 491)` with the `hugging < 250` branch, `test_layout_mounts_acceptance.py:425-470`.
- Open Questions 1 to 3: `test_*_compression_beats_weights`, `test_*_visibility_reattach` and `test_*_write_only_on_change`.

All match. The design's Testing bullets also each have a test, including the `text` and `label` messages, the unknown-parameter rejection (`test_proof_manifest.py:105`) and root/plain-`view` size props (`test_layout_mounts_size_props.py:268-326`).

## Findings

### P2-1: `stretch` on a single weighted child does not reliably give it the free space; the design's claim about unweighted siblings is false for views without an intrinsic axis size

- **Root cause.** With one weighted child there are no weight constraints. The design says so at 250: "With only one weighted child there are no weight constraints." Stretch then depends only on setting that child's axis hugging to 1. Hugging acts only on intrinsic content size. An editable `text` (`NSTextField`) and a plain `view` have no intrinsic width (`intrinsicContentSize().width == -1`), so an unweighted sibling of either kind is not held back.
- **Location.**
  - `placement.py` `effective_stack_values` and `apply_stretch` (nothing for k = 1).
  - Design lines 122, 264-266 (including "This matches Qt"), and the generated `stretch` doc "Weight of the free space along the stack axis, shared among siblings with a positive weight".
- **Violated invariant.** Design 122: "The child takes free space along the stack axis in proportion to its weight among the siblings with a positive weight." Design 264: "Children without a weight, including `stretch=0`, keep their intrinsic size or their size props."
- **Reproduction** (`single_stretch.py`, `single_stretch_fill.py`, `walkthrough.py`). Row with `spacing=0`, 600 points; first child under `mount(AK.mounts.views(stretch=1))`; a 46-point gutter view; then an unweighted third child. `hasAmbiguousLayout()` was `False` in every case.

  | Weighted, unweighted | GravityAreas (shipped) | Fill |
  | --- | --- | --- |
  | `label`, `label` | `[532.5, 46, 29.5]` (correct) | same |
  | `label`, `text` | `[33.0, 46, 525.0]`: the unweighted text takes the space | same |
  | `text`, `text`, fresh mount | `[554, 46, 0.0]`: the unweighted column collapses to 0 | `[0.0, 46, 554]`: the weighted one collapses |
  | `text`, `text`, natives recreated by a branch switch | `[0.0, 46.0, 554.0]` with hugging `[1.0, 250, 250]` | — |

  The `Fill` column shows this is not the deferred distribution finding (Findings 1). The result varies with distribution, and under `GravityAreas` even with native creation history.
- **Impact.** The first-day layout fails: a two-column editor layout with one stretching column either hides a column or stretches the wrong one, depending on sibling kinds and history. The generated doc and the design both promise otherwise. No test covers a single weighted child next to an unweighted sibling that has no intrinsic size. The compare fixture weights both editors.
- **Required correction (a design decision; either option is bounded).**
  - (a) Make a single weighted child hold the free space, for example with a design-reviewed low-priority constraint for unweighted siblings that have no intrinsic size; or
  - (b) Narrow the claims:
    - In design 122 and 264-266, state the precondition: unweighted siblings keep their size only if they have an intrinsic size along the axis or size props.
    - Drop or qualify "This matches Qt".
    - Put the same precondition in the `stretch` `doc`.
    - Record the measured table above in Native Facts.
- **Closure test.** A native test in both modes, row and column, for `label`+`text` and `text`+`text` with one weighted child. Under (a) it asserts the weighted child gets the free space and the unweighted child keeps its size. Under (b) it pins the documented behavior, and the compare fixture or docs show the size-prop pattern.

### P3-1 (Surface): the two undo idioms differ, and the generated docs state only one

- **Location.** Generated size-prop doc (`_proof_manifest.py` `_SIZE_NOTE`, emitted into `facade.pyi`): "None removes the constraint." Design 193-194: "leaving a prop out of a later render keeps its value; only an explicit `None` removes it." Stack parameters, by contrast, are removed by leaving them out (design 107-109, 113-116).
- **Reproduction.** `omission.py`, same call sites, `same natives True`. Phase 1 leaves out both the selector values and the size props: hugging returns to 250, but the gutter still has `['pyrolyze.size.max_width', 'pyrolyze.size.min_width']` active. Phase 2 passes `None`: the constraints are gone.
- **Impact.** An author who removes `min_width=` from the call expects the limit gone, as it is for `stretch`. It silently stays, and the default is not stated either.
- **Correction.** Add one clause to `_SIZE_NOTE`: "Leaving it out keeps the current value; unset by default." Optionally add the same sentence near the `views` docs.
- **Test.** Extend `test_generated_appkit_library.py`'s docstring assertions to check the text.

### P3-2 (Surface): generated docs refer to names the generated API does not provide

- **Location.**
  - `_curated_generation.py` `_docstring`: `f'Child parameters, AK.mounts.{mount_name}(...):'`. `AK` is only an import alias used in the design and fixtures. The class is `AppKitA1UiLibrary`, published as `AppKitUiLibrary`.
  - Stack-parameter docs say "see LayoutPriority" and "see VisibilityPriority" with no module. They live in `pyrolyze_appkit.layout`, which is not re-exported by `generated_library` or `pyrolyze_appkit/__init__.py`.
- **Impact.** Two of the three guesses in the walkthrough. A user reading `help()` or the stub cannot get from the doc to the constants.
- **Correction.** Write `mounts.views(...)` or the class-qualified name in the heading, and `pyrolyze_appkit.layout.LayoutPriority` / `VisibilityPriority` in the docs.
- **Test.** Generated-docstring text assertion.

### P3-3 (Surface): validity rules in the design table are dropped from the generated docs

- **Location.**
  - Design 519: "The five stack parameters set `doc` to one line each from the table above." The table's "Valid values" column says `stretch` is "an integer of 0 or more" and `spacing_after` is "a finite number, 0 or more".
  - The emitted `stretch` doc omits "integer". The `spacing_after` doc omits "0 or more".
  - The size-prop docs omit "non-negative" and "minimum not greater than maximum", both enforced by `merge_size_props`.
  - The `stretch` doc also does not say that it sets the child's axis hugging to 1 unless `hugging` is given, which is visible to authors who set hugging in `on_mount`.
- **Impact.** "Weight" suggests floats. `stretch=0.5` passes the untyped selector and fails only at reconcile, with `must be an integer of 0 or more`.
- **Correction.** Carry the "Valid values" wording into each `doc`.
- **Test.** Docstring text assertion.

### P3-4: the design's status block and the dev-docs index contradict the 2026-12-10 amendment, and no superseded-clause list exists

- **Location.**
  - Design 10-12: "Nothing here is implemented, and this document does not authorize implementation." This is stale at `b48ee05`.
  - Design 9-11: "pending a focused re-check of those two findings". The re-check returned GO (plan 212; design checkpoint "L0.1 Re-check").
  - Design 14-15: "This design needs no change to core PyRolyze."
  - Design 54: out of scope is "Any change to core PyRolyze".
  - Design 310: "No core change is needed".
  - `dev-docs/README.md` (at about line 29): "It is backend-local and needs no change to core PyRolyze."
  - The amendment at 63-68 says the design now depends on a core field and `pyrolyze>=0.1.3`, but does not list which earlier clauses it supersedes.
- **Impact.** A later auditor reading the status block or the index gets the wrong dependency and implementation state.
- **Correction.**
  - Update the status block.
  - Qualify 15, 54 and 310 as "beyond the amendment's `doc` field".
  - Update the dev-docs README paragraph and link the family checkpoint.
  - Optionally have the amendment name the clauses it supersedes.
- **Test.** None needed; this is a document fix.

### P3-5: the checkpoint does not report native and source-only results separately, and its stated reason is wrong

- **Location.** `AppKitLayoutMountsPlan-Checkpoint.md:30-34`: "Source-only and native results are not separated by marker."
- **Violated rule.**
  - Backend plan 585: "Source-only checks and real AppKit GUI checks must report separate results."
  - Family plan 134-135 repeats the rule.
- **Evidence.** 175 collected tests carry `darwin`/native `skipif` markers and 171 do not (`split_plugin.py`). Separation by marker is possible.
- **Correction.** Report the split: native 175 passed, 0 skipped; source-only 170 passed, 1 strict xfail. Remove the incorrect sentence.

### P3-6: cross-document impacts not carried

- **(a) `dev-docs/MacOSReleaseRun.md:43-44`** still says "`pyrolyze` at or after `v0.1.0-rc.5`".
  - The package now requires `pyrolyze>=0.1.3`.
  - `_proof_manifest.py` passes `doc=` to `UiPropSpec` and `MountParamSpec`, a field that exists only from `f622110`. By code reading, a core between rc5 and 0.1.2 cannot import the manifest.
  - Correction: raise the stated floor to 0.1.3.
- **(b) Plan 51-53:** "If A3 is still open, L3's placement tests are added to A3's evidence."
  - A3 has no recorded acceptance in the backend checkpoint.
  - Neither the family checkpoint nor `AppKitNativeBackendPlan-Checkpoint.md` (unchanged) records the L3 placement tests as A3 evidence.
  - Correction: add the pointer, or state that it was deferred.

## Minor observations (not findings)

- Plan Progress line 166 says "200 passed" after L1, but line 200 says "(202 after L1)".
- The design's Catalog and Decisions text (520-522, 659) describes emitted method docstrings without noting that they are invisible at runtime. Only the checkpoint and the strict xfail record that. A pointer would help.
- Plan L3.1 wording "the three-label `GravityAreas` case with one weighted child at hugging 249…" should read "one explicitly hugged child". All three labels are weighted (test line 432).

## Probes cited

All are in `<scratch>/l3review/probes-consistency/`:

- `full_suite.txt`: the suite tail, `345 passed, 1 xfailed in 55.06s`.
- `split_plugin.py`: marker classification, `SPLIT {'unmarked': 171, 'native': 175}`.
- `walkthrough.py`: first-day walkthrough; phase0 `[554.0, 46.0, 0.0]`, phase0-again `[0.0, 46.0, 554.0]`.
- `single_stretch.py` and `single_stretch_fill.py`: the P2-1 table.
- `omission.py`: the P3-1 undo asymmetry.

## Verdict

**NO-GO** on P2-1. P3-1 to P3-6 are not blocking. I pre-commit to GO on a revision that resolves P2-1 as specified, by either option (a) or option (b), with its closure test.
