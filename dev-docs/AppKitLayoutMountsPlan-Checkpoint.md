# AppKit Layout Mounts Family Checkpoint

Status: **L0 to L3.3 implemented; family acceptance review not yet run.** This
records the implementation evidence for the
[family plan](AppKitLayoutMountsPlan.md). It is not acceptance: the plan's
dual review, with the Surface section, is still the gate, and so is the A1
seam-map review of the two new override points.

## Revision And Environment

| Item | Value |
| --- | --- |
| `pyrolyze-appkit` | `737144d` (L2) plus the uncommitted L3 changes this checkpoint describes |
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

Result: 345 passed, 1 xfailed (strict; see below), no skips. Core's own
suite, run from `pyrolyze` before the 0.1.3 release: 1540 passed, 7 skipped.
Source-only and native results are not separated by marker; every native test
ran with a real AppKit, headless, with no window ordered on screen. No visible
GUI check was run.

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

## Next Gate

1. The A1 seam-map review covering `_resolve_child_mount` and
   `direct_remount_node`.
2. The family's dual review (Consistency with the Surface section, and
   Safety), against a committed tuple.
