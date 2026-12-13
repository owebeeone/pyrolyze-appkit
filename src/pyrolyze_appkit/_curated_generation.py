"""Offline role-keyed A1 source proof. Not a public backend or runtime loader."""

from dataclasses import fields
from hashlib import sha256
from inspect import Parameter, Signature
import json
from pathlib import Path
import textwrap

from frozendict import frozendict
from pyrolyze.api import MISSING
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountParamSpec,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)

from ._proof_manifest import MOTION_TYPES, MOUNT_NOTES, proof_signatures, proof_specs


_LIBRARY = 'AppKitA1UiLibrary'
_FAMILIES = {'view': 'layouts', 'row': 'layouts', 'column': 'layouts', 'grid': 'layouts',
             'button': 'buttons', 'toggle': 'buttons', 'label': 'text', 'text': 'text',
             # Demo catalog kinds, in families of their own so the A1 groups keep their shape.
             'box': 'containers', 'paragraph': 'display', 'progress': 'display', 'code_view': 'editors',
             'popup': 'choices', 'segmented': 'choices', 'switch': 'choices',
             'slider': 'values', 'stepper': 'values', 'level': 'values',
             'date_picker': 'pickers', 'color_well': 'pickers', 'path_control': 'pickers',
             'token_field': 'pickers'}
_DESCRIPTORS = (MountParamSpec, MountPointSpec, TypeRef, UiEventSpec, UiLifecycleSpec, UiParamSpec, UiPropSpec,
                UiWidgetSpec)
_ENUMS = (AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountReplayKind, PropMode)
_HEADER = '''from __future__ import annotations
from datetime import datetime
from pyrolyze import motion as _motion
from typing import Any, ClassVar
from frozendict import frozendict
from pyrolyze.api import MISSING, MissingType, MountSelector, PyrolyzeHandler, UIElement, call_native, pyrolyze, ui_interface
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountParamSpec,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiInterface, UiInterfaceEntry, UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)
'''


def _literal(value: object) -> str:
    """Only the closed curated descriptor vocabulary can enter emitted source."""
    if isinstance(value, TypeRef) and value.expr in MOTION_TYPES and value.value == MOTION_TYPES[value.expr]:
        return f'TypeRef({value.expr!r}, value={value.expr})'
    if type(value) in _ENUMS:
        return f'{type(value).__name__}.{value.name}'
    if type(value) in _DESCRIPTORS:
        arguments = ', '.join(f'{field.name}={_literal(getattr(value, field.name))}' for field in fields(value))
        return f'{type(value).__name__}({arguments})'
    if isinstance(value, frozendict):
        return 'frozendict({' + ', '.join(f'{_literal(key)}: {_literal(item)}' for key, item in value.items()) + '})'
    if isinstance(value, tuple):
        return '(' + ', '.join(_literal(item) for item in value) + (',' if len(value) == 1 else '') + ')'
    if value is None or type(value) in (str, int, bool):
        return repr(value)
    raise TypeError(f'unsupported curated descriptor value: {type(value).__name__}')


def _doc_lines(entries) -> list[str]:
    lines = []
    for name, doc in entries:
        if type(doc) is not str or not doc.strip() or '\\' in doc or '"""' in doc or '\n' in doc:
            raise ValueError(f'curated doc for {name!r} must be one plain line of text')
        lines.extend(textwrap.wrap(f'{name}: {doc}', width=88, initial_indent='            ',
                                   subsequent_indent='                ', break_on_hyphens=False))
    return lines


def _docstring(spec: UiWidgetSpec) -> list[str]:
    """Author notes from each 'doc'; a kind with nothing documented gets no docstring."""
    sections = []
    props = [(name, prop.doc) for name, prop in spec.props.items() if prop.doc is not None]
    if props:
        sections.append(['        Props:', *_doc_lines(props)])
    if spec.mount_points:
        missing = [name for name in spec.mount_points if (spec.kind, name) not in MOUNT_NOTES]
        if missing:
            raise ValueError(f'mount points of {spec.kind!r} need a MOUNT_NOTES entry: {missing}')
        sections.append(['        Children:',
                         *_doc_lines((name, MOUNT_NOTES[spec.kind, name]) for name in spec.mount_points)])
    for mount_name, mount in spec.mount_points.items():
        params = [(param.name, param.doc) for param in mount.params if param.doc is not None]
        if params:
            sections.append([f'        Child parameters, set with mount(mounts.{mount_name}(...)):', *_doc_lines(params)])
    if not sections:
        return []
    lines = ['        """' + f'Argument notes for {spec.kind}.', '']
    for section in sections:
        lines.extend([*section, ''])
    return [*lines[:-1], '        """']


def _method(kind: str, signature: Signature, spec: UiWidgetSpec, *, stub: bool = False) -> str:
    parameters = ['        cls,', '        *,']
    for param in signature.parameters.values():
        if param.kind is not Parameter.KEYWORD_ONLY or param.default is not MISSING or not isinstance(param.annotation, str):
            raise ValueError('curated mounted signatures require annotated keyword-only MISSING parameters')
        parameters.append(f'        {param.name}: {param.annotation} = MISSING,')
    lines = ['    @classmethod']
    if not stub:
        lines.append('    @pyrolyze')
    lines.extend([f'    def {kind}(', *parameters, '    ):', *_docstring(spec)])
    if stub:
        lines.append('        ...')
    else:
        props = ', '.join(f'{name!r}: {name}' for name in signature.parameters)
        lines.append(f'        call_native(cls.__element)(kind={kind!r}, kwds={{{props}}})')
    return '\n'.join(lines) + '\n'


def _interface(kinds: tuple[str, ...]) -> str:
    entries = ', '.join(f'{kind!r}: UiInterfaceEntry(public_name={kind!r}, kind={kind!r})' for kind in kinds)
    return f'    UI_INTERFACE = UiInterface(name={_LIBRARY!r}, owner=None, entries=frozendict({{{entries}}}))\n'


def _mounts(kinds: tuple[str, ...], specs: frozendict) -> str:
    names = sorted({name for kind in kinds for name in specs[kind].mount_points})
    lines = ['    class mounts:']
    lines.extend(f'        {name} = MountSelector.named({name!r})' for name in names)
    if not names:
        lines.append('        pass')
    return '\n'.join(lines) + '\n'


def _offline_tools():
    try:
        from pyrolyze_tools.native_library_grouping import group_widget_kinds
        from pyrolyze_tools.generated_library_publication import generation_inventory_source, validate_generation
    except ImportError as error:
        raise RuntimeError('A1 offline generation requires the core pyrolyze_tools package on PYTHONPATH') from error
    return group_widget_kinds, generation_inventory_source, validate_generation


def generate_curated_sources(*, maximum_kinds: int = 2) -> dict[str, str]:
    """Emit the role kinds, independent of their native mounted targets."""
    group_widget_kinds, generation_inventory_source, _ = _offline_tools()
    specs = proof_specs()
    signatures = proof_signatures()
    if set(specs) != set(_FAMILIES) or any(kind != spec.kind for kind, spec in specs.items()):
        raise ValueError('curated role inventory requires explicit family and matching spec kinds')
    kinds = tuple(sorted(specs))
    groups = group_widget_kinds(_FAMILIES, maximum_kinds=maximum_kinds)
    sources = {}
    for group in groups:
        source = '#@pyrolyze\n' + _HEADER + '\n@ui_interface\n' + f'class {_LIBRARY}:\n'
        source += "    ROOT_MODULE: ClassVar[str] = 'AppKit'\n" + _interface(group.kinds)
        source += '    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({\n'
        source += ''.join(f'        {kind!r}: {_literal(specs[kind])},\n' for kind in group.kinds) + '    })\n'
        source += _mounts(group.kinds, specs)
        source += '\n'.join(_method(kind, signatures[kind], specs[kind]) for kind in group.kinds)
        sources[group.module_name + '.py'] = source
    sources['facade.py'] = (
        '"""Private A1 generated facade; no native application entry."""\n' + _HEADER
        + 'from collections.abc import Mapping\n'
        + 'from pyrolyze.backends.lazy_library import LazyLibraryCatalog, LazyUiLibraryMeta\n'
        + 'from pyrolyze.backends.generated_package import admit_generated_package\n'
        + 'from .index import ENTRIES, GENERATION\n'
        + 'admit_generated_package(__file__, GENERATION)\n\n'
        + '@ui_interface\n' + f'class {_LIBRARY}(metaclass=LazyUiLibraryMeta):\n'
        + "    ROOT_MODULE: ClassVar[str] = 'AppKit'\n"
        + '    _lazy_catalog = LazyLibraryCatalog(__package__, GENERATION, ENTRIES)\n'
        + '    WIDGET_SPECS: ClassVar[Mapping[str, UiWidgetSpec]] = _lazy_catalog\n'
        + """    @classmethod
    def __element(cls, *, kind: str, kwds: dict[str, Any]) -> UIElement:
        return UIElement(kind=kind, props=dict(kwds))

"""
        + _interface(kinds) + _mounts(kinds, specs)
        + '    def __getattr__(self, name: str):\n'
        + '        return getattr(type(self), name)\n'
    )
    sources['facade.pyi'] = (
        _HEADER + 'from collections.abc import Mapping\n\n' + f'class {_LIBRARY}:\n'
        + '    ROOT_MODULE: ClassVar[str]\n'
        + '    UI_INTERFACE: ClassVar[UiInterface]\n'
        + '    WIDGET_SPECS: ClassVar[Mapping[str, UiWidgetSpec]]\n'
        + _mounts(kinds, specs)
        + '\n'.join(_method(kind, signatures[kind], specs[kind], stub=True) for kind in kinds)
    )
    sources['__init__.py'] = (
        '"""Private A1 generated source proof; resolve definitions by group."""\n'
        'from pyrolyze.backends.generated_package import admit_generated_package\n'
        'admit_generated_package(__file__)\n'
    )
    configuration = {'schema_revision': 1, 'root_module': 'AppKit', 'library': _LIBRARY,
                     'maximum_kinds': maximum_kinds, 'families': dict(sorted(_FAMILIES.items()))}
    generation = sha256(json.dumps({'configuration': configuration, 'sources': sources}, sort_keys=True).encode('utf-8')).hexdigest()
    for group in groups:
        sources[group.module_name + '.py'] += f'\nGENERATION = {generation!r}\n'
    sources['index.py'] = (
        '"""Role-keyed name-only index, independent of native class identity."""\n'
        'from dataclasses import dataclass\nfrom types import MappingProxyType\n\n'
        '@dataclass(frozen=True, slots=True)\n'
        'class DefinitionEntry:\n'
        '    module_name: str\n    class_name: str\n    public_name: str\n    family: str\n\n'
        + f'GENERATION = {generation!r}\nMAXIMUM_KINDS = {maximum_kinds!r}\n'
        + "ROOT_MODULE = 'AppKit'\nENTRIES = MappingProxyType({\n"
        + ''.join(f'    {kind!r}: DefinitionEntry({group.module_name!r}, {_LIBRARY!r}, {kind!r}, {group.family!r}),\n'
                  for group in groups for kind in group.kinds)
        + '})\n'
    )
    sources['inventory.json'] = generation_inventory_source(sources)
    return sources


def write_curated_library(output_dir: Path, *, maximum_kinds: int = 2) -> tuple[Path, ...]:
    """Write fresh staging only; never overwrite or publish an active generation."""
    sources = generate_curated_sources(maximum_kinds=maximum_kinds)
    output_dir.mkdir(parents=True, exist_ok=False)
    paths = []
    # Inventory hashes cover the emitted bytes, so no platform newline translation.
    for name in sorted(set(sources) - {'inventory.json'}):
        path = output_dir / name
        path.write_bytes(sources[name].encode('utf-8'))
        paths.append(path)
    inventory = output_dir / 'inventory.json'
    inventory.write_bytes(sources['inventory.json'].encode('utf-8'))
    paths.append(inventory)
    _, _, validate_generation = _offline_tools()
    validate_generation(output_dir)
    return tuple(paths)
