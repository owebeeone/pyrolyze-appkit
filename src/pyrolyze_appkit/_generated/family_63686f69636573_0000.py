#@pyrolyze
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

@ui_interface
class AppKitA1UiLibrary:
    ROOT_MODULE: ClassVar[str] = 'AppKit'
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'popup': UiInterfaceEntry(public_name='popup', kind='popup'), 'segmented': UiInterfaceEntry(public_name='segmented', kind='segmented')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'popup': UiWidgetSpec(kind='popup', mounted_type_name='AppKit.NSPopUpButton', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'items': UiPropSpec(name='items', annotation=TypeRef(expr='tuple[str, ...]', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Item titles in order; titles must be unique. Default ().'), 'selected': UiPropSpec(name='selected', annotation=TypeRef(expr='str | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Title of the selected item; None or an unknown title selects nothing. Default None.'), 'enabled': UiPropSpec(name='enabled', annotation=TypeRef(expr='bool', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Whether the control accepts user input. Default True.'), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'motion': UiPropSpec(name='motion', annotation=TypeRef('_motion.BackgroundMotion | _motion.Motion', value=_motion.BackgroundMotion | _motion.Motion), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Inherit when omitted. Layout on segmented applies to Magic Tabs headers.'), 'background': UiPropSpec(name='background', annotation=TypeRef(expr='str | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Layer background in #RRGGBB or #RRGGBBAA. None clears.')}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_select': UiEventSpec(name='on_select', signal_name='activate:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'segmented': UiWidgetSpec(kind='segmented', mounted_type_name='AppKit.NSSegmentedControl', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'labels': UiPropSpec(name='labels', annotation=TypeRef(expr='tuple[str, ...]', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Segment labels in order. Default ().'), 'selected': UiPropSpec(name='selected', annotation=TypeRef(expr='int | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Index of the selected segment; None selects none. Default None.'), 'enabled': UiPropSpec(name='enabled', annotation=TypeRef(expr='bool', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Whether the control accepts user input. Default True.'), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'motion': UiPropSpec(name='motion', annotation=TypeRef('_motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion', value=_motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Inherit when omitted. Layout on segmented applies to Magic Tabs headers.'), 'background': UiPropSpec(name='background', annotation=TypeRef(expr='str | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Layer background in #RRGGBB or #RRGGBBAA. None clears.')}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_select': UiEventSpec(name='on_select', signal_name='activate:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        pass
    @classmethod
    @pyrolyze
    def popup(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        items: tuple[str, ...] | MissingType = MISSING,
        selected: str | None | MissingType = MISSING,
        enabled: bool | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_select: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for popup.

        Props:
            items: Item titles in order; titles must be unique. Default ().
            selected: Title of the selected item; None or an unknown title selects
                nothing. Default None.
            enabled: Whether the control accepts user input. Default True.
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
            motion: Inherit when omitted. Layout on segmented applies to Magic Tabs
                headers.
            background: Layer background in #RRGGBB or #RRGGBBAA. None clears.
        """
        call_native(cls.__element)(kind='popup', kwds={'frame': frame, 'items': items, 'selected': selected, 'enabled': enabled, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'motion': motion, 'background': background, 'on_select': on_select, 'on_mount': on_mount, 'on_unmount': on_unmount})

    @classmethod
    @pyrolyze
    def segmented(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        labels: tuple[str, ...] | MissingType = MISSING,
        selected: int | None | MissingType = MISSING,
        enabled: bool | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        motion: _motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_select: PyrolyzeHandler[[int], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for segmented.

        Props:
            labels: Segment labels in order. Default ().
            selected: Index of the selected segment; None selects none. Default None.
            enabled: Whether the control accepts user input. Default True.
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
            motion: Inherit when omitted. Layout on segmented applies to Magic Tabs
                headers.
            background: Layer background in #RRGGBB or #RRGGBBAA. None clears.
        """
        call_native(cls.__element)(kind='segmented', kwds={'frame': frame, 'labels': labels, 'selected': selected, 'enabled': enabled, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'motion': motion, 'background': background, 'on_select': on_select, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = 'fa5f6908bcc143850e12647b80b8b945ff26e4735abe178052f2d2b8259544ca'
