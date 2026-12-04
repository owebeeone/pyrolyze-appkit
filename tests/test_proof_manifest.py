import inspect
import os
from pathlib import Path
import subprocess
import sys

from pyrolyze.api import MISSING
from pyrolyze.backends.model import ChildPolicy, EventPayloadPolicy, PropMode


def test_bounded_role_descriptors_and_signatures():
    from pyrolyze_appkit._proof_manifest import proof_signatures, proof_specs, proof_window_spec

    specs = proof_specs()
    signatures = proof_signatures()
    assert set(specs) == {'view', 'row', 'column', 'button', 'toggle', 'label', 'text'}
    assert set(signatures) == set(specs) | {'window'}
    assert specs['view'].child_policy is ChildPolicy.SINGLE
    assert specs['view'].mount_points['views'].max_children == 1
    for kind in ('row', 'column'):
        assert specs[kind].mounted_type_name == 'AppKit.NSStackView'
        assert specs[kind].child_policy is ChildPolicy.ORDERED
        assert specs[kind].props['spacing'].mode is PropMode.CREATE_UPDATE
    assert specs['toggle'].props['checked'].annotation.expr == 'bool'
    assert specs['toggle'].events['on_toggle'].payload_policy is EventPayloadPolicy.FIRST_ARG
    assert not specs['label'].events
    assert specs['text'].events['on_edit'].payload_policy is EventPayloadPolicy.FIRST_ARG
    window = proof_window_spec()
    assert window.mounted_type_name == 'AppKit.NSWindow'
    assert window.props['title'].mode is PropMode.CREATE_ONLY
    assert tuple(window.constructor_params) == ('contentRect', 'styleMask', 'backing', 'defer')
    assert window.mount_points['content'].min_children == 1
    assert window.mount_points['content'].max_children == 1
    for kind, signature in signatures.items():
        assert all(p.kind is inspect.Parameter.KEYWORD_ONLY for p in signature.parameters.values())
        if kind != 'window':
            assert signature.parameters['frame'].default is MISSING
    assert signatures['toggle'].parameters['checked'].default is MISSING
    assert signatures['toggle'].parameters['on_toggle'].default is MISSING
    assert signatures['window'].parameters['title'].default == ''


def test_manifest_import_is_native_cold():
    result = subprocess.run(
        [sys.executable, '-c',
         "import sys; from pyrolyze_appkit._proof_manifest import proof_specs, proof_signatures, proof_window_spec; "
         "proof_specs(); proof_signatures(); proof_window_spec(); "
         "assert not ({'AppKit', 'Cocoa', 'objc'} & set(sys.modules))"],
        env={**os.environ, 'PYTHONPATH': str(Path(__file__).resolve().parents[1] / 'src')},
        capture_output=True, text=True,
    )
    assert result.returncode == 0, result.stderr


def test_compiler_preserves_authored_role_signatures_and_owns_bodies():
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit._proof_manifest import proof_signatures, proof_specs

    namespace = load_transformed_namespace(Path('tests/fixtures/native_form.py').read_text(),
                                           module_name='appkit_proof.signatures')
    signatures = proof_signatures()
    for kind in proof_specs():
        author = namespace[kind]
        assert inspect.signature(author) == signatures[kind]
        body = inspect.signature(author._pyrolyze_meta._func)
        assert tuple(body.parameters)[:2] == ('__pyr_ctx', '__pyr_dirty_state')
        assert tuple(body.parameters)[2:] == tuple(signatures[kind].parameters)
    assert 'window' not in namespace
