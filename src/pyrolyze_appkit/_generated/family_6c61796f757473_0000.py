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
        'column': UiWidgetSpec(kind='column', mounted_type_name='AppKit.NSStackView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'spacing': UiPropSpec(name='spacing', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setSpacing_', getter_kind=AccessorKind.METHOD, getter_name='spacing', affects_identity=False, doc=None), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.')}), methods=frozendict({}), child_policy=ChildPolicy.ORDERED, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(MountParamSpec(name='stretch', annotation=TypeRef(expr='int | None', value=None), keyed=False, default_repr='None', doc='Weight of the free space along the stack axis, shared among siblings with a positive weight; 0 or None means not weighted.'), MountParamSpec(name='hugging', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists growing beyond its natural size along the stack axis; see LayoutPriority. None leaves it unmanaged.'), MountParamSpec(name='compression', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists shrinking below its natural size along the stack axis; see LayoutPriority. None leaves it unmanaged.'), MountParamSpec(name='spacing_after', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='Points of space between this child and the next. None leaves it unmanaged.'), MountParamSpec(name='visibility', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='0 to 1000: how readily the stack detaches the child when space runs out; 1000 never detaches and 0 is always detached; see VisibilityPriority. None leaves it unmanaged.')), min_children=0, max_children=None, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'row': UiWidgetSpec(kind='row', mounted_type_name='AppKit.NSStackView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'spacing': UiPropSpec(name='spacing', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setSpacing_', getter_kind=AccessorKind.METHOD, getter_name='spacing', affects_identity=False, doc=None), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. None removes the constraint.')}), methods=frozendict({}), child_policy=ChildPolicy.ORDERED, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(MountParamSpec(name='stretch', annotation=TypeRef(expr='int | None', value=None), keyed=False, default_repr='None', doc='Weight of the free space along the stack axis, shared among siblings with a positive weight; 0 or None means not weighted.'), MountParamSpec(name='hugging', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists growing beyond its natural size along the stack axis; see LayoutPriority. None leaves it unmanaged.'), MountParamSpec(name='compression', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists shrinking below its natural size along the stack axis; see LayoutPriority. None leaves it unmanaged.'), MountParamSpec(name='spacing_after', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='Points of space between this child and the next. None leaves it unmanaged.'), MountParamSpec(name='visibility', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='0 to 1000: how readily the stack detaches the child when space runs out; 1000 never detaches and 0 is always detached; see VisibilityPriority. None leaves it unmanaged.')), min_children=0, max_children=None, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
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
        """Argument notes for column.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.

        Child parameters, AK.mounts.views(...):
            stretch: Weight of the free space along the stack axis, shared among
                siblings with a positive weight; 0 or None means not weighted.
            hugging: 1 to 1000: how strongly the child resists growing beyond its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            compression: 1 to 1000: how strongly the child resists shrinking below its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            spacing_after: Points of space between this child and the next. None leaves
                it unmanaged.
            visibility: 0 to 1000: how readily the stack detaches the child when space
                runs out; 1000 never detaches and 0 is always detached; see
                VisibilityPriority. None leaves it unmanaged.
        """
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
        """Argument notes for row.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.

        Child parameters, AK.mounts.views(...):
            stretch: Weight of the free space along the stack axis, shared among
                siblings with a positive weight; 0 or None means not weighted.
            hugging: 1 to 1000: how strongly the child resists growing beyond its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            compression: 1 to 1000: how strongly the child resists shrinking below its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            spacing_after: Points of space between this child and the next. None leaves
                it unmanaged.
            visibility: 0 to 1000: how readily the stack detaches the child when space
                runs out; 1000 never detaches and 0 is always detached; see
                VisibilityPriority. None leaves it unmanaged.
        """
        call_native(UIElement)(kind='row', props={'frame': frame, 'spacing': spacing, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = 'e7b05e9f75420a85abfaa74bf0e20b6d2b9e1ac85e50ff38313fe4d2100994e4'
