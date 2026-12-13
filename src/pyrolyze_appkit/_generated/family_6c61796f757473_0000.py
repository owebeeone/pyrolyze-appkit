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
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'column': UiInterfaceEntry(public_name='column', kind='column'), 'row': UiInterfaceEntry(public_name='row', kind='row')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'column': UiWidgetSpec(kind='column', mounted_type_name='AppKit.NSStackView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'spacing': UiPropSpec(name='spacing', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setSpacing_', getter_kind=AccessorKind.METHOD, getter_name='spacing', affects_identity=False, doc=None), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.')}), methods=frozendict({}), child_policy=ChildPolicy.ORDERED, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(MountParamSpec(name='stretch', annotation=TypeRef(expr='int | None', value=None), keyed=False, default_repr='None', doc="An integer of 0 or more: weight of the free space along the stack axis, shared among siblings with a positive weight; 0 or None means not weighted. Also sets the child's axis hugging to 1 unless hugging is given. An unweighted sibling keeps its size only if it has an intrinsic size along the axis or size props; an editable text or a plain view does not, so weight every expanding child or give it size props."), MountParamSpec(name='hugging', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists growing beyond its natural size along the stack axis; see pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves it unmanaged; removing a value restores what the child had before the backend first set it, overwriting any change made since.'), MountParamSpec(name='compression', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists shrinking below its natural size along the stack axis; see pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves it unmanaged; removing a value restores what the child had before the backend first set it, overwriting any change made since.'), MountParamSpec(name='spacing_after', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc="A finite number of 0 or more: points of space between this child and the next. None, or leaving it out, leaves it unmanaged; removing a value restores AppKit's default spacing, overwriting any change made since."), MountParamSpec(name='visibility', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc="0 to 1000: how readily the stack detaches the child when space runs out; 1000 never detaches and 0 is always detached; see pyrolyze_appkit.layout.VisibilityPriority. None, or leaving it out, leaves it unmanaged; removing a value restores AppKit's default (never detached), overwriting any change made since.")), min_children=0, max_children=None, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'row': UiWidgetSpec(kind='row', mounted_type_name='AppKit.NSStackView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'spacing': UiPropSpec(name='spacing', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=AccessorKind.METHOD, setter_name='setSpacing_', getter_kind=AccessorKind.METHOD, getter_name='spacing', affects_identity=False, doc=None), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.')}), methods=frozendict({}), child_policy=ChildPolicy.ORDERED, events=frozendict({}), mount_points=frozendict({'views': MountPointSpec(name='views', accepted_produced_type=TypeRef(expr='AppKit.NSView', value=None), params=(MountParamSpec(name='stretch', annotation=TypeRef(expr='int | None', value=None), keyed=False, default_repr='None', doc="An integer of 0 or more: weight of the free space along the stack axis, shared among siblings with a positive weight; 0 or None means not weighted. Also sets the child's axis hugging to 1 unless hugging is given. An unweighted sibling keeps its size only if it has an intrinsic size along the axis or size props; an editable text or a plain view does not, so weight every expanding child or give it size props."), MountParamSpec(name='hugging', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists growing beyond its natural size along the stack axis; see pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves it unmanaged; removing a value restores what the child had before the backend first set it, overwriting any change made since.'), MountParamSpec(name='compression', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc='1 to 1000: how strongly the child resists shrinking below its natural size along the stack axis; see pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves it unmanaged; removing a value restores what the child had before the backend first set it, overwriting any change made since.'), MountParamSpec(name='spacing_after', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc="A finite number of 0 or more: points of space between this child and the next. None, or leaving it out, leaves it unmanaged; removing a value restores AppKit's default spacing, overwriting any change made since."), MountParamSpec(name='visibility', annotation=TypeRef(expr='float | None', value=None), keyed=False, default_repr='None', doc="0 to 1000: how readily the stack detaches the child when space runs out; 1000 never detaches and 0 is always detached; see pyrolyze_appkit.layout.VisibilityPriority. None, or leaving it out, leaves it unmanaged; removing a value restores AppKit's default (never detached), overwriting any change made since.")), min_children=0, max_children=None, apply_method_name=None, sync_method_name=None, place_method_name=None, append_method_name=None, detach_method_name=None, replay_kind=MountReplayKind.NONE, prefer_sync=False, mutation_policy=MountMutationPolicy.SYNC_PREFERRED, small_delta_threshold=8, apply_call_shape=None)}), default_child_mount_point_name='views', default_attach_mount_point_names=('views',), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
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
            views: Any number of child views, arranged top to bottom in order; the
                default mount, so children need no mount() call unless they set child
                parameters.

        Child parameters, set with mount(mounts.views(...)):
            stretch: An integer of 0 or more: weight of the free space along the stack
                axis, shared among siblings with a positive weight; 0 or None means not
                weighted. Also sets the child's axis hugging to 1 unless hugging is
                given. An unweighted sibling keeps its size only if it has an intrinsic
                size along the axis or size props; an editable text or a plain view does
                not, so weight every expanding child or give it size props.
            hugging: 1 to 1000: how strongly the child resists growing beyond its
                natural size along the stack axis; see
                pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves
                it unmanaged; removing a value restores what the child had before the
                backend first set it, overwriting any change made since.
            compression: 1 to 1000: how strongly the child resists shrinking below its
                natural size along the stack axis; see
                pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves
                it unmanaged; removing a value restores what the child had before the
                backend first set it, overwriting any change made since.
            spacing_after: A finite number of 0 or more: points of space between this
                child and the next. None, or leaving it out, leaves it unmanaged;
                removing a value restores AppKit's default spacing, overwriting any
                change made since.
            visibility: 0 to 1000: how readily the stack detaches the child when space
                runs out; 1000 never detaches and 0 is always detached; see
                pyrolyze_appkit.layout.VisibilityPriority. None, or leaving it out,
                leaves it unmanaged; removing a value restores AppKit's default (never
                detached), overwriting any change made since.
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
            views: Any number of child views, arranged leading to trailing in order; the
                default mount, so children need no mount() call unless they set child
                parameters.

        Child parameters, set with mount(mounts.views(...)):
            stretch: An integer of 0 or more: weight of the free space along the stack
                axis, shared among siblings with a positive weight; 0 or None means not
                weighted. Also sets the child's axis hugging to 1 unless hugging is
                given. An unweighted sibling keeps its size only if it has an intrinsic
                size along the axis or size props; an editable text or a plain view does
                not, so weight every expanding child or give it size props.
            hugging: 1 to 1000: how strongly the child resists growing beyond its
                natural size along the stack axis; see
                pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves
                it unmanaged; removing a value restores what the child had before the
                backend first set it, overwriting any change made since.
            compression: 1 to 1000: how strongly the child resists shrinking below its
                natural size along the stack axis; see
                pyrolyze_appkit.layout.LayoutPriority. None, or leaving it out, leaves
                it unmanaged; removing a value restores what the child had before the
                backend first set it, overwriting any change made since.
            spacing_after: A finite number of 0 or more: points of space between this
                child and the next. None, or leaving it out, leaves it unmanaged;
                removing a value restores AppKit's default spacing, overwriting any
                change made since.
            visibility: 0 to 1000: how readily the stack detaches the child when space
                runs out; 1000 never detaches and 0 is always detached; see
                pyrolyze_appkit.layout.VisibilityPriority. None, or leaving it out,
                leaves it unmanaged; removing a value restores AppKit's default (never
                detached), overwriting any change made since.
        """
        call_native(UIElement)(kind='row', props={'frame': frame, 'spacing': spacing, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = '3e92f768c02e2461956a6fd2e92efb78a55581edd086bf31689b2f633679bf1c'
