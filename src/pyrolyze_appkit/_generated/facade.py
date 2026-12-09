"""Private A1 generated facade; no native application entry."""
from __future__ import annotations
from typing import Any, ClassVar
from frozendict import frozendict
from pyrolyze.api import MISSING, MissingType, MountSelector, PyrolyzeHandler, UIElement, call_native, pyrolyze, ui_interface
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountParamSpec,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiInterface, UiInterfaceEntry, UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)
from collections.abc import Mapping
from pyrolyze.backends.lazy_library import LazyLibraryCatalog, LazyUiLibraryMeta
from pyrolyze.backends.generated_package import admit_generated_package
from .index import ENTRIES, GENERATION
admit_generated_package(__file__, GENERATION)

@ui_interface
class AppKitA1UiLibrary(metaclass=LazyUiLibraryMeta):
    ROOT_MODULE: ClassVar[str] = 'AppKit'
    _lazy_catalog = LazyLibraryCatalog(__package__, GENERATION, ENTRIES)
    WIDGET_SPECS: ClassVar[Mapping[str, UiWidgetSpec]] = _lazy_catalog
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'button': UiInterfaceEntry(public_name='button', kind='button'), 'column': UiInterfaceEntry(public_name='column', kind='column'), 'label': UiInterfaceEntry(public_name='label', kind='label'), 'row': UiInterfaceEntry(public_name='row', kind='row'), 'text': UiInterfaceEntry(public_name='text', kind='text'), 'toggle': UiInterfaceEntry(public_name='toggle', kind='toggle'), 'view': UiInterfaceEntry(public_name='view', kind='view')}))
    class mounts:
        views = MountSelector.named('views')
    def __getattr__(self, name: str):
        return getattr(type(self), name)
