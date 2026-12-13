"""Generated motion roles and native placement in both rendering modes."""
import inspect
import os
import subprocess
import sys

import pytest

from pyrolyze_appkit.generated_library import AppKitUiLibrary as UI


def test_motion_catalog():
    assert 'grid' in UI.WIDGET_SPECS
    for kind, spec in UI.WIDGET_SPECS.items():
        params = inspect.signature(getattr(UI, kind)).parameters
        assert params['motion'].kind is inspect.Parameter.KEYWORD_ONLY
        assert 'Motion' in params['motion'].annotation
        assert spec.props['motion'].annotation.value
        assert 'background' in params


@pytest.mark.skipif(sys.platform != 'darwin', reason='AppKit')
@pytest.mark.parametrize('mode', ['transactional', 'direct'])
def test_native_motion(mode):
    subprocess.run([sys.executable, '-c', 'import pyrolyze; import motion_scene; motion_scene.run()'],
                   cwd=os.path.dirname(__file__), check=True, timeout=45,
                   env=dict(os.environ, PYROLYZE_RUNTIME_MODE=mode))
