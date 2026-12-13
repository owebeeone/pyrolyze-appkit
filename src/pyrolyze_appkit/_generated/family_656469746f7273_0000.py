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
    UI_INTERFACE = UiInterface(name='AppKitA1UiLibrary', owner=None, entries=frozendict({'code_view': UiInterfaceEntry(public_name='code_view', kind='code_view')}))
    WIDGET_SPECS: ClassVar[frozendict[str, UiWidgetSpec]] = frozendict({
        'code_view': UiWidgetSpec(kind='code_view', mounted_type_name='AppKit.NSScrollView', constructor_params=frozendict({'frame': UiParamSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), default_repr='MISSING')}), props=frozendict({'frame': UiPropSpec(name='frame', annotation=TypeRef(expr='tuple', value=None), mode=PropMode.CREATE_ONLY_REMOUNT, constructor_name='frame', setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=True, doc=None), 'value': UiPropSpec(name='value', annotation=TypeRef(expr='str', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='The whole text. A changed value is applied as one undoable replacement of the differing middle, so the caret and scroll position survive. Default empty.'), 'editable': UiPropSpec(name='editable', annotation=TypeRef(expr='bool', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Whether the user can edit the text. Default True.'), 'highlights': UiPropSpec(name='highlights', annotation=TypeRef(expr='tuple[tuple[int, int, str], ...]', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Full-width line backgrounds as (first_line, end_line, color): zero-based lines, end exclusive; first_line equal to end_line draws a thin marker at that boundary. Color is #RRGGBB or #RRGGBBAA. Default ().'), 'top_line': UiPropSpec(name='top_line', annotation=TypeRef(expr='int | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Scroll so this zero-based line is the first visible line; applied when the value changes. None leaves scrolling to the user. Default None.'), 'font_size': UiPropSpec(name='font_size', annotation=TypeRef(expr='float', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Point size of the monospaced system font. Default 12.'), 'min_width': UiPropSpec(name='min_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_width': UiPropSpec(name='max_width', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum width in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'min_height': UiPropSpec(name='min_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Minimum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'max_height': UiPropSpec(name='max_height', annotation=TypeRef(expr='float | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Maximum height in points. 0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while the view is arranged in a row or column; elsewhere it is recorded but has no effect. The constraint is required: in a root stack it can make content larger than the window, which clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of a later render keeps the current value; None removes the constraint.'), 'motion': UiPropSpec(name='motion', annotation=TypeRef('_motion.BackgroundMotion | _motion.Motion', value=_motion.BackgroundMotion | _motion.Motion), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Inherit when omitted. Layout on segmented applies to Magic Tabs headers.'), 'background': UiPropSpec(name='background', annotation=TypeRef(expr='str | None', value=None), mode=PropMode.CREATE_UPDATE, constructor_name=None, setter_kind=None, setter_name=None, getter_kind=None, getter_name=None, affects_identity=False, doc='Layer background in #RRGGBB or #RRGGBBAA. None clears.')}), methods=frozendict({}), child_policy=ChildPolicy.NONE, events=frozendict({'on_edit': UiEventSpec(name='on_edit', signal_name='textDidChange:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=()), 'on_scroll': UiEventSpec(name='on_scroll', signal_name='NSViewBoundsDidChangeNotification', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=()), 'on_select_line': UiEventSpec(name='on_select_line', signal_name='textViewDidChangeSelection:', payload_policy=EventPayloadPolicy.FIRST_ARG, arg_types=(), source_path=())}), mount_points=frozendict({}), default_child_mount_point_name=None, default_attach_mount_point_names=(), lifecycle=UiLifecycleSpec(mount_prop='on_mount', unmount_prop='on_unmount')),
    })
    class mounts:
        pass
    @classmethod
    @pyrolyze
    def code_view(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: str | MissingType = MISSING,
        editable: bool | MissingType = MISSING,
        highlights: tuple[tuple[int, int, str], ...] | MissingType = MISSING,
        top_line: int | None | MissingType = MISSING,
        font_size: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_edit: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
        on_scroll: PyrolyzeHandler[[int], None] | None | MissingType = MISSING,
        on_select_line: PyrolyzeHandler[[int], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for code_view.

        Props:
            value: The whole text. A changed value is applied as one undoable
                replacement of the differing middle, so the caret and scroll position
                survive. Default empty.
            editable: Whether the user can edit the text. Default True.
            highlights: Full-width line backgrounds as (first_line, end_line, color):
                zero-based lines, end exclusive; first_line equal to end_line draws a
                thin marker at that boundary. Color is #RRGGBB or #RRGGBBAA. Default ().
            top_line: Scroll so this zero-based line is the first visible line; applied
                when the value changes. None leaves scrolling to the user. Default None.
            font_size: Point size of the monospaced system font. Default 12.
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
        call_native(cls.__element)(kind='code_view', kwds={'frame': frame, 'value': value, 'editable': editable, 'highlights': highlights, 'top_line': top_line, 'font_size': font_size, 'min_width': min_width, 'max_width': max_width, 'min_height': min_height, 'max_height': max_height, 'motion': motion, 'background': background, 'on_edit': on_edit, 'on_scroll': on_scroll, 'on_select_line': on_select_line, 'on_mount': on_mount, 'on_unmount': on_unmount})

GENERATION = 'fa5f6908bcc143850e12647b80b8b945ff26e4735abe178052f2d2b8259544ca'
