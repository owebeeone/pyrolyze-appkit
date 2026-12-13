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
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'color_well': UiInterfaceEntry(public_name='color_well', kind='color_well'), 'date_picker': UiInterfaceEntry(public_name='date_picker', kind='date_picker')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'color_well': UiWidgetSpec(kind='color_well', mounted_type_name='AppKit.NSColorWell', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'color': UiPropSpec(name='color', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Selected color as #RRGGBB in sRGB. Default #000000.'), 'style': UiPropSpec(name='style', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc="One of 'default', 'minimal' or 'expanded'; macOS 13 or later, else ignored. Default 'default'."), 'enabled': UiPropSpec(name='enabled', annotation=TypeRef(expr='bool', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Whether the control accepts user input. Default True.'), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'motion': UiPropSpec(name='motion', annotation=TypeRef('_motion.BackgroundMotion | _motion.Motion', value=_motion.BackgroundMotion | _motion.Motion), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Inherit when omitted. Layout on segmented applies to Magic Tabs headers.'), 'background': UiPropSpec(name='background', annotation=TypeRef(expr='str | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Layer background in #RRGGBB or #RRGGBBAA. None clears.')}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_change': UiEventSpec(name='on_change', signal_name='activate:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
        'date_picker': UiWidgetSpec(kind='date_picker', mounted_type_name='AppKit.NSDatePicker', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'value': UiPropSpec(name='value', annotation=TypeRef(expr='datetime | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Shown date and time as a naive local datetime or an aware datetime. None leaves the current value. Default None.'), 'style': UiPropSpec(name='style', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc="One of 'stepper' (text field and stepper), 'textual' or 'graphical' (calendar and clock). Default 'stepper'."), 'elements': UiPropSpec(name='elements', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc="One of 'date', 'time' or 'datetime'. Default 'datetime'."), 'enabled': UiPropSpec(name='enabled', annotation=TypeRef(expr='bool', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Whether the control accepts user input. Default True.'), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'motion': UiPropSpec(name='motion', annotation=TypeRef('_motion.BackgroundMotion | _motion.Motion', value=_motion.BackgroundMotion | _motion.Motion), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Inherit when omitted. Layout on segmented applies to Magic Tabs headers.'), 'background': UiPropSpec(name='background', annotation=TypeRef(expr='str | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Layer background in #RRGGBB or #RRGGBBAA. None clears.')}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_change': UiEventSpec(name='on_change', signal_name='activate:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        pass
    @classmethod
    @pyrolyze
    def color_well(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        color: str | MissingType = MISSING,
        style: str | MissingType = MISSING,
        enabled: bool | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_change: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for color_well.

        Props:
            color: Selected color as #RRGGBB in sRGB. Default #000000.
            style: One of 'default', 'minimal' or 'expanded'; macOS 13 or later, else
                ignored. Default 'default'.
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
        call_native(cls.__element)(kind='color_well', kwds={'frame': frame, 'color': color, 'style': style, 'enabled': enabled, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'motion': motion, 'background': background, 'on_change': on_change, 'on_mount': on_mount, 'on_unmount': on_unmount})

    @classmethod
    @pyrolyze
    def date_picker(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: datetime | None | MissingType = MISSING,
        style: str | MissingType = MISSING,
        elements: str | MissingType = MISSING,
        enabled: bool | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_change: PyrolyzeHandler[[datetime], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for date_picker.

        Props:
            value: Shown date and time as a naive local datetime or an aware datetime.
                None leaves the current value. Default None.
            style: One of 'stepper' (text field and stepper), 'textual' or 'graphical'
                (calendar and clock). Default 'stepper'.
            elements: One of 'date', 'time' or 'datetime'. Default 'datetime'.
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
        call_native(cls.__element)(kind='date_picker', kwds={'frame': frame, 'value': value, 'style': style, 'elements': elements, 'enabled': enabled, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'motion': motion, 'background': background, 'on_change': on_change, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = 'fa5f6908bcc143850e12647b80b8b945ff26e4735abe178052f2d2b8259544ca'
