# AppKit Layout Mounts Family: Safety Review (L3 family acceptance, round 1)

> Filed verbatim by the lane owner, except that absolute local paths are replaced by `<scratch>` (the lane owner's scratch directory) and `<workspace>` (the workspace root), as the repository forbids committed absolute paths (Safety re-verdict N-P3-1).

Axis: Safety. Reviewer: independent and read-only. Mandatory section: A1 seam-map review.

## Verdict

**GO.** There are no P0, P1 or P2 findings. Four P3 findings are open. All are text fixes or small code fixes with a concrete consequence. None blocks acceptance.

## Tuple verification

| Item | Start | End |
| --- | --- | --- |
| `pyrolyze-appkit` `b48ee05` | `b48ee05876a0dd051d7b8384bf7b616da6c686e2` | same |
| `pyrolyze` `988395f` | `988395f57ed45c7f2a412b64e85b0b92a693f352` | same |

The snapshots match the commits. I ran `cmp` against `git show` for:
- `native_host.py`, `placement.py`, `_proof_manifest.py`, `test_layout_mounts_remount.py` and `AppKitA1ContractChecks.md` in pyrolyze-appkit;
- `mountable_engine.py` and `runtime/direct.py` in core.

All were identical. I did not read the live pyrolyze-appkit tree.

## Test results

Run from the snapshot with `PYTHONPATH=src:../pyrolyze/src:../pyrolyze <workspace>/pyrolyze-appkit/.venv/bin/python -m pytest -q -p no:cacheprovider -rs`. The output is in `<scratch>/l3review/probes-safety/fullsuite.txt`.

**Result: 345 passed, 1 xfailed, 0 skipped (346 collected).** This matches the checkpoint.

The checkpoint does not separate native and source-only results (see P3-4), so I counted them myself:

**Whole suite**
- **Native-gated** (`skipif(sys.platform != "darwin")`): 175 tests, all ran, 0 skipped. The family's files hold 142 of these:
  - acceptance 26
  - stack_values 24
  - teardown 22
  - stretch 22
  - size_props 18
  - validation 14
  - remount 13
  - compare_fixture 3
- **Not native-gated**: 171 tests. 170 passed and 1 was a strict xfail (`test_generated_method_docstring_is_visible_through_inspect`).

**Family's source-only files**
- placement_validation 108
- generated_appkit_library 19 (it did not skip; `pyrolyze_tools` was found through `../pyrolyze`)
- layout_constants 9
- proof_manifest 8

Every native test ran headless on macOS 26.6.2, arm64, Python 3.12, PyObjC 13.1. No visible GUI check was run.

## Common check: problem, necessity and authorized scope

- **Requested outcome:** the layout mounts family L0 to L3 in pyrolyze-appkit, plus the owner-authorized core `doc` field released as 0.1.3. The operator directives cover this: "Commit, continue", "Yes continue", the option-4 directive and "Review away".
- **Core change:** `f622110` changes only:
  - `model.py` (`doc` field, default `None`, no runtime effect);
  - a core test;
  - the 0.1.3 release notes in `gearu.toml`.

  `988395f` is the release. That is within the targeted-release authorization. Nothing else in core is touched.
- **Dependency floor:** `pyproject.toml` changes from `pyrolyze>=0.1.0rc5,<0.2` to `>=0.1.3,<0.2`. This is necessary because the generator reads `doc`.
- **Seams:** both new override points (`_resolve_child_mount`, `direct_remount_node`) are existing core methods that AppKit overrides. No core seam was added. This keeps to the backend plan's stop-and-consult rule.
- **Conclusion:** I found no unauthorized expansion and no unsupported prerequisite. The deferred items (split/grid, root and plain-`view` size props, design Findings 1 to 5) are respected. I do not re-litigate the selector-value choice or option 4.

## A1 seam-map review

Core is traced at `988395f`.

### Row 1: `_resolve_child_mount` (validation)

All core callers (grep of `src/pyrolyze`):

| Path | Call site | Does the contract hold? |
| --- | --- | --- |
| Retained full rebuild | `_flatten_native_mount_attachments` (mountable_engine.py:1602), called from `_mount_children_in_frame` before any child is unmounted, created, updated or placed | Yes. Every selector is resolved and validated first. Validation tests `tx_full` (row, column, label, text) confirm that `_flatten_native_mount_attachments` is the raiser and the arrangement is untouched. |
| Retained incremental | prepared list in `_try_incremental_mount_children` (:1269), before any `update` | Yes. Retained entries (`entry is old_children[idx]`) reuse attachments that were validated earlier. Confirmed by test `tx_incremental`. |
| Direct sync | `direct_sync_children` (:507 advert route, :522 plain route), before `_apply_child_mount_states` | Yes. The `selectors is None` branch uses the default mount point with empty values, so there is nothing to validate. Confirmed by tests `direct_create` and `direct_selector`, with the root retired on fault. |
| Direct create | `_resolve_mount_point_for_create` (direct.py:2799) | Reaches the override, but the override can never raise here at `988395f`. Every native emit gets `mount_selectors` from its context, and the `mount()` group's child context passes `None` ("selectors live on group itself", direct.py:1168). The root context is also `None`. So this call always takes the `selectors is None` branch. If a future core change passes selectors here, the error would be swallowed (`except Exception: return None`) and raised again at the parent sync. The outcome would be the same as today. |
| Bypasses | — | None. Every place that builds `MountState` takes values from attachments produced by the paths above (`_build_mount_states*`, `MountedRef.mount_values`). |

**Verdict: proved.** It may lose "pending". The Direct-create row is proved by code reading. The others are proved by code reading plus the native tests that spy on the raising caller.

### Row 2: `direct_remount_node` (deferring axis arrival)

Only one core caller exists: `_update_native_fiber` (direct.py:2700). Transactional mode never calls it. Its `_remount_node` path fires the held `on_mount` before the parent's apply, so it needs no deferral.

Paths traced inside `after_swap`:
- **Parent sync:** `_sync_native_parent(parent_nf)` → `direct_sync_children` → step 3 asks `_defers_axis_arrival`. A match uses `node.mountable is view`. By then `_replace_node_mountable` has swapped the node's mountable, so only the replacement matches.
- **Container remount:** `_recreate_native_children` creates new children. Each child's `on_mount` fires before the owner's sync. The children are new, unmarked views, so they take the normal arrival with the handler value as original.
- **Nested remount:** a nested remount inside `_reconcile_children` adds and pops only its own `id(node)`. The outer mark survives. The later outer re-sync sees the inner arrival already applied (`old == new`), so nothing is written twice.
- **Root remount:** there is no parent stack, so there is nothing to defer.
- **`after_swap` raises:** the marks are cleared in `finally`, the deferrals are dropped and the error propagates as `_NativeFault`, so the root is retired. There is no stuck state.
- **Arrival guard:** the arrival runs only if the view is still arranged in the recorded stack.

Evidence:
- Tests in `test_layout_mounts_remount.py` (13), including the nested container-and-child case with separate `on_mount` hugging values.
- **Probe S4** (`probe_remount_change.py`): a remount and a hugging change (100→200) in the same render, then removal, then remount plus 50. Results were identical in both modes:
  - live 200 with original 300;
  - 300 restored after removal;
  - 50 with original 300 after the final remount;
  - no stray records.

**Verdict: proved.** It may lose "pending".

### Row 3: `_apply_child_mount_states` extension (steps 1 to 6)

All core callers:
- `_mount_children_in_frame` (:1400). Full rebuild; removed children are disposed after it.
- `_try_incremental_mount_children` (:1311). Called unconditionally, so steps 2 to 6 also run when the arrangement is unchanged.
- `direct_sync_children` (:537). Only runs when attachments differ.

Arrangement changes made outside the override, and what follows each:
- `_restore_native_placement` in `_replace_node_mountable` is always followed by the parent's apply, in the same frame (Transactional) or in `after_swap` (Direct). If that apply fails, the tree is cleared or the root retired.
- `dispose` calls `removeArrangedSubview_`. In both modes, disposal of children removed in a pass is deferred until after the parent's apply (`_deferred_disposals` frame; Direct wraps each flush in `direct_defer_disposals`).

For Direct, a value-only change alters the attachments and triggers a sync. A prop-only change on a child does not, and the step-6 constraints are updated in `_set_size_props` instead.

**Probe S3** (`probe_hidden_size.py`) tested whether a detached child is wrongly treated as not arranged. It is not: a child detached at visibility 0 keeps `superview()` equal to the stack, so `_set_size_props` updates its constraint immediately (both modes: record 20, live constant 20). The hypothesis is refuted.

**Verdict: proved.** It may lose "pending".

### The other two rows

**`_apply_mount_props` / `_apply_changed_props`.** Core reaches them from:
- `_create_mountable`;
- `_update_node`;
- `direct_patch_props`;
- core `reassert_value_props`, which AppKit overrides and which passes value props only.

Size props have `setter_kind=None` and mode `CREATE_UPDATE`, so core's `_apply_props` skips them and `_live_value_differs` returns False. There is no bypass.

**`dispose` / `dispose_all`.** These are AppKit methods, traced below under failure paths.

**Both rows may lose "pending" as well.**

## Findings

### P3-1: Removing `spacing_after` or `visibility` writes AppKit's default, not the value the child had before the backend first changed it

- **Location:**
  - `src/pyrolyze_appkit/placement.py`, `apply_stack_values` step 3, the `new is None` branch: `_write(..., getattr(defaults(), name))`;
  - design "Records": "Spacing and visibility have no recorded originals".
- **Violated invariant:** the design's general rule (Stack Parameters): "When a managed value becomes None again, the backend restores what the child had before the backend first changed it". Open Question 3 also says removal "restores the original recorded on arrival". The design's reason for not recording originals is that a just-arranged view always has `UseDefault`/`MustHold`. That only holds when the parameter arrives together with the arrangement. It is false when the parameter arrives later.
- **Reproduction:** probe S5 (`probe_none_restores.py`, Transactional). The app sets hugging 300 and the stack's spacing after `a` to 20 directly. The author then sets `hugging=100, spacing_after=10`, then removes both.
  - Result: hugging goes back to 300, which is correct (original recorded on arrival).
  - Spacing becomes `3.4028234663852886e+38` (`NSStackViewSpacingUseDefault`). The app's 20 is lost.
  - Direct mode uses the same `placement.py` code.
- **Impact:** limited. It only affects apps that write native spacing or visibility themselves on a child that later gets the parameter. App-set spacing is already reset by any reorder in the existing engine, which limits how much worse this is than the status quo. Still, the behaviour contradicts the stated rule, and it differs from hugging and compression.
- **Required correction:** choose one.
  - (a) On arrival, record the live `customSpacingAfterView_` / `visibilityPriorityForView_` as the original, the same way as hugging, and restore it on removal. Step 4 already re-asserts after reorders. The child is always arranged at step 3, so the read is valid.
  - (b) Change the design's general rule and Open Question 3 to say that spacing and visibility restore AppKit's defaults, and give the reason.
- **Closure test:** a native test in both modes for the S5 sequence, asserting whichever contract is chosen.

### P3-2: Author docstrings say "None leaves it unmanaged" but do not say that removing a set value writes to the view

- **Location:** `src/pyrolyze_appkit/_proof_manifest.py:26-32` (the `views` parameter `doc` strings), emitted into the `_generated/` group modules and `facade.pyi` (`row`/`column` mounts, lines 82-92 and 159-169).
- **Violated invariant:** the public docs should describe the behaviour authors will see. Going from a value to `None` is a native write. Hugging and compression get the original recorded on arrival. Spacing and visibility get AppKit's defaults (P3-1). The write overwrites any change the app made meanwhile, as design Open Question 3 records. The docstrings describe only the end state ("unmanaged").
- **Reproduction:** probe S5. The output above shows both values rewritten when the parameters are removed.
- **Impact:** authors who mix ref, `on_mount` or effect writes with parameters lose their values without warning. This is documented only in a dev-doc.
- **Required correction:** extend each doc string with something like: "Setting None after a value restores the value the child had before (spacing and visibility: AppKit's default), overwriting any change made since." Then regenerate.
- **Closure test:** the existing generation/docstring tests in `test_generated_appkit_library.py`, with the expected text updated.

### P3-3: Required-priority size props in a root stack make the root view outgrow the window, which clips it; the size-prop docs do not say so

- **Location:**
  - `placement.py` `_SIZE_PRIORITY = 1000.0`;
  - `_proof_manifest.py:36-37` `_SIZE_NOTE`;
  - the design's Size Props section.
- **What happens:** probe S2 (`probe_root_growth.py`, Transactional). A root `row` holds a label with `min_width` set, in a window asked for 480 points.
  - `min_width=600`: content view 600 wide, window frame 480.
  - `min_width=5000`: content view 5000 wide, window frame still 480 (screen visible width 1728).

  The root view becomes wider than the window and is clipped. AppKit logged nothing to stderr.

  A related case (probe S1b/S1c, `probe_detached_size2.py` / `probe_detached_size3.py`): a child with `min_width=200` inside a row with `max_width=150`. AppKit breaks a required constraint without any log output. The child was 146 wide.
- **Violated invariant:** none in the code. The design's Open Question 1 records root growth only for compression resistance, and calls it "ordinary AppKit behavior". Size props are a new, author-facing way to cause it, and their documentation is silent.
- **Impact:** content can be silently clipped. Conflicting required sizes across nested views resolve unpredictably. The backend only validates min ≤ max on each view.
- **Required correction:** add one sentence to `_SIZE_NOTE` and the design: the constraints are required, so in a root stack they can make content larger than the window (clipped), and conflicting sizes across nested views are not checked. Then regenerate.
- **Closure test:** a docstring-text assertion. Optionally, a native test that pins the root-growth behaviour (S2) so a future priority change is deliberate.

### P3-4: The family checkpoint does not report native and source-only results separately, and its revision row is out of date

- **Location:** `dev-docs/AppKitLayoutMountsPlan-Checkpoint.md`:
  - "Source-only and native results are not separated by marker";
  - Revision row "`737144d` (L2) plus the uncommitted L3 changes".
- **Violated invariant:** `AppKitNativeBackendPlan.md:585`: "Source-only checks and real AppKit GUI checks must report separate results". The family plan's Review Gates repeat this. The checkpoint was also committed at `b48ee05`, so "uncommitted" is wrong.
- **Impact:** off macOS, all 175 native-gated tests skip by `skipif`. Someone reading only the checkpoint's "345 passed" cannot tell how much native coverage it represents.
- **Required correction:** record the split (175 native-gated, of which 142 are in the family's files; 171 other, with 1 xfail) and the revision `b48ee05`.
- **Closure test:** none needed (documentation).

## Failure and degraded paths checked (no finding)

- **Invalid values.**
  - Stack parameters are validated on every resolution path before the stack is changed (Row 1).
  - Size props are merged and validated before any prop of the view changes, including the props that go to core (`_merge_size_props` runs before `super()`).
  - A raise after the native object is created leaves it in `engine.objects` but not in any node. Transactional `_publish` then clears the tree through `dispose_all`. In Direct mode the root retires and `dispose_all` runs at host close.
  - Neither path applies an unvalidated value.
- **Exceptions in steps 1 to 6.** A native setter raising part-way through could leave partial writes, and step 5 could leave unrecorded active weight constraints if `setActive_` raised during the loop. Every such raise becomes a publish failure (tree cleared) or a native fault (root retired). Disposal removes the views from their superviews, which drops the cross-view constraints, and `dispose_all` clears the records in `finally`. Nothing reaches a live, still-mounted layout.
- **The checkpoint's recorded limitations hold as bounded.**
  - **Failed dispose leaving active size constraints:** a dispose only fails on paths that tear down the tree. Disposed views are never re-attached. The leftover constraints are single-view constraints on detached views.
  - **Weighted child disposed outside an apply:** in both modes, a pass's disposals are deferred until after the parent's apply. A parent with a removed child always resyncs, because removing a child is a structure change.
- **Constraint leaks** across remount, reorder, removal and host teardown: covered by `test_layout_mounts_teardown.py` (22 native tests) and probe S4. Reorder keeps weight constraints (it uses `removeArrangedSubview_` only). Departed views are removed from their superview and marked dirty, so the weights are rebuilt.
- **Priority 490 against hugging and compression:** settled with native evidence in acceptance tests (a) and (e). They assert relative to natural widths, not fixed pixels.
- **Change-only writes:** `_write` reads before writing, and step 3 writes only on arrival, change or removal. An app change to a managed value survives re-applies where the value is unchanged (acceptance test (d)). Interleavings: see P3-1 and P3-2.

## Test integrity

- Native tests skip off macOS with a visible `skipif` reason, not silently.
- Private-state assertions (records, `original_hugging`) are always paired with live native reads.
- Measured values are derived:
  - the compare fixture is 277/46/277, which equals (600−46)/2, from a fixed gutter;
  - the three-label case compares against measured natural widths with tolerances.

  Neither depends on font metrics in a way that could pass while broken.
- The gaps the checkpoint recorded (dirty-flag-only rebuild, private-method teardown tests) are accurately stated. The dirty flag is redundant with the pair comparison on every reachable path I found, so no behaviour goes untested.
- The core docstring defect is tracked by a strict xfail, and the checkpoint records it as a core follow-up. That is correct.

## Probes

All probes are in `<scratch>/l3review/probes-safety/`. Each was run with the venv interpreter and `PYTHONPATH=src:../pyrolyze/src:../pyrolyze` from the snapshot, in both modes unless noted.

| Probe | Purpose | Result |
| --- | --- | --- |
| `probe_detached_size.py` | auto-detach hypothesis | Could not trigger a detach: the root content view grew from 480 to 588 instead |
| `probe_detached_size2.py`, `probe_detached_size3.py` | auto-detach in a nested row | No detach; AppKit broke a required constraint between nested views without logging (P3-3) |
| `probe_hidden_size.py` (S3) | size change on a child detached by visibility 0 | Constraint follows the record; refuted |
| `probe_remount_change.py` (S4) | remount plus value change, removal, remount | Correct in both modes |
| `probe_root_growth.py` (S2) | root stack against window | Content 600 / 5000 wide in a 480 window (P3-3) |
| `probe_none_restores.py` (S5, Transactional) | removal semantics | Hugging restored to 300; spacing reset to `UseDefault` (P3-1, P3-2) |
| `fullsuite.txt` | full suite | 345 passed, 1 xfailed |

## Pre-commitment

This verdict is GO already. The P3s are recommended corrections and do not condition acceptance.
