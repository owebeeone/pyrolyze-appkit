import ast
import importlib
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys

import pytest

from pyrolyze.compiler import load_transformed_namespace
from pyrolyze.import_hook import PyRolyzeFinder
from pyrolyze.runtime import RenderContext, dirtyof
validate_generation = pytest.importorskip(
    'pyrolyze_tools.generated_library_publication',
    reason='offline generation requires the core pyrolyze_tools package on PYTHONPATH',
).validate_generation
from pyrolyze_appkit._curated_generation import generate_curated_sources, write_curated_library
from pyrolyze_appkit import _curated_generation
from pyrolyze_appkit._proof_manifest import MOUNT_NOTES, proof_signatures, proof_specs


@pytest.fixture
def generated_package(tmp_path, monkeypatch):
    package = 'appkit_group_fixture'
    root = tmp_path / package
    write_curated_library(root, maximum_kinds=2)
    monkeypatch.syspath_prepend(str(tmp_path))
    monkeypatch.setattr(sys, 'meta_path', [PyRolyzeFinder(), *sys.meta_path])
    try:
        yield package, root
    finally:
        for name in tuple(sys.modules):
            if name == package or name.startswith(package + '.'):
                sys.modules.pop(name, None)


def test_role_generation_is_deterministic_bounded_and_plain_source(tmp_path):
    first = generate_curated_sources(maximum_kinds=2)
    assert first == generate_curated_sources(maximum_kinds=2)
    root = tmp_path / 'generated'
    write_curated_library(root, maximum_kinds=2)
    assert first == {path.name: path.read_text() for path in root.iterdir()}
    assert len(validate_generation(root)) == 64
    inventory = json.loads(first['inventory.json'])
    assert set(inventory['files']) == set(first) - {'inventory.json'}
    for name, source in first.items():
        if not name.startswith('family_'):
            continue
        assert source.splitlines()[0] == '#@pyrolyze'
        assert '__pyr_' not in source
        tree = ast.parse(source)
        methods = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)]
        assert 1 <= len(methods) <= 2
    larger = generate_curated_sources(maximum_kinds=3)
    assert json.loads(larger['inventory.json'])['generation'] != inventory['generation']


def test_existing_loader_keeps_role_identity_sparse_and_compiler_owned(generated_package):
    package, _ = generated_package
    index = importlib.import_module(package + '.index')
    facade = importlib.import_module(package + '.facade').AppKitA1UiLibrary
    assert set(index.ENTRIES) == set(proof_specs())
    assert 'window' not in index.ENTRIES
    assert set(facade.WIDGET_SPECS) == set(index.ENTRIES)
    assert not any(package + '.' + entry.module_name in sys.modules for entry in index.ENTRIES.values())
    assert facade.button.__self__ is facade
    assert facade.button._pyrolyze_meta is not None
    assert inspect.signature(facade.button) == proof_signatures()['button']
    loaded = {name for name in sys.modules if name.startswith(package + '.family_')}
    assert loaded == {package + '.' + index.ENTRIES['button'].module_name}
    assert set(facade._lazy_catalog._specs) == {'button', 'toggle'}
    assert facade.WIDGET_SPECS['button'].mounted_type_name == facade.WIDGET_SPECS['toggle'].mounted_type_name
    namespace = load_transformed_namespace(
        f'from {package}.facade import AppKitA1UiLibrary as Widgets\n'
        'from pyrolyze.api import pyrolyze\n'
        '@pyrolyze\n'
        'def panel(value, checked):\n'
        '    with Widgets.view():\n'
        '        with Widgets.column():\n'
        '            with Widgets.row(spacing=0):\n'
        '                Widgets.button(title=value)\n'
        '                Widgets.toggle(checked=checked)\n'
        '            Widgets.label(value=value)\n'
        '            Widgets.text(value=value)\n',
        module_name='appkit_group_fixture_panel',
    )
    context = RenderContext()
    try:
        namespace['panel']._pyrolyze_meta._func(context, dirtyof(value=True, checked=True), '', False)
        root, = context.committed_ui()
        column, = root.children
        row, label, text = column.children
        button, toggle = row.children
        assert (root.kind, column.kind, row.kind, button.kind, toggle.kind, label.kind, text.kind) == (
            'view', 'column', 'row', 'button', 'toggle', 'label', 'text')
        assert row.props['spacing'] == 0
        assert button.props['title'] == label.props['value'] == text.props['value'] == ''
        assert toggle.props['checked'] is False
        for kind, spec in proof_specs().items():
            assert facade.WIDGET_SPECS[kind] == spec
            assert inspect.signature(getattr(facade, kind)) == proof_signatures()[kind]
        assert facade.WIDGET_SPECS['row'].mounted_type_name == facade.WIDGET_SPECS['column'].mounted_type_name
        assert facade.WIDGET_SPECS['label'].mounted_type_name == facade.WIDGET_SPECS['text'].mounted_type_name
    finally:
        context.close_app_contexts()


@pytest.mark.parametrize('fault', (
    "AppKitA1UiLibrary.WIDGET_SPECS = {'button': AppKitA1UiLibrary.WIDGET_SPECS['button']}",
    "AppKitA1UiLibrary.UI_INTERFACE = UiInterface('broken', None, frozendict(button=UiInterfaceEntry('button', 'button'), toggle=UiInterfaceEntry('toggle', 'text')))",
    'AppKitA1UiLibrary.toggle = classmethod(lambda cls: None)',
    "GENERATION = '0' * 64",
))
def test_invalid_sibling_is_not_partially_published(generated_package, fault):
    package, root = generated_package
    index = importlib.import_module(package + '.index')
    path = root / (index.ENTRIES['button'].module_name + '.py')
    path.write_text(path.read_text() + '\n' + fault + '\n')
    facade = importlib.import_module(package + '.facade').AppKitA1UiLibrary
    for name in ('button', 'toggle', 'button'):
        with pytest.raises(RuntimeError, match='invalid generated group'):
            getattr(facade, name)
        assert facade._lazy_catalog._specs == facade._lazy_catalog._callables == {}
        assert 'button' not in vars(facade) and 'toggle' not in vars(facade)
    assert facade.text._pyrolyze_meta is not None


@pytest.mark.parametrize('damage', ('pending', 'missing', 'modified'))
def test_existing_generation_admission_rejects_damaged_staging(generated_package, damage):
    package, root = generated_package
    if damage == 'pending':
        (root.parent / ('.' + root.name + '.promotion.json')).write_text('{}')
        expected = RuntimeError
    elif damage == 'missing':
        next(root.glob('family_*.py')).unlink()
        expected = ValueError
    else:
        path = root / 'facade.pyi'
        path.write_text(path.read_text() + '\n# changed\n')
        expected = ValueError
    from pyrolyze_tools.generated_library_publication import require_admitted_generation
    with pytest.raises(expected):
        require_admitted_generation(root)
    if damage != 'modified':
        with pytest.raises(expected):
            importlib.import_module(package + '.facade')


def test_generated_sources_and_resolution_stay_native_cold(tmp_path):
    package = 'cold_appkit_groups'
    write_curated_library(tmp_path / package)
    code = (
        'import importlib.abc, sys\n'
        'class NoNative(importlib.abc.MetaPathFinder):\n'
        '    def find_spec(self, fullname, path=None, target=None):\n'
        "        if fullname.split('.')[0] in {'AppKit', 'Cocoa', 'objc', 'Foundation'}:\n"
        '            raise AssertionError(fullname)\n'
        'sys.meta_path.insert(0, NoNative())\n'
        'from pyrolyze.import_hook import PyRolyzeFinder\n'
        'sys.meta_path.insert(0, PyRolyzeFinder())\n'
        'from pyrolyze_appkit._curated_generation import generate_curated_sources\n'
        'generate_curated_sources()\n'
        f'from {package}.facade import AppKitA1UiLibrary as Library\n'
        "assert 'row' in Library.WIDGET_SPECS\n"
        'Library.row; Library.column; Library.toggle; Library.text\n'
        "assert not ({'AppKit', 'Cocoa', 'objc', 'Foundation'} & set(sys.modules))\n"
    )
    result = subprocess.run([sys.executable, '-c', code],
                            env={**os.environ, 'PYTHONPATH': os.pathsep.join((str(tmp_path), str(Path('src').resolve()), os.environ.get('PYTHONPATH', '')))},
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize('maximum', (0, -1, True, 1.5))
def test_invalid_group_cap_is_rejected(maximum):
    with pytest.raises(ValueError, match='positive integer'):
        generate_curated_sources(maximum_kinds=maximum)


def test_staging_command_never_overwrites_existing_generation(tmp_path):
    root = tmp_path / 'staging'
    command = [sys.executable, 'tools/generate_appkit_library.py', '--staging-dir', str(root), '--maximum-kinds', '2']
    env = {**os.environ, 'PYTHONPATH': os.pathsep.join((str(Path('src').resolve()), os.environ.get('PYTHONPATH', '')))}
    first = subprocess.run(command, env=env, capture_output=True, text=True)
    assert first.returncode == 0, first.stderr
    identity = validate_generation(root)
    second = subprocess.run(command, env=env, capture_output=True, text=True)
    assert second.returncode != 0
    assert validate_generation(root) == identity


def test_generated_library_carries_size_props_and_stack_mount_params(generated_package):
    package, _ = generated_package
    facade = importlib.import_module(package + '.facade').AppKitA1UiLibrary
    sizes = ('min_width', 'max_width', 'min_height', 'max_height')
    for kind in proof_specs():
        parameters = inspect.signature(getattr(facade, kind)).parameters
        assert all(parameters[name].annotation == 'float | None | MissingType' for name in sizes)
        assert all(facade.WIDGET_SPECS[kind].props[name].setter_kind is None for name in sizes)
    for kind in ('row', 'column'):
        params = facade.WIDGET_SPECS[kind].mount_points['views'].params
        assert tuple(p.name for p in params) == ('stretch', 'hugging', 'compression', 'spacing_after', 'visibility')
        assert all(p.keyed is False and p.default_repr == 'None' for p in params)
    assert facade.WIDGET_SPECS['view'].mount_points['views'].params == ()


def _method_docstrings(source):
    tree = ast.parse(source)
    return {node.name: ast.get_docstring(node) for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}


def test_generated_methods_carry_author_docs_from_spec_doc_fields():
    sources = generate_curated_sources(maximum_kinds=2)
    stub_docs = _method_docstrings(sources['facade.pyi'])
    group_docs = {}
    for name, source in sources.items():
        if name.startswith('family_'):
            group_docs.update(_method_docstrings(source))
    assert set(stub_docs) == set(group_docs) == set(proof_specs())
    assert stub_docs == group_docs
    size_note = 'Takes effect only while the view is arranged in a row or column'
    for kind in ('row', 'column', 'label'):
        flat = ' '.join(stub_docs[kind].split())
        for name in ('min_width', 'max_width', 'min_height', 'max_height'):
            assert f'{name}: ' in flat
        assert flat.count(size_note) == 4
        assert 'None removes the constraint.' in flat
        if kind == 'label':
            assert 'mounts.views' not in flat
            continue
        assert 'Child parameters, set with mount(mounts.views(...)):' in flat
        assert 'AK.' not in flat
        for param in proof_specs()[kind].mount_points['views'].params:
            assert f'{param.name}: {param.doc}' in flat
        assert 'see pyrolyze_appkit.layout.LayoutPriority' in flat
        assert 'see pyrolyze_appkit.layout.VisibilityPriority' in flat
    assert 'mounts.views' not in ' '.join(stub_docs['view'].split())
    containers = {kind for kind, spec in proof_specs().items() if spec.mount_points}
    assert containers == {'view', 'row', 'column', 'grid', 'box'}
    assert set(MOUNT_NOTES) == {(kind, name) for kind in containers for name in proof_specs()[kind].mount_points}
    for kind, spec in proof_specs().items():
        flat = ' '.join(stub_docs[kind].split()) if stub_docs[kind] else ''
        if kind not in containers:
            assert 'Children:' not in flat
            continue
        for name in spec.mount_points:
            assert f'Children: {name}: {MOUNT_NOTES[kind, name]}' in flat
    box = ' '.join(stub_docs['box'].split())
    assert 'At most one child view' in box and 'pinned to all four edges' in box


def test_generation_refuses_a_mount_point_without_a_note(monkeypatch):
    notes = dict(MOUNT_NOTES)
    del notes['box', 'views']
    monkeypatch.setattr(_curated_generation, 'MOUNT_NOTES', notes)
    with pytest.raises(ValueError, match="mount points of 'box' need a MOUNT_NOTES entry"):
        generate_curated_sources(maximum_kinds=2)


def test_spec_doc_fields_reach_the_loaded_catalog(generated_package):
    package, _ = generated_package
    facade = importlib.import_module(package + '.facade').AppKitA1UiLibrary
    for kind in proof_specs():
        props = facade.WIDGET_SPECS[kind].props
        assert all(props[name].doc and 'row or column' in props[name].doc
                   for name in ('min_width', 'max_width', 'min_height', 'max_height'))
        assert props['frame'].doc is None
    for kind in ('row', 'column'):
        assert all(p.doc for p in facade.WIDGET_SPECS[kind].mount_points['views'].params)


@pytest.mark.xfail(strict=True, raises=AssertionError, reason='core compiler moves a @pyrolyze docstring into the private '
                                       'transformed body, so the public method has no __doc__')
def test_generated_method_docstring_is_visible_through_inspect(generated_package):
    package, _ = generated_package
    facade = importlib.import_module(package + '.facade').AppKitA1UiLibrary
    assert 'min_width:' in (inspect.getdoc(facade.row) or '')
