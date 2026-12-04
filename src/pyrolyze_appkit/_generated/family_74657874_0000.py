#@pyrolyze
from __future__ import annotations
from typing import ClassVar
from frozendict import frozendict
from pyrolyze.api import MISSING, MissingType, MountSelector, PyrolyzeHandler, UIElement, call_native, pyrolyze, ui_interface
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiInterface, UiInterfaceEntry, UiParamSpec, UiPropSpec, UiWidgetSpec,
)

@ui_interface
class AppKitA1UiLibrary:
    ROOT_MODULE: ClassVar[str] = 'AppKit'
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'label': UiInterfaceEntry(public_name='label', kind='label'), 'text': UiInterfaceEntry(public_name='text', kind='text')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'label': UiWidgetSpec(kind='label', mounted_type_name='AppKit.NSTextField', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'value': UiPropSpec(name='value', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setStringValue_', getter_kind=AccessorKind.METHOD, getter_name='stringValue', affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=()),
        'text': UiWidgetSpec(kind='text', mounted_type_name='AppKit.NSTextField', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'value': UiPropSpec(name='value', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setStringValue_', getter_kind=AccessorKind.METHOD, getter_name='stringValue', affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_edit': UiEventSpec(name='on_edit', signal_name='controlTextDidChange:', payload_policy=EventPayloadPolicy.FIRST_ARG)}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=()),
    })
    class mounts:
        pass
    @classmethod
    @pyrolyze
    def label(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: str | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='label', props={'frame': frame, 'value': value})

    @classmethod
    @pyrolyze
    def text(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: str | MissingType = MISSING,
        on_edit: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='text', props={'frame': frame, 'value': value, 'on_edit': on_edit})

GENERATION = 'd46bd0aaa10cb05937038e0cf480997c10ed21767a0ad462e3d974bf5514ac9c'
