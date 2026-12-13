"""Bounded A1 role/signature proposal, not the generated public catalog.

Window is host-owned and excluded from engine admission. Frame changes remount;
title/value/checked/spacing are mutable. Orientation, button behavior and editing
configuration belong to the role, not to caller-settable properties. The private
engine owns ordered stack synchronization and single-child view placement.

The demo catalog kinds (``_DEMO_KINDS``) follow the same shape; their props are
setterless and applied by per-kind controllers in ``native_kinds``. See
dev-docs/AppKitDemoCatalogAdditions.md.
"""

from inspect import Parameter, Signature

from frozendict import frozendict
from pyrolyze import motion as _motion
from pyrolyze.api import MISSING
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountParamSpec, MountPointSpec,
    PropMode, TypeRef, UiEventSpec, UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)


# Per-child arrangement values on a row or column. Unkeyed, so they never change
# child identity; the 'None' default lets an author leave any of them out.
# Each 'doc' carries the design's Stack Parameters rules: valid values, meaning, removal.
_RESTORE = ('None, or leaving it out, leaves it unmanaged; removing a value restores what the child had '
            'before the backend first set it, overwriting any change made since.')
_STACK_PARAMS = (
    ('stretch', 'int | None', 'An integer of 0 or more: weight of the free space along the stack axis, '
                              'shared among siblings with a positive weight; 0 or None means not weighted. '
                              'Also sets the child\'s axis hugging to 1 unless hugging is given. An '
                              'unweighted sibling keeps its size only if it has an intrinsic size along the '
                              'axis or size props; an editable text or a plain view does not, so weight every '
                              'expanding child or give it size props.'),
    ('hugging', 'float | None', '1 to 1000: how strongly the child resists growing beyond its natural size '
                                'along the stack axis; see pyrolyze_appkit.layout.LayoutPriority. ' + _RESTORE),
    ('compression', 'float | None', '1 to 1000: how strongly the child resists shrinking below its natural '
                                    'size along the stack axis; see pyrolyze_appkit.layout.LayoutPriority. '
                                    + _RESTORE),
    ('spacing_after', 'float | None', 'A finite number of 0 or more: points of space between this child and '
                                      'the next. None, or leaving it out, leaves it unmanaged; removing a '
                                      'value restores AppKit\'s default spacing, overwriting any change made '
                                      'since.'),
    ('visibility', 'float | None', '0 to 1000: how readily the stack detaches the child when space runs out; '
                                   '1000 never detaches and 0 is always detached; see '
                                   'pyrolyze_appkit.layout.VisibilityPriority. None, or leaving it out, leaves '
                                   'it unmanaged; removing a value restores AppKit\'s default (never detached), '
                                   'overwriting any change made since.'),
)
_ENABLED = ('enabled', 'bool', 'Whether the control accepts user input. Default True.')
# Demo catalog kinds: (kind, native class, child policy, props, events). Their
# props have no native setter, so core skips them; the AppKit engine applies them
# through the kind's controller in native_kinds.py. Each event is
# (name, native signal, handler payload annotation).
_DEMO_KINDS = (
    ('box', 'pyrolyze_appkit.native_kinds.AppKitBox', ChildPolicy.SINGLE, (
        ('title', 'str', 'Title drawn on the box border; an empty title hides the title. Default empty.'),
    ), ()),
    ('code_view', 'AppKit.NSScrollView', ChildPolicy.NONE, (
        ('value', 'str', 'The whole text. A changed value is applied as one undoable replacement of the '
                         'differing middle, so the caret and scroll position survive. Default empty.'),
        ('editable', 'bool', 'Whether the user can edit the text. Default True.'),
        ('highlights', 'tuple[tuple[int, int, str], ...]',
         'Full-width line backgrounds as (first_line, end_line, color): zero-based lines, end exclusive; '
         'first_line equal to end_line draws a thin marker at that boundary. Color is #RRGGBB or #RRGGBBAA. '
         'Default ().'),
        ('top_line', 'int | None', 'Scroll so this zero-based line is the first visible line; applied when the '
                                   'value changes. None leaves scrolling to the user. Default None.'),
        ('font_size', 'float', 'Point size of the monospaced system font. Default 12.'),
    ), (
        ('on_edit', 'textDidChange:', 'str'),
        ('on_scroll', 'NSViewBoundsDidChangeNotification', 'int'),
        ('on_select_line', 'textViewDidChangeSelection:', 'int'),
    )),
    ('color_well', 'AppKit.NSColorWell', ChildPolicy.NONE, (
        ('color', 'str', 'Selected color as #RRGGBB in sRGB. Default #000000.'),
        ('style', 'str', "One of 'default', 'minimal' or 'expanded'; macOS 13 or later, else ignored. "
                         "Default 'default'."),
        _ENABLED,
    ), (('on_change', 'activate:', 'str'),)),
    ('date_picker', 'AppKit.NSDatePicker', ChildPolicy.NONE, (
        ('value', 'datetime | None', 'Shown date and time as a naive local datetime or an aware datetime. '
                                     'None leaves the current value. Default None.'),
        ('style', 'str', "One of 'stepper' (text field and stepper), 'textual' or 'graphical' "
                         "(calendar and clock). Default 'stepper'."),
        ('elements', 'str', "One of 'date', 'time' or 'datetime'. Default 'datetime'."),
        _ENABLED,
    ), (('on_change', 'activate:', 'datetime'),)),
    ('level', 'AppKit.NSLevelIndicator', ChildPolicy.NONE, (
        ('value', 'float', 'Current level. Default 0.'),
        ('min_value', 'float', 'Lowest level. Default 0.'),
        ('max_value', 'float', 'Highest level. Default 5.'),
        ('warning', 'float | None', 'Level from which the capacity styles draw the warning color. Default None.'),
        ('critical', 'float | None', 'Level from which the capacity styles draw the critical color. '
                                     'Default None.'),
        ('style', 'str', "One of 'continuous', 'discrete', 'relevancy' or 'rating'. Default 'continuous'."),
        ('editable', 'bool', 'Whether the user can set the level by clicking or dragging. Default False.'),
        ('tick_marks', 'int', 'Number of tick marks below the indicator. Default 0.'),
    ), (('on_change', 'activate:', 'float'),)),
    ('paragraph', 'AppKit.NSTextField', ChildPolicy.NONE, (
        ('value', 'str', 'Read-only text that wraps onto several lines. Default empty.'),
        ('style', 'str', "Font: one of 'body', 'headline', 'title', 'large_title', 'caption', 'monospaced' "
                         "or 'display' (large monospaced). Default 'body'."),
        ('alignment', 'str', "One of 'left', 'center' or 'right'. Default 'left'."),
        ('color', 'str | None', 'Text color as #RRGGBB or #RRGGBBAA; None uses the system label color. '
                                'Default None.'),
        ('wrap_width', 'float', 'Preferred wrapping width in points; 0 wraps at the width layout gives. '
                                'Default 0.'),
    ), ()),
    ('path_control', 'AppKit.NSPathControl', ChildPolicy.NONE, (
        ('path', 'str', 'Absolute file system path to show; empty shows nothing. Default empty.'),
        ('style', 'str', "One of 'standard' (breadcrumb) or 'popup'. Default 'standard'."),
        _ENABLED,
    ), (('on_select', 'activate:', 'str'),)),
    ('popup', 'AppKit.NSPopUpButton', ChildPolicy.NONE, (
        ('items', 'tuple[str, ...]', 'Item titles in order; titles must be unique. Default ().'),
        ('selected', 'str | None', 'Title of the selected item; None or an unknown title selects nothing. '
                                   'Default None.'),
        _ENABLED,
    ), (('on_select', 'activate:', 'str'),)),
    ('progress', 'AppKit.NSProgressIndicator', ChildPolicy.NONE, (
        ('value', 'float | None', 'Progress from 0 to max_value; None shows an animated indeterminate '
                                  'indicator. Default None.'),
        ('max_value', 'float', 'Value of complete progress. Default 100.'),
        ('style', 'str', "One of 'bar' or 'spinner'. Default 'bar'."),
    ), ()),
    ('segmented', 'AppKit.NSSegmentedControl', ChildPolicy.NONE, (
        ('labels', 'tuple[str, ...]', 'Segment labels in order. Default ().'),
        ('selected', 'int | None', 'Index of the selected segment; None selects none. Default None.'),
        _ENABLED,
    ), (('on_select', 'activate:', 'int'),)),
    ('slider', 'AppKit.NSSlider', ChildPolicy.NONE, (
        ('value', 'float', 'Current value. Default 0.'),
        ('min_value', 'float', 'Lowest value. Default 0.'),
        ('max_value', 'float', 'Highest value. Default 100.'),
        ('circular', 'bool', 'Draw a circular knob, for example for an angle. Default False.'),
        ('vertical', 'bool', 'Lay a linear slider out vertically. Default False.'),
        ('tick_marks', 'int', 'Number of tick marks. Default 0.'),
        ('snap', 'bool', 'Allow only tick mark values. Default False.'),
        _ENABLED,
    ), (('on_change', 'activate:', 'float'),)),
    ('stepper', 'AppKit.NSStepper', ChildPolicy.NONE, (
        ('value', 'float', 'Current value. Default 0.'),
        ('min_value', 'float', 'Lowest value. Default 0.'),
        ('max_value', 'float', 'Highest value. Default 100.'),
        ('increment', 'float', 'Step per click. Default 1.'),
        ('wraps', 'bool', 'Wrap around past either end. Default False.'),
        _ENABLED,
    ), (('on_change', 'activate:', 'float'),)),
    ('switch', 'AppKit.NSSwitch', ChildPolicy.NONE, (
        ('checked', 'bool', 'Whether the switch is on. Default False.'),
        _ENABLED,
    ), (('on_toggle', 'activate:', 'bool'),)),
    ('token_field', 'AppKit.NSTokenField', ChildPolicy.NONE, (
        ('tokens', 'tuple[str, ...]', 'Tokens in order. Default ().'),
        ('placeholder', 'str', 'Text shown while there are no tokens. Default empty.'),
        _ENABLED,
    ), (('on_change', 'activate:', 'tuple[str, ...]'),)),
)
DEMO_KIND_NAMES = frozenset(entry[0] for entry in _DEMO_KINDS)
# One line per (kind, mount point), printed under "Children:" in the generated
# docstrings. The generator refuses a mount point that has no entry here.
_DEFAULT_MOUNT = 'the default mount, so children need no mount() call'
MOUNT_NOTES = frozendict({
    ('grid', 'views'): 'Child views in row-major order, filling the configured columns.',
    ('view', 'views'): (f'At most one child view; {_DEFAULT_MOUNT}. The child is placed at its own frame '
                        '(its frame argument); size props have no effect here.'),
    ('row', 'views'): (f'Any number of child views, arranged leading to trailing in order; {_DEFAULT_MOUNT} '
                       'unless they set child parameters.'),
    ('column', 'views'): (f'Any number of child views, arranged top to bottom in order; {_DEFAULT_MOUNT} '
                          'unless they set child parameters.'),
    ('box', 'views'): (f'At most one child view; {_DEFAULT_MOUNT}. The child is pinned to all four edges of '
                       "the box's content area, so inside a row or column the box takes its size from the "
                       'child. Put a row or column in the box to hold several views.'),
})
# Size props take effect only inside a row or column. They have no native setter,
# so core skips them; the AppKit engine applies them as constraints.
_SIZE_NOTE = ('0 or more; a minimum may not exceed the maximum. Unset by default. Takes effect only while '
              'the view is arranged in a row or column; elsewhere it is recorded but has no effect. The '
              'constraint is required: in a root stack it can make content larger than the window, which '
              'clips it, and conflicting sizes across nested views are not checked. Leaving the prop out of '
              'a later render keeps the current value; None removes the constraint.')
_SIZE_PROPS = (
    ('min_width', 'Minimum width in points. ' + _SIZE_NOTE),
    ('max_width', 'Maximum width in points. ' + _SIZE_NOTE),
    ('min_height', 'Minimum height in points. ' + _SIZE_NOTE),
    ('max_height', 'Maximum height in points. ' + _SIZE_NOTE),
)


MOTION_TYPES = {
    '_motion.BackgroundMotion | _motion.Motion': _motion.BackgroundMotion | _motion.Motion,
    '_motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion':
        _motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion,
    '_motion.ButtonMotion | _motion.BackgroundMotion | _motion.Motion':
        _motion.ButtonMotion | _motion.BackgroundMotion | _motion.Motion,
}


def proof_specs():
    frame = UiParamSpec('frame', TypeRef('tuple'), 'MISSING')
    stack_params = tuple(MountParamSpec(name, TypeRef(annotation), keyed=False, default_repr='None', doc=doc)
                         for name, annotation, doc in _STACK_PARAMS)
    size_props = tuple(UiPropSpec(name, TypeRef('float | None'), PropMode.CREATE_UPDATE, doc=doc)
                       for name, doc in _SIZE_PROPS)

    def spec(kind, native, props=(), events=(), children=ChildPolicy.NONE, module='AppKit.'):
        views = MountPointSpec(
            'views', TypeRef('AppKit.NSView'),
            params=stack_params if kind in ('row', 'column') else (),
            max_children=1 if children is ChildPolicy.SINGLE else None,
            mutation_policy=MountMutationPolicy.SYNC_PREFERRED,
        )
        container = children is not ChildPolicy.NONE
        frame_prop = UiPropSpec('frame', TypeRef('tuple'), PropMode.CREATE_ONLY_REMOUNT,
                                constructor_name='frame', affects_identity=True)
        expr = '_motion.BackgroundMotion | _motion.Motion'
        if kind in ('row', 'column', 'grid', 'segmented'):
            expr = '_motion.LayoutMotion | ' + expr
        elif kind in ('button', 'toggle', 'switch'):
            expr = '_motion.ButtonMotion | ' + expr
        motion = UiPropSpec('motion', TypeRef(expr, value=MOTION_TYPES[expr]), PropMode.CREATE_UPDATE,
                            doc='Inherit when omitted. Layout on segmented applies to Magic Tabs headers.')
        background = role('background', 'str | None', 'Layer background in #RRGGBB or #RRGGBBAA. None clears.')
        return UiWidgetSpec(
            kind, module + native, frozendict(frame=frame),
            frozendict((p.name, p) for p in (frame_prop, *props, *size_props, motion, background)), frozendict(), children,
            frozendict((e.name, e) for e in events),
            frozendict(views=views) if container else frozendict(),
            'views' if container else None,
            ('views',) if container else (),
            UiLifecycleSpec(),
        )

    def prop(name, setter, getter, annotation='str'):
        return UiPropSpec(name, TypeRef(annotation), PropMode.CREATE_UPDATE,
                          setter_kind=AccessorKind.METHOD, setter_name=setter,
                          getter_kind=AccessorKind.METHOD, getter_name=getter)

    def role(name, annotation, doc):
        return UiPropSpec(name, TypeRef(annotation), PropMode.CREATE_UPDATE, doc=doc)

    demo = {
        kind: spec(kind, native, tuple(role(*entry) for entry in props),
                   tuple(UiEventSpec(name, signal, EventPayloadPolicy.FIRST_ARG) for name, signal, _ in events),
                   children, module='')
        for kind, native, children, props, events in _DEMO_KINDS
    }
    return frozendict({
        'view': spec('view', 'NSView', children=ChildPolicy.SINGLE),
        'grid': spec('grid', 'NSGridView', (
            role('columns', 'int', 'Positive column count, initially two.'),
            role('spacing', 'float', 'Nonnegative gap between rows and columns.'),
        ), children=ChildPolicy.ORDERED),
        'row': spec('row', 'NSStackView', (prop('spacing', 'setSpacing_', 'spacing', 'float'),),
                    children=ChildPolicy.ORDERED),
        'column': spec('column', 'NSStackView', (prop('spacing', 'setSpacing_', 'spacing', 'float'),),
                       children=ChildPolicy.ORDERED),
        'button': spec('button', 'NSButton', (
            prop('title', 'setTitle_', 'title'),
            UiPropSpec('enabled', TypeRef('bool'), PropMode.CREATE_UPDATE,
                       setter_kind=AccessorKind.METHOD, setter_name='setEnabled_',
                       getter_kind=AccessorKind.METHOD, getter_name='isEnabled', doc=_ENABLED[2]),
        ), (UiEventSpec('on_click', 'activate:'),)),
        'toggle': spec('toggle', 'NSButton', (
            prop('title', 'setTitle_', 'title'), prop('checked', 'setState_', 'state', 'bool'),
        ), (UiEventSpec('on_toggle', 'activate:', EventPayloadPolicy.FIRST_ARG),)),
        'label': spec('label', 'NSTextField', (prop('value', 'setStringValue_', 'stringValue'),)),
        'text': spec('text', 'NSTextField', (prop('value', 'setStringValue_', 'stringValue'),),
                     (UiEventSpec('on_edit', 'controlTextDidChange:', EventPayloadPolicy.FIRST_ARG),)),
        **demo,
    })


def proof_window_spec():
    """Host initializer keyword order is significant to PyObjC construction."""
    params = (
        UiParamSpec('contentRect', TypeRef('tuple'), '((0, 0), (320, 160))'),
        UiParamSpec('styleMask', TypeRef('int'),
                    'AppKit.NSWindowStyleMaskTitled | AppKit.NSWindowStyleMaskResizable'),
        UiParamSpec('backing', TypeRef('int'), 'AppKit.NSBackingStoreBuffered'),
        UiParamSpec('defer', TypeRef('bool'), 'False'),
    )
    title = UiPropSpec('title', TypeRef('str'), PropMode.CREATE_ONLY,
                       setter_kind=AccessorKind.METHOD, setter_name='setTitle_',
                       getter_kind=AccessorKind.METHOD, getter_name='title')
    content = MountPointSpec('content', TypeRef('AppKit.NSView'), min_children=1,
                             max_children=1, apply_method_name='setContentView_')
    return UiWidgetSpec(
        'window', 'AppKit.NSWindow', frozendict((p.name, p) for p in params),
        frozendict(title=title), frozendict(), ChildPolicy.SINGLE,
        mount_points=frozendict(content=content), default_child_mount_point_name='content',
        default_attach_mount_point_names=('content',),
    )


def proof_signatures():
    """Private author proposal; window is a host option, never a reactive call.

    MISSING retains the native/effective value. None explicitly clears a handler.
    Toggle state and payload are strictly two-state bools, not AppKit integers.
    """
    handlers = {
        'on_click': 'PyrolyzeHandler[[], None]',
        'on_toggle': 'PyrolyzeHandler[[bool], None]',
        'on_edit': 'PyrolyzeHandler[[str], None]',
    }
    payloads = {(kind, name): payload for kind, _, _, _, events in _DEMO_KINDS for name, _, payload in events}
    signatures = {}
    for kind, spec in proof_specs().items():
        params = [Parameter(name, Parameter.KEYWORD_ONLY, default=MISSING,
                            annotation=prop.annotation.expr + ' | MissingType')
                  for name, prop in spec.props.items()]
        params.extend(Parameter(name, Parameter.KEYWORD_ONLY, default=MISSING,
                                annotation=(handlers[name] if (kind, name) not in payloads
                                            else f'PyrolyzeHandler[[{payloads[kind, name]}], None]')
                                + ' | None | MissingType')
                      for name in spec.events)
        # Lifecycle handlers receive the mounted NSView; Any keeps generated source AppKit-free.
        params.extend(Parameter(name, Parameter.KEYWORD_ONLY, default=MISSING,
                                annotation='PyrolyzeHandler[[Any], None] | None | MissingType')
                      for name in (spec.lifecycle.mount_prop, spec.lifecycle.unmount_prop))
        signatures[kind] = Signature(params)
    signatures['window'] = Signature((
        Parameter('content_rect', Parameter.KEYWORD_ONLY, default=((0, 0), (320, 160)), annotation=tuple),
        Parameter('title', Parameter.KEYWORD_ONLY, default='', annotation=str),
    ))
    return frozendict(signatures)
