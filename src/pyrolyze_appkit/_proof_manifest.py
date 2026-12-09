"""Bounded A1 role/signature proposal, not the generated public catalog.

Window is host-owned and excluded from engine admission. Frame changes remount;
title/value/checked/spacing are mutable. Orientation, button behavior and editing
configuration belong to the role, not to caller-settable properties. The private
engine owns ordered stack synchronization and single-child view placement.
"""

from inspect import Parameter, Signature

from frozendict import frozendict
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


def proof_specs():
    frame = UiParamSpec('frame', TypeRef('tuple'), 'MISSING')
    stack_params = tuple(MountParamSpec(name, TypeRef(annotation), keyed=False, default_repr='None', doc=doc)
                         for name, annotation, doc in _STACK_PARAMS)
    size_props = tuple(UiPropSpec(name, TypeRef('float | None'), PropMode.CREATE_UPDATE, doc=doc)
                       for name, doc in _SIZE_PROPS)

    def spec(kind, native, props=(), events=(), children=ChildPolicy.NONE):
        views = MountPointSpec(
            'views', TypeRef('AppKit.NSView'),
            params=stack_params if children is ChildPolicy.ORDERED else (),
            max_children=1 if children is ChildPolicy.SINGLE else None,
            mutation_policy=MountMutationPolicy.SYNC_PREFERRED,
        )
        container = children is not ChildPolicy.NONE
        frame_prop = UiPropSpec('frame', TypeRef('tuple'), PropMode.CREATE_ONLY_REMOUNT,
                                constructor_name='frame', affects_identity=True)
        return UiWidgetSpec(
            kind, 'AppKit.' + native, frozendict(frame=frame),
            frozendict((p.name, p) for p in (frame_prop, *props, *size_props)), frozendict(), children,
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

    return frozendict({
        'view': spec('view', 'NSView', children=ChildPolicy.SINGLE),
        'row': spec('row', 'NSStackView', (prop('spacing', 'setSpacing_', 'spacing', 'float'),),
                    children=ChildPolicy.ORDERED),
        'column': spec('column', 'NSStackView', (prop('spacing', 'setSpacing_', 'spacing', 'float'),),
                       children=ChildPolicy.ORDERED),
        'button': spec('button', 'NSButton', (prop('title', 'setTitle_', 'title'),),
                       (UiEventSpec('on_click', 'activate:'),)),
        'toggle': spec('toggle', 'NSButton', (
            prop('title', 'setTitle_', 'title'), prop('checked', 'setState_', 'state', 'bool'),
        ), (UiEventSpec('on_toggle', 'activate:', EventPayloadPolicy.FIRST_ARG),)),
        'label': spec('label', 'NSTextField', (prop('value', 'setStringValue_', 'stringValue'),)),
        'text': spec('text', 'NSTextField', (prop('value', 'setStringValue_', 'stringValue'),),
                     (UiEventSpec('on_edit', 'controlTextDidChange:', EventPayloadPolicy.FIRST_ARG),)),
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
    signatures = {}
    for kind, spec in proof_specs().items():
        params = [Parameter(name, Parameter.KEYWORD_ONLY, default=MISSING,
                            annotation=prop.annotation.expr + ' | MissingType')
                  for name, prop in spec.props.items()]
        params.extend(Parameter(name, Parameter.KEYWORD_ONLY, default=MISSING,
                                annotation=handlers[name] + ' | None | MissingType')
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
