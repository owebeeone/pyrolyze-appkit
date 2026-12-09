# AppKit Layout Mounts Family: Safety Re-verdict (remediation 1)

Axis: Safety, round 2 for this axis. Reviewer: independent and read-only. Object: the remediation 1 patch on `b48ee05`.

**Verdict: GO.** All four of my round-1 P3s are closed. No P0, P1 or P2 is open. I add one new P3, a text fix in the newly filed review reports. It does not block.

Paths in this report are relative. `<scratch>` stands for the lane owner's scratch directory and `<workspace>` for the workspace root. This keeps the filed copy free of local paths (see N-P3-1).

## Tuple verification

| Item | Start | End |
| --- | --- | --- |
| `rem1.patch` sha256 | `b551ff6491fd9fe2c764d74d0a20db64f1e4d9884d38b02473348f47470a0fd2` | same |
| Patched copy `<scratch>/l3rem/pyrolyze-appkit` | HEAD `6602184`, HEAD~1 `cc149b1`. `git diff HEAD~1 HEAD --binary` hashes to the same sha256 as the patch. `git apply -R --check` passes. The working tree is clean. | same |
| HEAD~1 against the `b48ee05` snapshot | `git archive HEAD~1` and `diff -rq` against `<scratch>/l3review/pyrolyze-appkit` show no differences | — |
| `pyrolyze-appkit` `b48ee05` | `b48ee05876a0dd051d7b8384bf7b616da6c686e2` | same |
| `pyrolyze` `988395f` | `988395f57ed45c7f2a412b64e85b0b92a693f352` | same |

I did not read the live pyrolyze-appkit tree. Probes are under `<scratch>/l3review/probes-safety/`.

## Prior-finding closure table

| Round-1 finding | Disposition (RemPlan 1) | What I checked on the patched copy | Status |
| --- | --- | --- | --- |
| **S-P3-1**: removing `spacing_after`/`visibility` writes AppKit's default, not the value the child had before | Option (b), a text fix:<br>• The design's general rule (Stack Parameters), Records and Open Question 3 now say that hugging and compression restore the value recorded on arrival, while spacing and visibility restore `UseDefault`/`MustHold` and overwrite the app's value.<br>• The reason is given: the engine's reorder already resets app-set spacing and visibility.<br>• New native test `run_late_arrival_removal`, in both modes. | Re-ran **S5** (`probe_none_restores.py`) in both modes. The behaviour is unchanged, as the documentation route intends: hugging goes back to the app's 300, spacing to `UseDefault` (3.4028e38). The design text now describes exactly this. The reason given is accurate: AppKit resets unmanaged spacing and visibility on the engine's remove-and-insert reorder.<br>The new test is not vacuous. It sets all four native values from the app side before the parameters arrive, asserts the managed values, then asserts 300 / 600 / `> 1e37` / 1000 after removal and that the record is gone. The Direct variant runs in a `PYROLYZE_RUNTIME_MODE=direct` subprocess guarded by `_check_mode`. | **Closed** |
| **S-P3-2**: docstrings said "None leaves it unmanaged" and hid the restoring write | `_RESTORE` text on hugging and compression; specific text on spacing_after and visibility; regenerated. | `_proof_manifest.py` and the regenerated `facade.pyi` match S5:<br>• hugging and compression: "restores what the child had before the backend first set it, overwriting any change made since";<br>• spacing: "restores AppKit's default spacing";<br>• visibility: "AppKit's default (never detached)".<br>`test_proof_manifest.py` asserts each phrase. | **Closed** |
| **S-P3-3**: required size props can make root content outgrow the window; conflicts across views go unchecked; not documented | `_SIZE_NOTE` and the design's Size Props section, with the measured evidence cited. | Re-ran **S2** (`probe_root_growth.py`) in both modes. The content view is 600 and 5000 wide while the window frame stays 480, unchanged. The doc text now says "in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked". Both are asserted in `test_proof_manifest.py`. | **Closed** |
| **S-P3-4**: checkpoint lacked the native/source-only split and had a stale revision row | The checkpoint gains a split table and the revision `b48ee05` plus remediation 1. | Re-derived on the patched copy: full suite **349 passed, 1 xfailed, 0 skipped**. Native-gated: 175 + 4 new = **179**, with **146** in the family's `test_layout_mounts_*` files (collected). Source-only: 170 passed, 1 strict xfail. This matches the checkpoint table exactly. | **Closed** |

**A1 seam table.** `AppKitA1ContractChecks.md` now reads "Planned Seams (Proved)", cites the round-1 Safety review at `b48ee05` / `988395f`, and gives a status for all five rows. Each status summary matches what my round-1 seam-map review proved:

1. **`_resolve_child_mount`**: every resolution path validates before the stack changes, and Direct create-time resolution always takes the no-selector branch.
2. **`direct_remount_node`**: the only caller is `_update_native_fiber`, and the parent-sync, container, nested, root and raising paths were traced.
3. **`_apply_child_mount_states`**: all three core callers, and every arrangement change outside the override is followed by the parent's apply.
4. **`_apply_mount_props` / `_apply_changed_props`**: size props have no setter, so core never applies them itself.
5. **`dispose` / `dispose_all`**: records are cleared in `finally`, and leftover constraints exist only on disposed views, which are never re-attached.

Nothing is over-claimed. Row 1's "always" is correct for `988395f`, and the section's lead sentence pins that revision.

## Changed-range analysis

`git diff --stat HEAD~1 HEAD`: 24 files, +1529/−266.

- **Engine.** `native_host.py`, `placement.py` and `layout.py` are untouched. The remediation is documentation, generated documentation and tests, as RemPlan 1 says.
- **Generated library.** I parsed every changed generated module, `facade.pyi`, `index.py` and `_curated_generation.py` at HEAD~1 and HEAD with all string constants blanked. The ASTs are identical, so only strings changed. These are the docstrings and `doc=` literals, the `GENERATION` hash, and `inventory.json` hashes. Probe: `ast_nostrings.py`.
- **`_proof_manifest.py`.** The structure differs only by the new `_RESTORE` constant and string concatenation. I read the diff: it changes `doc` strings only.
- **`_curated_generation.py`.** One heading string changed (C-P3-2).
- **Tests.** Three new native tests, each in both modes:
  - `test_layout_mounts_stack_values.py`: one, for S-P3-1;
  - `test_layout_mounts_stretch.py`: one, for C-P2-1;
  - `test_generated_appkit_library.py` and `test_proof_manifest.py`: docstring assertions.
- **Documents.**
  - Design, plan, checkpoint, README, A1 checks and `MacOSReleaseRun.md` (core floor 0.1.3, C-P3-6) changed.
  - The plan's L1 count changes from "200 passed" to "202 passed". That traces to the Consistency report's observation (its line 210) and is a correction, not an unexplained change.
  - The prompt files and the round-1 review reports are added as process records.
- **Outside the dispositions:** only the absolute paths inside the filed reports (N-P3-1 below). There is **no new architectural root cause**.

## 0. Common check: problem, necessity and authorized scope

- **Requested outcome:** unchanged. It is the L0–L3 family plus the owner-authorized core `doc` field (0.1.3). The remediation edits only pyrolyze-appkit and does not touch core.
- **P2-1 route:** the owner decided it verbatim on 2026-12-10: "documenting the limitation for P2-1 is fine". Option (a), an engine rule, is recorded as a follow-up in design Findings 6 and not implemented. That respects the scope boundary.
- **New prerequisites or dependencies:** none. No unauthorized expansion.

## 1. Attack on the P2-1 documentation route (Safety axis)

**What the text now permits.** With one weighted child and an unweighted sibling that has no intrinsic size along the axis, the outcome is undetermined. The design says the result "can change when the views are recreated". The degraded state is a child collapsed to 0. For an editable `text`, that is an invisible input field.

I checked whether the documented workarounds really avoid that state, including under recreation, which was the Consistency reviewer's trigger.

**Probe S6** (`probe_single_weight_patterns.py`). Settings: stack spacing 0, length 600, a 46-point gutter. Each pattern is mounted, then re-rendered five times with fresh keys, so new native objects are created each time.

- **Row** uses editable `text` children. **Column** uses plain `view` children.
- **Pattern W** weights both expanding children 3:1. Expected 415.5 / 138.5 (the free space of 554 split 3:1).
- **Pattern S** has one weighted child and holds the unweighted sibling at 120 with size props.
- **Pattern N** is the control: the documented failure.

Results:

| Pattern | Transactional (row, column) | Direct (row, column) | `hasAmbiguousLayout` |
| --- | --- | --- | --- |
| W | `415.5 / 46 / 138.5`, stable over all six generations | same | False throughout |
| S | `434 / 46 / 120`, stable | same | False throughout |
| N (control) | `554 / 46 / 0`, every generation | row `554 / 46 / 0`; column flips between `554 / 46 / 0` and `0 / 46 / 554` across generations | False throughout |

What this shows:

- Both documented patterns are deterministic in both modes, in rows and columns, and across recreation.
- The control reproduces exactly the hazard the text now describes: a collapsed child, and a result that flips on recreation in Direct mode.
- AppKit reports no ambiguity in any case.

**Conclusion.** The documentation route leaves one degraded path permitted: a collapsed sibling. That path is:
- stated in the `stretch` doc and the design;
- avoidable by either of the two patterns given there;
- not a corruption, data-loss or stuck state. The view stays alive and visible again once the author adds weights or size props.

That is within the owner's decision. I found nothing on this route that the text permits and should not.

One wording note, not filed: the `stretch` doc ends "so weight every expanding child or give it size props". "It" is meant to be the unweighted sibling, and the design's Stretch section says so unambiguously ("give each unweighted sibling size props"). A future wording pass could copy that phrasing into the doc.

**Soundness of the new tests.** `run_single_weight` runs in both modes.

- **Case 1**: label beside label. It asserts alignment widths against the measured intrinsic width.
- **Case 2**: text beside text held at 120. It asserts the weighted text has no intrinsic width (`< 0`), which is the precondition being tested, and then asserts absolute lengths 434 / 46 / 120.
- **Case 3**: weights 3:1. `check_weights` asserts absolute lengths `free * w / total`, not just the ratio, so a 0:0 collapse would fail.
- **Coverage note:** the test covers rows only. S6 adds column evidence. Not pinning the control is reasonable, because its result is not deterministic.

None of the new tests is vacuous.

## 2. Failure and degraded paths

The engine did not change, so the round-1 analysis of failure paths still holds at this revision. That covers:
- validation on every path;
- exceptions in steps 1–6;
- dispose and `dispose_all` limitations;
- constraint leaks;
- the 490 priority;
- change-only writes.

S5 and S2 reproduce exactly the round-1 behaviour.

## 3. Findings

### N-P3-1 (new, not architectural): the filed review reports contain absolute local paths

- **Location:**
  - `dev-docs/AppKitLayoutMountsPlan-ReviewConsistency.md`: two lines, the probe directory under `/private/tmp/...`;
  - `dev-docs/AppKitLayoutMountsPlan-ReviewSafety.md`: two lines, the full-suite output and probe directory under `/private/tmp/...`.

  The patch adds both files.
- **Violated rule:**
  - pyrolyze-appkit `AGENTS.md`: "Keep committed paths relative to this repository; never embed local paths."
  - Workspace `AGENTS.md` ("Paths in version control"): "Do not store absolute filesystem paths … in any committed file".
- **Evidence:** `git diff HEAD~1 HEAD | grep '^+.*/private/tmp'` finds four added lines, all in these two files. The round-1 reports were filed verbatim, and the round-1 Safety report (mine) is one source of the paths.
- **Impact:** low. It exposes the local temp-directory layout and session ids in the repository's history, and goes against a standing repository rule. It does not affect function.
- **Required correction:** when filing, replace the absolute prefixes with `<scratch>/...` (or `<lane-owner scratch>/...`) and add a one-line filing note that only paths were redacted. Apply the same to this report when filed (it already uses placeholders).
- **Closure test:** `git grep -nE '/(private/tmp|Users|Volumes)/' dev-docs/` returns nothing in the review files.

No other new findings.

## 4. Test results (patched copy)

Command, from `<scratch>/l3rem/pyrolyze-appkit`:

`PYTHONPATH=src:../pyrolyze/src:../pyrolyze <workspace>/pyrolyze-appkit/.venv/bin/python -m pytest -q -p no:cacheprovider -rs`

Result: **349 passed, 1 xfailed, 0 skipped** (65 s). This matches the lane owner's result.

| Group | Result |
| --- | --- |
| Native-gated | 179 tests, all ran. 146 are in the family's files (142 + 4 new: two stack_values, two stretch, each pair being Transactional and Direct). |
| Source-only | 170 passed, plus the strict xfail `test_generated_method_docstring_is_visible_through_inspect` |

Every native test ran headless. No skips were counted.

## 5. Probes (`<scratch>/l3review/probes-safety/`)

| Probe | Result on the patched copy |
| --- | --- |
| `probe_none_restores.py` (S5), both modes | Hugging restored to 300; spacing to `UseDefault`. Matches the new documentation. |
| `probe_root_growth.py` (S2), both modes | Content 600 / 5000 wide in a window whose frame stays 480. Matches the new documentation. |
| `probe_single_weight_patterns.py` (S6, new), both modes | Table in section 1 |
| `ast_nostrings.py` (new) | Generated files differ only in strings |
| `fullsuite-rem1.txt` | 349 passed, 1 xfailed |

## Verdict

**GO.** S-P3-1 to S-P3-4 are closed. The A1 seam-table edits match the proof. The P2-1 documentation route leaves no degraded path beyond the one it documents. The documented patterns are deterministic in both modes, and the new tests are sound. N-P3-1 is a text fix and does not block.
