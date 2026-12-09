#@pyrolyze
from __future__ import annotations
from typing import Any, ClassVar
from frozendict import frozendict
from pyrolyze.api import MISSING, MissingType, MountSelector, PyrolyzeHandler, UIElement, call_native, pyrolyze, ui_interface
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountParamSpec,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiInterface, UiInterfaceEntry, UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)

@ui_interface
class AppKitA1UiLibrary:
    ROOT_MODULE: ClassVar[str] = 'AppKit'
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'column': UiInterfaceEntry(public_name='column', kind='column'), 'row': UiInterfaceEntry(public_name='row', kind='row')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'column': UiWidgetSpec(kind='column', mounted_type_name='AppKit.NSStackView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'spacing': UiPropSpec(name='spacing', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setSpacing_', getter_kind=AccessorKind.METHOD, getter_name='spacing', affects_identity=False), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.ORDERED, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(MountParamSpec(name='stretch', annotation=TypeRef(expr='int | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='hugging', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='compression', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='spacing_after', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='visibility', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None')), min_children=0, max_children=None, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'row': UiWidgetSpec(kind='row', mounted_type_name='AppKit.NSStackView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True), 'spacing': UiPropSpec(name='spacing', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setSpacing_', getter_kind=AccessorKind.METHOD, getter_name='spacing', affects_identity=False), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False)}), methods=frozendict({}), child_policy=ChildPolicy.ORDERED, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(MountParamSpec(name='stretch', annotation=TypeRef(expr='int | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='hugging', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='compression', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='spacing_after', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None'), MountParamSpec(name='visibility', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None')), min_children=0, max_children=None, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        views = MountSelector.named('views')
    @classmethod
    @pyrolyze
    def column(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        spacing: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='column', props={'frame': frame, 'spacing': spacing, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'on_mount': on_mount, 'on_unmount': on_unmount})

    @classmethod
    @pyrolyze
    def row(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        spacing: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='row', props={'frame': frame, 'spacing': spacing, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = '47740aec6c6d3933a2b11517a6afabe1eb08f541efeab8f892a58bf28b48be3a'
