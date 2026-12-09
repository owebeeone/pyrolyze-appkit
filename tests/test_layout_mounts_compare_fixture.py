"""L3.3: the file compare layout from the design's Author View, as a fixture.

``tests/fixtures/compare_layout.py`` is an authored ``#@pyrolyze`` source: an
``AK.row(spacing=0)`` holding two text editors, each under
``mount(AK.mounts.views(stretch=1))``, and a plain ``AK.view`` gutter held at
46 points by ``min_width``/``max_width`` between them. It is mounted through the
normal host (``mount_root``) and the live AppKit frames are read: the editors
share the free width equally and the gutter stays 46 points, across rerenders
that change the editor text and across a resize of the window's content.
Transactional runs in this process; Direct runs the same scenario in a
subprocess with ``PYROLYZE_RUNTIME_MODE=direct``.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="native AppKit")


_FIXTURE = Path(__file__).parent / "fixtures" / "compare_layout.py"
_IDENTIFIER = "pyrolyze.stack.stretch"
_GUTTER = 46.0
_HEIGHT = 120.0
# Frames are laid out on the backing scale; tolerate sub-point rounding.
_TOLERANCE = 0.5


def _mount(ctrl, path_name):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(
        _FIXTURE.read_text(),
        module_name=f"tests.fixtures.compare_layout_{path_name}",
        filename="compare_layout.py",
    )
    errors = []
    root = mount_root(namespace["app"], ctrl, post=lambda callback: callback(), report_error=errors.append)
    return root, errors


def _stretch_constraints(view):
    return [
        constraint
        for constraint in view.constraints()
        if constraint.identifier() is not None and str(constraint.identifier()) == _IDENTIFIER
    ]


class _Compare:
    def __init__(self, direct, path_name):
        from pyrolyze.runtime import DirectRenderContext, RenderContext

        self.ctrl = {"initial": ("left", "right")}
        self.root, self.errors = _mount(self.ctrl, path_name)
        assert isinstance(self.root.context, DirectRenderContext if direct else RenderContext)
        self.width = 600.0
        self.layout()
        self.row = self.root.view
        arranged = list(self.row.arrangedSubviews())
        assert len(arranged) == 3
        self.left, self.gutter, self.right = arranged

    def layout(self, width=None):
        assert self.errors == []
        if width is not None:
            self.width = width
        window = self.root.host.window
        window.setContentSize_((self.width, _HEIGHT))
        window.contentView().layoutSubtreeIfNeeded()
        self.root.view.layoutSubtreeIfNeeded()

    def render(self, left, right):
        self.ctrl["set"]((left, right))
        assert self.errors == []
        self.layout()

    def check_identity(self):
        """The row and its three arranged children are the retained natives."""
        assert self.root.view is self.row
        arranged = list(self.row.arrangedSubviews())
        assert len(arranged) == 3
        assert all(
            got is want for got, want in zip(arranged, (self.left, self.gutter, self.right), strict=True)
        )

    def check_kinds(self):
        from AppKit import NSStackView, NSTextField, NSView

        assert isinstance(self.row, NSStackView)
        assert self.row.orientation() == 0  # horizontal
        assert self.row.spacing() == 0.0
        assert isinstance(self.left, NSTextField) and isinstance(self.right, NSTextField)
        assert type(self.gutter) is not NSTextField and isinstance(self.gutter, NSView)

    def check_texts(self, left, right):
        assert str(self.left.stringValue()) == left
        assert str(self.right.stringValue()) == right

    def check_widths(self):
        """Editors share ``width - 46`` equally; the gutter is 46; all span the row."""
        editor = (self.width - _GUTTER) / 2
        widths = [view.frame().size.width for view in (self.left, self.gutter, self.right)]
        expected = [editor, _GUTTER, editor]
        assert all(abs(got - want) <= _TOLERANCE for got, want in zip(widths, expected, strict=True)), (
            self.width,
            widths,
            expected,
        )
        assert abs(self.row.frame().size.width - self.width) <= _TOLERANCE
        # Laid out left to right, edge to edge (spacing 0), inside the row.
        xs = [view.frame().origin.x for view in (self.left, self.gutter, self.right)]
        assert abs(xs[0]) <= _TOLERANCE
        assert abs(xs[1] - widths[0]) <= _TOLERANCE
        assert abs(xs[2] - (widths[0] + widths[1])) <= _TOLERANCE
        assert xs[2] + widths[2] <= self.width + _TOLERANCE
        # Both halves of the gutter's min_width=max_width=46 are enforced by
        # backend constraints, not by a lucky resolution of an ambiguous layout.
        sizes = {str(c.identifier()): c.constant() for c in self.gutter.constraints()
                 if c.isActive() and str(c.identifier() or '').startswith('pyrolyze.size.')}
        assert sizes == {'pyrolyze.size.min_width': _GUTTER, 'pyrolyze.size.max_width': _GUTTER}, sizes

    def stretch_constraints(self):
        installed = _stretch_constraints(self.row)
        assert installed, "the two weighted editors must be tied by a stretch constraint"
        assert all(constraint.isActive() for constraint in installed)
        return installed

    def close(self, held):
        self.root.close()
        assert self.errors == []
        assert len(self.root.host.engine.stack_layouts) == 0
        assert not any(constraint.isActive() for constraint in held)


def run_compare(direct: bool) -> None:
    scene = _Compare(direct, "direct" if direct else "transactional")
    held = []
    try:
        scene.check_kinds()
        scene.check_texts("left", "right")

        # 600 wide: 277 / 46 / 277.
        assert scene.width == 600.0
        scene.check_widths()
        first = scene.stretch_constraints()
        held += first

        # Rerenders that change the editor text keep every native and the layout,
        # including texts of different lengths.
        scene.render("a longer left side text", "r")
        scene.check_identity()
        scene.check_texts("a longer left side text", "r")
        scene.check_widths()
        assert scene.stretch_constraints() == first

        scene.render("", "the right side changed as well")
        scene.check_identity()
        scene.check_texts("", "the right side changed as well")
        scene.check_widths()
        assert scene.stretch_constraints() == first

        # Resize the content to 800 wide: 377 / 46 / 377.
        scene.layout(800.0)
        scene.check_identity()
        scene.check_widths()

        # A rerender after the resize keeps the resized layout.
        scene.render("after resize", "after resize too")
        scene.check_identity()
        scene.check_texts("after resize", "after resize too")
        scene.check_widths()

        # Back down to 600 wide: 277 / 46 / 277 again.
        scene.layout(600.0)
        scene.check_identity()
        scene.check_widths()
        held += scene.stretch_constraints()
    finally:
        scene.close(held)


def _run_direct(call: str) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        import test_layout_mounts_compare_fixture as scenarios
        scenarios.{call}
    """
    proc = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Direct Mode subprocess failed (rc={proc.returncode})\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )


def test_fixture_is_authored_pyrolyze_source():
    source = _FIXTURE.read_text()
    assert source.splitlines()[0] == "#@pyrolyze"
    assert "AK.row(spacing=0)" in source
    assert source.count("mount(AK.mounts.views(stretch=1))") == 2


def test_transactional_compare_layout():
    run_compare(direct=False)


def test_direct_compare_layout():
    _run_direct("run_compare(direct=True)")
