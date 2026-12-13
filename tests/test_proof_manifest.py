import inspect
import os
from pathlib import Path
import subprocess
import sys

from pyrolyze.api import MISSING
from pyrolyze.backends.model import ChildPolicy, EventPayloadPolicy, PropMode

# The A1 role kinds; the demo catalog kinds are pinned in test_catalog_demo_kinds.py.
_A1_KINDS = {'view', 'row', 'column', 'grid', 'button', 'toggle', 'label', 'text'}
_DEMO_KINDS = {'box', 'code_view', 'color_well', 'date_picker', 'level', 'paragraph', 'path_control',
               'popup', 'progress', 'segmented', 'slider', 'stepper', 'switch', 'token_field'}


def test_bounded_role_descriptors_and_signatures():
    from pyrolyze_appkit._proof_manifest import proof_signatures, proof_specs, proof_window_spec

    specs = proof_specs()
    signatures = proof_signatures()
    assert set(specs) == _A1_KINDS | _DEMO_KINDS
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
    for kind in _A1_KINDS:
        author = namespace[kind]
        assert inspect.signature(author) == signatures[kind]
        body = inspect.signature(author._pyrolyze_meta._func)
        assert tuple(body.parameters)[:2] == ('__pyr_ctx', '__pyr_dirty_state')
        assert tuple(body.parameters)[2:] == tuple(signatures[kind].parameters)
    assert 'window' not in namespace


_SIZE_PROPS = ('min_width', 'max_width', 'min_height', 'max_height')
_STACK_PARAMS = (('stretch', 'int | None'), ('hugging', 'float | None'), ('compression', 'float | None'),
                 ('spacing_after', 'float | None'), ('visibility', 'float | None'))


def test_every_view_kind_has_setterless_size_props():
    from pyrolyze_appkit._proof_manifest import proof_signatures, proof_specs

    signatures = proof_signatures()
    for kind, spec in proof_specs().items():
        for name in _SIZE_PROPS:
            prop = spec.props[name]
            assert prop.mode is PropMode.CREATE_UPDATE
            assert prop.annotation.expr == 'float | None'
            assert (prop.setter_kind, prop.setter_name, prop.getter_kind, prop.constructor_name) == (None,) * 4
            assert name not in spec.constructor_params
            parameter = signatures[kind].parameters[name]
            assert parameter.default is MISSING
            assert parameter.annotation == 'float | None | MissingType'
    assert not set(_SIZE_PROPS) & set(signatures['window'].parameters)


def test_stack_views_mount_point_carries_unkeyed_optional_params():
    from pyrolyze_appkit._proof_manifest import proof_specs

    specs = proof_specs()
    for kind in ('row', 'column'):
        params = specs[kind].mount_points['views'].params
        assert tuple((p.name, p.annotation.expr) for p in params) == _STACK_PARAMS
        assert all(p.keyed is False and p.default_repr == 'None' for p in params)
        assert specs[kind].mount_points['views'].instance_key({}) == ('views',)
    assert specs['view'].mount_points['views'].params == ()


def test_core_selector_check_accepts_omitted_and_rejects_unknown_views_params():
    from pyrolyze.backends.mountable_engine import MountableEngine
    from pyrolyze_appkit._proof_manifest import proof_specs

    check = MountableEngine._selector_values_satisfy_mount_point
    specs = proof_specs()
    stack = specs['row'].mount_points['views']
    assert check(None, stack, {})
    assert check(None, stack, {'stretch': 1, 'hugging': None})
    assert check(None, stack, dict.fromkeys(name for name, _ in _STACK_PARAMS))
    assert not check(None, stack, {'stretch': 1, 'weight': 2})
    assert not check(None, stack, {'strech': 1})
    assert check(None, specs['view'].mount_points['views'], {})
    assert not check(None, specs['view'].mount_points['views'], {'stretch': 1})


def test_core_prop_application_skips_setterless_size_props():
    from pyrolyze.backends.mountable_engine import MountableEngine
    from pyrolyze_appkit._proof_manifest import proof_specs

    applied = []

    class Probe:
        def _apply_props(self, mountable, pending):
            applied.append(tuple(prop.name for prop, _ in pending))

    spec = proof_specs()['row']
    sizes = dict.fromkeys(_SIZE_PROPS, 10.0)
    MountableEngine._apply_mount_props(Probe(), object(), spec, sizes)
    MountableEngine._apply_changed_props(Probe(), object(), spec, {**sizes, 'spacing': 4.0})
    assert applied == [(), ('spacing',)]


def test_size_props_and_stack_params_carry_author_docs():
    from pyrolyze_appkit._proof_manifest import proof_specs

    for kind, spec in proof_specs().items():
        for name in ('min_width', 'max_width', 'min_height', 'max_height'):
            doc = spec.props[name].doc
            bound, axis = name.split('_')
            assert doc.startswith(f"{'Minimum' if bound == 'min' else 'Maximum'} {axis} in points.")
            assert 'row or column' in doc and doc.endswith('None removes the constraint.')
            assert '0 or more; a minimum may not exceed the maximum. Unset by default.' in doc
            assert 'Leaving the prop out of a later render keeps the current value' in doc
            assert 'larger than the window' in doc and 'not checked' in doc
        if kind in _A1_KINDS:
            # The A1 role props stay undocumented; button's later 'enabled' carries a note.
            assert all(prop.doc is None for name, prop in spec.props.items()
                       if 'width' not in name and 'height' not in name and name not in ('enabled', 'motion', 'background', 'columns') and not (kind == 'grid' and name == 'spacing'))
        else:
            assert spec.props['frame'].doc is None
            assert all(prop.doc and '\n' not in prop.doc for name, prop in spec.props.items() if name != 'frame')
    for kind in ('row', 'column'):
        params = proof_specs()[kind].mount_points['views'].params
        assert all(p.doc and '\n' not in p.doc for p in params)
        assert {p.name for p in params if 'None' in p.doc} == {p.name for p in params}
        phrases = {'stretch': 'not weighted', 'hugging': 'growing', 'compression': 'shrinking',
                   'spacing_after': 'next', 'visibility': 'detaches'}
        assert all(phrases[p.name] in p.doc for p in params)
        docs = {p.name: p.doc for p in params}
        valid = {'stretch': 'An integer of 0 or more', 'hugging': '1 to 1000', 'compression': '1 to 1000',
                 'spacing_after': 'A finite number of 0 or more', 'visibility': '0 to 1000'}
        assert all(docs[name].startswith(rule) for name, rule in valid.items())
        assert 'axis hugging to 1 unless hugging is given' in docs['stretch']
        assert 'keeps its size only if it has an intrinsic size' in docs['stretch']
        assert 'weight every expanding child or give it size props' in docs['stretch']
        assert all('overwriting any change made since' in doc for name, doc in docs.items() if name != 'stretch')
        assert all('restores what the child had before' in docs[name] for name in ('hugging', 'compression'))
        assert all("restores AppKit's default" in docs[name] for name in ('spacing_after', 'visibility'))
        assert all('pyrolyze_appkit.layout.LayoutPriority' in docs[name] for name in ('hugging', 'compression'))
        assert 'pyrolyze_appkit.layout.VisibilityPriority' in docs['visibility']
