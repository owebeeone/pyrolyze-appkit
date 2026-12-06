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
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'view': UiInterfaceEntry(public_name='view', kind='view')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'view': UiWidgetSpec(kind='view', mounted_type_name='AppKit.NSView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True)}), methods=frozendict({}), child_policy=ChildPolicy.SINGLE, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(), min_children=0, max_children=1, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        views = MountSelector.named('views')
    @classmethod
    @pyrolyze
    def view(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        call_native(UIElement)(kind='view', props={'frame': frame, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = '1ca2d431fa012d57ab23bd4b4a7daaa708b9935a823ae2f4ccf7d3bedf36ac89'
