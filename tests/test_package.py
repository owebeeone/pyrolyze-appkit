import sys
import os
from pathlib import Path
import subprocess


def test_package_import_does_not_load_native_frameworks() -> None:
    before = set(sys.modules)

    import pyrolyze_appkit

    assert pyrolyze_appkit.__version__ == "0.0.0+backends.split"
    assert not ({"AppKit", "Cocoa", "objc"} & (set(sys.modules) - before))


def test_fresh_process_import_stays_native_cold():
    result = subprocess.run(
        [sys.executable, '-c', "import sys; import pyrolyze_appkit; assert not ({'AppKit', 'Cocoa', 'objc'} & set(sys.modules))"],
        env={**os.environ, 'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src')},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr
