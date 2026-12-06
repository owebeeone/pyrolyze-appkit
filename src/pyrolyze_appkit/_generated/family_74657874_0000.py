#@pyrolyze
from __future__ import annotations
from typing import Any, ClassVar
from frozendict import frozendict
from pyrolyze.api import MISSING, MissingType, MountSelector, PyrolyzeHandler, UIElement, call_native, pyrolyze, ui_interface
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiInterface, UiInterfaceEntry, UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)

@ui_interface
class AppKitA1UiLibrary:
    ROOT_MODULE: ClassVar[str] = 'AppKit'
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'label': UiInterfaceEntry(public_name='label', kind='label'), 'text': UiInterfaceEntry(public_name='text', kind='text')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'label': UiWidgetSpec(kind='label', mounted_type_name='AppKit.NSTextField', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'value': UiPropSpec(name='value', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setStringValue_', getter_kind=AccessorKind.METHOD, getter_name='stringValue', affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'text': UiWidgetSpec(kind='text', mounted_type_name='AppKit.NSTextField', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'value': UiPropSpec(name='value', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setStringValue_', getter_kind=AccessorKind.METHOD, getter_name='stringValue', affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_edit': UiEventSpec(name='on_edit', signal_name='controlTextDidChange:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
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
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='label', props={'frame': frame, 'value': value, 'on_mount': on_mount, 'on_unmount': on_unmount})

    @classmethod
    @pyrolyze
    def text(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: str | MissingType = MISSING,
        on_edit: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='text', props={'frame': frame, 'value': value, 'on_edit': on_edit, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = '1ca2d431fa012d57ab23bd4b4a7daaa708b9935a823ae2f4ccf7d3bedf36ac89'
