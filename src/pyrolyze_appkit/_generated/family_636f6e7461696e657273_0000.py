#@pyrolyze
from __future__ import annotations
from datetime import datetime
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
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'box': UiInterfaceEntry(public_name='box', kind='box')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'box': UiWidgetSpec(kind='box', mounted_type_name='pyrolyze_appkit.native_kinds.AppKitBox', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'title': UiPropSpec(name='title', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Title drawn on the box border; an empty title hides the title. Default empty.'), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.')}), methods=frozendict({}), child_policy=ChildPolicy.SINGLE, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(), min_children=0, max_children=1, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        views = MountSelector.named('views')
    @classmethod
    @pyrolyze
    def box(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        title: str | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for box.

        Props:
            title: Title drawn on the box border; an empty title hides the title.
                Default empty.
            min_width: Minimum width in points. 0 or more; a minimum may not exceed the
                maximum. Unset by default. Takes effect only while the view is arranged
                in a row or column; elsewhere it is recorded but has no effect. The
                constraint is required: in a root stack it can make content larger than
                the window, which clips it, and conflicting sizes across nested views
                are not checked. Leaving the prop out of a later render keeps the
                current value; None removes the constraint.
            max_width: Maximum width in points. 0 or more; a minimum may not exceed the
                maximum. Unset by default. Takes effect only while the view is arranged
                in a row or column; elsewhere it is recorded but has no effect. The
                constraint is required: in a root stack it can make content larger than
                the window, which clips it, and conflicting sizes across nested views
                are not checked. Leaving the prop out of a later render keeps the
                current value; None removes the constraint.
            min_height: Minimum height in points. 0 or more; a minimum may not exceed
                the maximum. Unset by default. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                The constraint is required: in a root stack it can make content larger
                than the window, which clips it, and conflicting sizes across nested
                views are not checked. Leaving the prop out of a later render keeps the
                current value; None removes the constraint.
            max_height: Maximum height in points. 0 or more; a minimum may not exceed
                the maximum. Unset by default. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                The constraint is required: in a root stack it can make content larger
                than the window, which clips it, and conflicting sizes across nested
                views are not checked. Leaving the prop out of a later render keeps the
                current value; None removes the constraint.

        Children:
            views: At most one child view; the default mount, so children need no
                mount() call. The child is pinned to all four edges of the box's content
                area, so inside a row or column the box takes its size from the child.
                Put a row or column in the box to hold several views.
        """
        call_native(UIElement)(kind='box', props={'frame': frame, 'title': title, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = '3e92f768c02e2461956a6fd2e92efb78a55581edd086bf31689b2f633679bf1c'
