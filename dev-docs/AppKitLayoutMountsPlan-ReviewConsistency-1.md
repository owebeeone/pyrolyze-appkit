# AppKit Layout Mounts Family: Consistency Review (with Surface section), round 2: re-verdict of remediation 1

> Filed verbatim by the lane owner, except that absolute local paths are replaced by `<scratch>` (the lane owner's scratch directory) and `<workspace>` (the workspace root), as the repository forbids committed absolute paths (Safety re-verdict N-P3-1).

**Verdict: GO.**

- My round-1 report pre-committed to GO on a revision that resolves P2-1 by option (a) or (b), with its closure test. The owner chose (b) on 2026-12-10 ("documenting the limitation for P2-1 is fine"). The patch implements (b) and adds the closure test, so the pre-commitment holds.
- The P3s are closed apart from three small leftovers, listed in section 2. None blocks.
- No new P0, P1 or P2. No new architectural root cause.

**Axis:** Consistency, with the required Surface section. Round-1 report: `AppKitLayoutMountsPlan-ReviewConsistency.md`.

## Tuple, verified at start and end

| Item | Start | End |
| --- | --- | --- |
| `rem1.patch` sha256 | `b551ff6491fd9fe2c764d74d0a20db64f1e4d9884d38b02473348f47470a0fd2` | same |
| Patched copy | HEAD `6602184`; `git diff HEAD~1 HEAD` is byte-identical to `rem1.patch` (`diff -q`: SAME); working tree clean | same |
| Base | `HEAD~1` matches `b48ee05` for `placement.py`, `native_host.py`, `_proof_manifest.py` and `AppKitLayoutMountsDesign.md`; `b48ee05876a0…` resolves | same |
| Core | `988395f57ed4…` | same |

I did not read the live `pyrolyze-appkit` tree. Probes and their outputs are in `<scratch>/l3review/probes-consistency/`.

## Prior-finding closure table

| ID | Disposition in RemPlan 1 | Implemented as planned? | Evidence | Status |
| --- | --- | --- | --- | --- |
| P2-1 (single weighted child) | Option (b), owner decision | Yes | See the P2-1 detail below the table. | **Closed** |
| P3-1 (undo idioms, default) | `_SIZE_NOTE` adds "keeps the current value" and "unset by default" | Yes | The generated size-prop doc now ends: "Unset by default. … Leaving the prop out of a later render keeps the current value; None removes the constraint." `test_proof_manifest.py` asserts it. Re-running `omission.py` gives the same behavior as round 1: leaving the prop out keeps the gutter constraints, `None` removes them. The docs now say so. | **Closed** |
| P3-2 (names not in the API) | Heading without `AK`; module-qualified constants | Yes | The heading is now "Child parameters, set with mount(mounts.views(...)):". The docs name `pyrolyze_appkit.layout.LayoutPriority` and `pyrolyze_appkit.layout.VisibilityPriority`. `test_generated_appkit_library.py` asserts the heading and `'AK.' not in flat`. | **Closed** |
| P3-3 (valid values missing) | Valid values in each `doc`; hugging side effect; size rules | Yes | See the P3-3 detail below the table. | **Closed** |
| P3-4 (status, amendment, README) | Status updated; "no core change" clauses qualified; amendment lists what it supersedes; README updated | Mostly | All three "no core change" clauses now read "beyond the amendment's `doc` field". The amendment names the Status, Scope and Hooks clauses it supersedes. The status gives the re-check GO and the implementation at `b48ee05`. `dev-docs/README.md` is corrected and links the family checkpoint. Leftover: residual 1 in section 2. | **Closed, with a P3 leftover** |
| P3-5 (native/source split) | Checkpoint reports the split and drops the wrong sentence | Yes | Checkpoint table: `b48ee05` 175/170+1x; patched 179/170+1x, 146 in the family's files. I reproduced both: `SPLIT {'unmarked': 171, 'native': 179}`, `349 passed, 1 xfailed`, and 146 collected `test_layout_mounts_*` items. | **Closed** |
| P3-6(a) (release-run core floor) | `MacOSReleaseRun.md` floor raised to 0.1.3 | Yes | It now reads "`pyrolyze` at or after `v0.1.3` (the layout mounts family needs the descriptor `doc` field)". | **Closed** |
| P3-6(b) (A3 evidence) | Family checkpoint offers the tests as A3 evidence, and the backend checkpoint gains a one-line pointer | Partly | The family checkpoint's "**A3 evidence.**" paragraph is present. `AppKitNativeBackendPlan-Checkpoint.md` is not in the patch: the diff stat lacks it, and grepping it for `A3` or "layout mounts" finds nothing. Residual 2. | **Partly closed; P3 leftover** |
| Observation: plan count 200 vs 202 | — | Yes | Plan line 166 now reads 202, matching line 200. | Closed |
| Observation: docstrings invisible at runtime | — | Yes | The design's Catalog section now says so and points to the strict xfail. | Closed |

**P2-1 detail.** Every element of the disposition is present:

- The design's `stretch` row gains the precondition: "An unweighted sibling keeps its size only if it has an intrinsic size along the axis or size props."
- The Stretch section rewrites the old "keep their intrinsic size… matches Qt" sentence. It names editable `text` and plain `view`, says the result "is then not determined and can change when the views are recreated", and gives two patterns that work. "This differs from Qt…" replaces the old Qt-parity claim.
- The `stretch=0` Decisions row now reads "Matches Qt's spelling … Unlike Qt…".
- Native Facts gains my measured table.
- Findings gains item 6 for option (a), as a follow-up.
- The generated `stretch` doc carries the precondition.

Closure tests:

- `run_single_weight` in `test_layout_mounts_stretch.py`, Transactional and Direct, covers three cases: label beside label; text held by `min_width`/`max_width` = 120, giving 434/46/120; and texts weighted 3:1. Both modes pass.
- `test_proof_manifest.py` asserts the precondition text.

I re-ran my round-1 probes on the patched copy. The engine is unchanged, so they show the same behavior, which is now the documented behavior:

- `single_stretch.py`: label/text gives 33/46/525; text/text gives 554/46/0.
- `walkthrough.py`, after views are recreated: 0/46/554.
- `walkthrough.py`, phase 1 this run: 0/0/600. Round 1 gave 0/600/0. This supports the design's new "not determined" wording.

**P3-3 detail.** The stack-parameter docs begin "An integer of 0 or more", "1 to 1000", "1 to 1000", "A finite number of 0 or more" and "0 to 1000". The `stretch` doc says "sets the child's axis hugging to 1 unless hugging is given". The size note says "0 or more; a minimum may not exceed the maximum". `test_proof_manifest.py` asserts each with `startswith`.

## Changed-range analysis

The diff (24 files) contains the following. Everything maps to a disposition of either axis; nothing falls outside them.

- **Engine: no change.** `native_host.py`, `placement.py` and `layout.py` are untouched (an empty `--stat` for both engine files).
- **`_proof_manifest.py`:** only the `doc` strings and the `_RESTORE` and `_SIZE_NOTE` constants change. These map to C-P3-1, P3-2 and P3-3, and to S-P3-2 and S-P3-3.
- **`_curated_generation.py`:** one heading string changes (C-P3-2).
- **`_generated/`:** regenerated. `GENERATION` and the inventory hashes changed in step. The committed-generation test (`test_committed_generation_matches_the_curated_generator`) passes within the 349.
- **Tests (+4 native tests, +docstring asserts):**
  - `run_single_weight`, run in 2 modes (C-P2-1).
  - `run_late_arrival_removal`, run in 2 modes (S-P3-1). Sequence: the app sets hugging 300, compression 600, spacing 20 and visibility 600; then the parameters arrive; then they are removed. Asserts: 300 and 600 are restored, spacing is `UseDefault`, visibility is 1000.
  - The design text added for S-P3-1 (Stack Parameters, Records, Open Question 3) agrees with this test and with the generated docs ("restores AppKit's default (never detached)").
- **Design text added for S-P3-3:** "The size constraints are required (priority 1000)". This matches `_SIZE_PRIORITY = 1000.0` (`placement.py:481`).
- **`AppKitA1ContractChecks.md`:** "Planned Seams (Not Proved)" becomes "(Proved)", citing the Safety review. This follows plan L3.4's rule. I checked the core call sites in round 1, and they match the rows. The proof itself belongs to the Safety axis; I did not re-derive it.
- **Review records added:** the prompts, both round-1 reports and RemPlan 1. These are filing only.

**New architectural root cause:** none. No new public names, parameters or defaults. The surface changes only in docstrings.

## 0. Common check: problem, necessity and authorized scope

- The requested outcome is unchanged: the L0 to L3 family, plus the authorized core `doc` field.
- P2-1 is resolved by the owner's verbatim decision. Option (a) is recorded as a follow-up, not implemented, which is correct: discovery does not authorize implementation.
- The patch touches only `pyrolyze-appkit` documents, catalog `doc` strings, the generator heading, the regenerated output and tests. No core change and no new prerequisite.
- RemPlan's process step 3 applies the patch to the live tree "together with" the uncommitted demo/catalog work, regenerating both. That step is outside this tuple. Note for the lane owner: the GO covers the patch on `b48ee05` only, not the combined regeneration.

## 1. Surface: changed text read cold

**What I read cold:** `facade.pyi` for `row`, `column` and `text`. First-day walkthrough redone from the docs alone:

- The selector heading now says how to apply the parameters: `mount(mounts.views(...))`.
- The constants are reachable by their module path.
- `stretch` states that it must be an integer and sets hugging, and that a lone weighted editor needs a weighted or size-held sibling.
- Removing a size limit is documented as `None`, and leaving the prop out is documented as keeping the value.
- No point in the walkthrough required a guess.

**Minor wording, not findings:**

- "weight every expanding child or give it size props": "it" refers back to the unweighted sibling, which is slightly ambiguous.
- "The constraint is required" uses Auto Layout jargon that a cold reader could take as "this prop is mandatory". "required priority" would be clearer.
- "None, or leaving it out, leaves it unmanaged; removing a value restores…" is accurate, but the two halves sit close together.

## 2. Findings (all P3, non-blocking)

### Residual 1 (P3-4 remainder): the design status block contradicts itself about changes since the accepted hash

- **Location:** `AppKitLayoutMountsDesign.md`, Status block.
- **The contradiction:**
  - Line 7 still says "Only this status block changed after that hash."
  - Lines 13-16 then say the text changed since that hash through the amendment and remediation 1.
  - That later list also leaves out the L0.1 fold and the L2-era corrections recorded in plan lines 177-183 and 212-216. Those corrections were: `dispose`/`dispose_all` named as AppKit's own methods; re-check N-1 to N-3; the L2.1 finding on create-time selectors.
- **Impact:** an auditor cannot tell from the status which edits came after acceptance.
- **Correction:** scope line 7 to the time of acceptance ("At acceptance, only…"), and list all post-acceptance revisions: L0.1, the L2 corrections, the amendment and remediation 1.
- **Test:** none; this is a document fix.

### Residual 2 (P3-6(b) remainder): the backend checkpoint pointer promised in RemPlan 1 is missing

- **Location:** `AppKitNativeBackendPlan-Checkpoint.md`, which is not in the patch.
- **The gap:** RemPlan C-P3-6 says "the backend checkpoint gains a one-line pointer". A grep for `A3` or "layout mounts" in that file finds nothing.
- **Impact:** someone reading A3's status from the backend checkpoint will not find the offered evidence. The family checkpoint does have the paragraph.
- **Correction:** add the one line, or amend RemPlan to drop it.
- **Test:** none; this is a document fix.

### Observation (not a finding)

The checkpoint's command still reads `PYTHONPATH=src:../pyrolyze`. It works only because the venv installs core as editable, which the checkpoint states. On this machine the live core is at `988395f` and clean, so the result stands.

## 3. Test results (patched copy, mandated command)

- **Total:** 349 passed, 1 xfailed (strict, the core docstring gap), 0 skipped, 63.8 s.
- **Native-gated:** 179 passed, 0 skipped. 146 of them are in `test_layout_mounts_*`, which includes the 4 new native tests.
- **Source-only:** 170 passed, 1 strict xfail.
- These match the lane owner's numbers and the checkpoint's table.

**Probe outputs:** `rem1_suite.txt` and `rem1_probes.txt`. The probe scripts are unchanged from round 1: `walkthrough.py`, `single_stretch.py`, `omission.py` and `split_plugin.py`.

## Verdict

**GO.** P2-1 is closed by option (b), as the owner decided, with native closure tests in both modes. P3-1, P3-2, P3-3 and P3-5 are closed. P3-4 and P3-6 are closed apart from the two text leftovers in section 2, which are not blocking. No new architectural root cause.
