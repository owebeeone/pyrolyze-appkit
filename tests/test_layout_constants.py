import os
from pathlib import Path
import subprocess
import sys

import pytest

from pyrolyze_appkit.layout import LayoutPriority, VisibilityPriority


@pytest.mark.parametrize(('owner', 'name', 'value'), [
    (LayoutPriority, 'required', 1000.0),
    (LayoutPriority, 'high', 750.0),
    (LayoutPriority, 'drag_cannot_resize_window', 490.0),
    (LayoutPriority, 'low', 250.0),
    (VisibilityPriority, 'must_hold', 1000.0),
    (VisibilityPriority, 'detach_only_if_necessary', 900.0),
    (VisibilityPriority, 'not_visible', 0.0),
])
def test_priority_constants_are_plain_floats(owner, name, value) -> None:
    constant = getattr(owner, name)

    assert type(constant) is float
    assert constant == value


def test_module_exports_both_priority_domains() -> None:
    import pyrolyze_appkit.layout as layout

    assert set(layout.__all__) == {'LayoutPriority', 'VisibilityPriority'}
    assert LayoutPriority.__doc__ and VisibilityPriority.__doc__


def test_fresh_process_layout_import_stays_native_cold() -> None:
    result = subprocess.run(
        [sys.executable, '-c',
         "import sys; import pyrolyze_appkit.layout; "
         "assert not ({'AppKit', 'Cocoa', 'objc'} & set(sys.modules))"],
        env={**os.environ, 'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src')},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
