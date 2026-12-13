"""Private A1 generated facade; no native application entry."""
from __future__ import annotations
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
    @classmethod
    def __element(cls, *, kind: str, kwds: dict[str, Any]) -> UIElement:
        return UIElement(kind=kind, props=dict(kwds))

    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'box': UiInterfaceEntry(public_name='box', kind='box'), 'button': UiInterfaceEntry(public_name='button', kind='button'), 'code_view': UiInterfaceEntry(public_name='code_view', kind='code_view'), 'color_well': UiInterfaceEntry(public_name='color_well', kind='color_well'), 'column': UiInterfaceEntry(public_name='column', kind='column'), 'date_picker': UiInterfaceEntry(public_name='date_picker', kind='date_picker'), 'grid': UiInterfaceEntry(public_name='grid', kind='grid'), 'label': UiInterfaceEntry(public_name='label', kind='label'), 'level': UiInterfaceEntry(public_name='level', kind='level'), 'paragraph': UiInterfaceEntry(public_name='paragraph', kind='paragraph'), 'path_control': UiInterfaceEntry(public_name='path_control', kind='path_control'), 'popup': UiInterfaceEntry(public_name='popup', kind='popup'), 'progress': UiInterfaceEntry(public_name='progress', kind='progress'), 'row': UiInterfaceEntry(public_name='row', kind='row'), 'segmented': UiInterfaceEntry(public_name='segmented', kind='segmented'), 'slider': UiInterfaceEntry(public_name='slider', kind='slider'), 'stepper': UiInterfaceEntry(public_name='stepper', kind='stepper'), 'switch': UiInterfaceEntry(public_name='switch', kind='switch'), 'text': UiInterfaceEntry(public_name='text', kind='text'), 'toggle': UiInterfaceEntry(public_name='toggle', kind='toggle'), 'token_field': UiInterfaceEntry(public_name='token_field', kind='token_field'), 'view': UiInterfaceEntry(public_name='view', kind='view')}))
    class mounts:
        views = MountSelector.named('views')
    def __getattr__(self, name: str):
        return getattr(type(self), name)
