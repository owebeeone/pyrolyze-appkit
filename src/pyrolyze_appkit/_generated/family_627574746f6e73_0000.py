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
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'button': UiInterfaceEntry(public_name='button', kind='button'), 'toggle': UiInterfaceEntry(public_name='toggle', kind='toggle')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'button': UiWidgetSpec(kind='button', mounted_type_name='AppKit.NSButton', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'title': UiPropSpec(name='title', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setTitle_', getter_kind=AccessorKind.METHOD, getter_name='title', affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_click': UiEventSpec(name='on_click', signal_name='activate:', payload_policy=EventPayloadPolicy.NONE, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'toggle': UiWidgetSpec(kind='toggle', mounted_type_name='AppKit.NSButton', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'title': UiPropSpec(name='title', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setTitle_', getter_kind=AccessorKind.METHOD, getter_name='title', affects_identity=False), 'checked': UiPropSpec(name='checked', annotation=TypeRef(expr='bool', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setState_', getter_kind=AccessorKind.METHOD, getter_name='state', affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_toggle': UiEventSpec(name='on_toggle', signal_name='activate:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        pass
    @classmethod
    @pyrolyze
    def button(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        title: str | MissingType = MISSING,
        on_click: PyrolyzeHandler[[], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='button', props={'frame': frame, 'title': title, 'on_click': on_click, 'on_mount': on_mount, 'on_unmount': on_unmount})

    @classmethod
    @pyrolyze
    def toggle(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        title: str | MissingType = MISSING,
        checked: bool | MissingType = MISSING,
        on_toggle: PyrolyzeHandler[[bool], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='toggle', props={'frame': frame, 'title': title, 'checked': checked, 'on_toggle': on_toggle, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = '1ca2d431fa012d57ab23bd4b4a7daaa708b9935a823ae2f4ccf7d3bedf36ac89'
