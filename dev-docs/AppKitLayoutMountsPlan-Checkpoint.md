# AppKit Layout Mounts Family Checkpoint

Status: **accepted at `pyrolyze-appkit` `b48ee05` plus remediation 1 (patch
sha256 `b551ff6491fd9fe2c764d74d0a20db64f1e4d9884d38b02473348f47470a0fd2`),
core `pyrolyze` `988395f`, after
[Consistency re-verdict](AppKitLayoutMountsPlan-ReviewConsistency-1.md) and
[Safety re-verdict](AppKitLayoutMountsPlan-ReviewSafety-1.md) both reported
GO on that revision; this accepts the layout mounts family (plan L0 to L3)
only.** Two review rounds were used (round 1, then one remediation round).
After the GO, only text changed: the filing of the reports (absolute paths
redacted), this status block, and the three non-blocking P3 leftovers of the
re-verdicts (design status history, the backend checkpoint pointer, path
redaction). This records the implementation evidence for the
[family plan](AppKitLayoutMountsPlan.md). Round 1 of the plan's dual review
reported:

- [Consistency, with the Surface section](AppKitLayoutMountsPlan-ReviewConsistency.md):
  NO-GO on one P2 (a single weighted child does not hold unweighted siblings
  without an intrinsic size), six P3s.
- [Safety](AppKitLayoutMountsPlan-ReviewSafety.md): GO, four P3s. Its A1
  seam-map review proved every Planned Seams row.

The owner chose to resolve the P2 by documenting the limitation.
[Remediation plan 1](AppKitLayoutMountsPlan-RemPlan-1.md) merged every finding
into one patch on `b48ee05`. The same two reviewers re-verdicted it: both GO,
every prior finding closed, no new architectural root cause.

**Defects by discovery phase.** Implementation checks (L0 to L3): one test
defect (L2.5 nested remount), fixed in its step. Family review: one P2 (single
weighted child, documented as a limitation by owner decision; the engine rule
is design Findings item 6) and nine P3s, all documentation except the
spacing/visibility restore rule, which was documented rather than changed.
No escaped defects are known.

## Revision And Environment

| Item | Value |
| --- | --- |
| `pyrolyze-appkit` | `b48ee05` (L0 to L3), plus the remediation 1 patch |
| core `pyrolyze` | `988395f`, release 0.1.3 (adds the `doc` field), unchanged by this family |
| macOS | 26.6.2, arm64 |
| Python | 3.12.12 |
| PyObjC | 13.1 (the design's earlier native facts used 12.2.2) |

The member's `.venv` installs core, Grip and YIDL editable from this
workspace. It is not committed.

## Commands And Results

From this repository:

```sh
PYTHONPATH=src:../pyrolyze .venv/bin/python -m pytest -q
```

Results are split by marker, as the backend plan requires. A test is native
when it carries a `skipif` for non-darwin platforms; off macOS every native
test skips and none of them counts.

| Revision | Native-gated | Source-only | Total |
| --- | --- | --- | --- |
| `b48ee05` | 175 passed, 0 skipped (142 in the family's `test_layout_mounts_*` files) | 170 passed, 1 xfailed (strict; see below) | 345 passed, 1 xfailed |
| `b48ee05` plus remediation 1 | 179 passed, 0 skipped (146 in the family's files) | 170 passed, 1 xfailed | 349 passed, 1 xfailed |

Core's own suite, run from `pyrolyze` before the 0.1.3 release: 1540 passed,
7 skipped. Every native test ran with a real AppKit, headless, with no window
ordered on screen. No visible GUI check was run.

## Steps

| Step | Tests | Result |
| --- | --- | --- |
| L1.1 to L1.3 | `test_layout_constants.py`, `test_placement_validation.py`, generation tests | pass |
| L2.1 | `test_layout_mounts_validation.py` | pass |
| L2.2 | `test_layout_mounts_stack_values.py` | pass |
| L2.3 | `test_layout_mounts_size_props.py` | pass |
| L2.4 | `test_layout_mounts_stretch.py` | pass |
| L2.5 | `test_layout_mounts_remount.py` | pass after one fix round |
| L3.0 | generation and manifest tests | pass; docstrings in the group modules and `facade.pyi` |
| L3.1 | `test_layout_mounts_acceptance.py` | pass; answers the design's Open Questions |
| L3.2 | `test_layout_mounts_teardown.py` | pass |
| L3.3 | `test_layout_mounts_compare_fixture.py`, `fixtures/compare_layout.py` | pass: 277/46/277 at 600, 377/46/377 at 800 |

Each step had an implementer and a separate read-only checker. L3.1 to L3.3
were test-only; they found no defect in the AppKit implementation.

## Findings

**Core: the compiler drops a `@pyrolyze` function's docstring from the public
callable.** The rewrite moves the docstring into the private transformed body,
so `inspect.getdoc` and `help()` on a generated method return nothing. Editors
and type checkers still show the docs, because they read `facade.pyi`. A strict
xfail (`test_generated_method_docstring_is_visible_through_inspect`) records
the gap and will fail once core keeps docstrings. Suggested follow-up: a core
fix in the function rewrite, with its own release. Not part of this family.

**Known limitations, within the design:**

- After a failed `dispose`, `dispose_all` clears that view's size record, but
  its constraints can stay active. The design requires only that records are
  cleared.
- A weighted child disposed outside an apply leaves its stack record dirty,
  with the remaining siblings' weight constraint active, until the stack's
  next apply or disposal.
- In both modes step 6, not disposal, deactivates a removed child's size
  constraints, because the parent's apply runs before disposal. A test pins
  that order.

**Test gaps the checkers accepted:**

- Column containment cannot fail at a high weight priority with one-line
  labels, because their natural heights are equal. The row case covers the
  hazard.
- No test fails if the stretch rebuild ignores the dirty flag while the
  weighted pairs are unchanged.
- Two teardown tests drive private engine methods directly, so they depend on
  those signatures.

**A3 evidence.** A3 has no recorded acceptance. Following the plan ("Where
This Family Fits"), the family's placement tests (`test_layout_mounts_stack_values.py`,
`test_layout_mounts_stretch.py`, `test_layout_mounts_acceptance.py`) are
offered as A3 evidence; they are not counted as A3 acceptance.

## Next Gate

1. Done: the A1 seam-map review, folded into the round-1 Safety review, proved
   the Planned Seams rows; `AppKitA1ContractChecks.md` records that.
2. Done: the re-verdicts of remediation 1, both GO. The family is accepted.

Follow-ups, none started: the core docstring fix (above); design Findings
item 6 (a backend rule for a single weighted child); the remaining items in
the design's Findings.
