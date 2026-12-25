"""Native AppKit host and engine for committed Pyrolyze UI trees."""

from collections import ChainMap
from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field, replace
from math import isfinite
import sys
import weakref

if sys.platform != 'darwin':
    raise RuntimeError('The Pyrolyze AppKit backend requires macOS')
try:
    import AppKit
    from Foundation import NSObject
    from PyObjCTools import AppHelper
except ImportError as error:
    raise RuntimeError('Install pyobjc-framework-Cocoa to run the Pyrolyze AppKit backend') from error

from pyrolyze.api import MISSING, ComponentMetadata, UIElement
from pyrolyze.motion import MOTION_POLICY, MotionPolicy, _Binding, _validate_policy
from pyrolyze.backends.model import TypeRef
from pyrolyze.backends.mountable_engine import MountableEngine, MountedMountableNode
from pyrolyze.backends.mounts import mount_values_for
from pyrolyze.runtime import AppContextStore, DirectRenderContext, RenderContext, dirtyof, is_direct_mode

try:
    from pyrolyze.backends.windows import (
        WINDOW_ICON_KIND, WINDOW_KIND, WINDOW_ROOT_KIND, WindowIconImages, WindowSet, make_window_specs,
    )
except ModuleNotFoundError as error:
    # The original view-root API also supports Pyrolyze versions before WindowRoot.
    if error.name != 'pyrolyze.backends.windows':
        raise
    WindowSet = None

from ._contracts import MainThreadBoundary
from ._proof_manifest import DEMO_KIND_NAMES, proof_window_spec
from .generated_library import AppKitUiLibrary
from .managed_window import ManagedAppKitWindow
from .placement import (
    SIZE_PROPS, SizeLayouts, StackDefaults, StackLayouts, apply_stack_values, apply_stretch,
    arrive_axis_value, deactivate_stretch, validate_views_params,
)


class _Target(NSObject):
    def activate_(self, sender):
        try:
            self.invoke(sender)
        except Exception as error:
            self.report_failure(error)

    def controlTextDidChange_(self, notification):
        try:
            self.invoke(notification)
        except Exception as error:
            self.report_failure(error)

    def controlTextDidEndEditing_(self, notification):
        try:
            self.finish_editing(notification.object())
        except Exception as error:
            self.report_failure(error)


# The prop each kind writes back after native editing; see ``update``. The demo
# entries match each controller's ``value_prop``.
_VALUE_PROPS = {'toggle': 'checked', 'text': 'value', 'code_view': 'value', 'color_well': 'color',
                'date_picker': 'value', 'level': 'value', 'path_control': 'path', 'popup': 'selected',
                'segmented': 'selected', 'slider': 'value', 'stepper': 'value', 'switch': 'checked',
                'token_field': 'tokens'}


def _controller_type(kind):
    """The controller class of a demo catalog kind, else ``None``.

    Controllers subclass AppKit classes, so they load on first use of a demo kind.
    """
    if kind not in DEMO_KIND_NAMES:
        return None
    from .native_kinds import KIND_CONTROLLERS
    return KIND_CONTROLLERS[kind]


def _stack_defaults():
    # Read lazily, only when a managed spacing or visibility is restored.
    return StackDefaults(
        spacing_after=AppKit.NSStackViewSpacingUseDefault,
        visibility=AppKit.NSStackViewVisibilityPriorityMustHold,
    )


class _AppKitEngine(MountableEngine):
    def __init__(self, boundary, close_dispatcher):
        self.boundary = boundary
        self._close_dispatcher = close_dispatcher
        self.connections = {}
        self._retired_connections = {}
        self.objects = {}
        self.motion_policy = MotionPolicy()
        self.motions = {}
        self.placement_probe = None
        self._writing = set()
        self._pending_text = {}
        self._lifecycle_errors: list[Exception] = []
        self._disposal_deferred = False
        self._dispose_now = self.dispose
        # Backend-owned stack values: what the engine changed on each stack's
        # arranged children, so it can restore and re-assert them.
        self.stack_layouts = StackLayouts()
        # Backend-owned size constraints, per view.
        self.size_layouts = SizeLayouts()
        # Direct remount marks: id(node) -> node for each node whose
        # direct_remount_node is running, and the hugging and compression
        # arrivals step 3 deferred for it, name -> (stack, view, value).
        self._remount_marks = {}
        self._deferred_axis = {}
        # Demo catalog kinds: id(native) -> the controller applying its props.
        self.controllers = {}
        specs = AppKitUiLibrary.WIDGET_SPECS
        if WindowSet is not None:
            content_type = TypeRef('AppKit.NSView', AppKit.NSView)
            specs = ChainMap(make_window_specs(ManagedAppKitWindow, content_type), specs)
        super().__init__(specs, connect_event_signal=self.connect,
                         capture_placement=self._capture_native_placement,
                         restore_placement=self._restore_native_placement,
                         dispose_mountable=self._dispose_unless_deferred)

    def _create_mountable(self, spec, props):
        self.boundary.assert_main_thread()
        self._validate_role_props(spec, props)
        # Track construction before setters/events can fail, including partial trees.
        if WindowSet is not None and spec.kind == WINDOW_ROOT_KIND:
            native = WindowSet()
        elif WindowSet is not None and spec.kind == WINDOW_KIND:
            native = ManagedAppKitWindow(self.boundary, self._close_dispatcher)
        elif WindowSet is not None and spec.kind == WINDOW_ICON_KIND:
            return WindowIconImages(props['images'])
        elif spec.kind == 'grid' or (spec.kind in ('row', 'column') and hasattr(AppKit.NSStackView, 'layout')):
            from .motion import PyrolyzeGrid, PyrolyzeStack
            cls = PyrolyzeGrid if spec.kind == 'grid' else PyrolyzeStack
            native = cls.alloc().initWithFrame_(props.get('frame', ((0, 0), (240, 40))))
        else:
            native = self._mountable_type_for(spec)(frame=props.get('frame', ((0, 0), (240, 40))))
        self.objects[id(native)] = native
        controller_type = _controller_type(spec.kind)
        if controller_type is not None:
            self.controllers[id(native)] = controller_type(native)
        if spec.kind == 'row':
            native.setOrientation_(AppKit.NSUserInterfaceLayoutOrientationHorizontal)
        elif spec.kind == 'column':
            native.setOrientation_(AppKit.NSUserInterfaceLayoutOrientationVertical)
        elif spec.kind == 'button':
            native.setButtonType_(AppKit.NSButtonTypeMomentaryPushIn)
        elif spec.kind == 'toggle':
            native.setButtonType_(AppKit.NSButtonTypeSwitch)
            native.setAllowsMixedState_(False)
            native.setState_(AppKit.NSControlStateValueOff)
        elif spec.kind in ('label', 'text'):
            editable = spec.kind == 'text'
            native.setEditable_(editable)
            native.setSelectable_(editable)
            native.setBezeled_(editable)
            native.setDrawsBackground_(editable)
            native.setUsesSingleLineMode_(True)
        self._apply_mount_props(native, spec, props)
        self._apply_mount_events(native, spec, props)
        return native

    def _call_lifecycle_handler(self, handler: object, mountable: object) -> None:
        # The host raises these once the native tree is committed, so a raising
        # handler is never mistaken for a native apply failure.
        if not callable(handler):
            return
        try:
            handler(mountable)
        except Exception as error:
            self._lifecycle_errors.append(error)

    def take_lifecycle_errors(self) -> list[Exception]:
        """Return and forget the lifecycle handler errors collected so far."""
        errors, self._lifecycle_errors = self._lifecycle_errors, []
        return errors

    @contextmanager
    def _operation_scope(self) -> Iterator[None]:
        self.boundary.assert_main_thread()
        yield

    def _is_value_prop(self, mountable: object, spec, prop) -> bool:
        if spec.kind == 'toggle' and prop.name == 'checked':
            return True
        if spec.kind == 'text' and prop.name == 'value':
            return True
        return super()._is_value_prop(mountable, spec, prop)

    def reassert_value_props(self, mountable: object) -> None:
        self.boundary.assert_main_thread()
        node = self._event_nodes.get(id(mountable))
        if node is None:
            return
        name = _VALUE_PROPS.get(node.spec.kind)
        if (
            name is not None
            and name in node.effective_props
            and node.element.props.get(name, MISSING) is not MISSING
        ):
            self._apply_changed_props(node.mountable, node.spec, {name: node.effective_props[name]})

    @staticmethod
    def _motion_props(node, props):
        if 'motion' in node.effective_props and props.get('motion', MISSING) is MISSING:
            return {**props, 'motion': _Binding(MISSING)}
        return props

    def _update_node(self, node, element, *, slot_id, call_site_id):
        if node.spec.kind == element.kind:
            props = self._motion_props(node, element.props)
            if props is not element.props:
                element = replace(element, props=dict(props))
        return super()._update_node(node, element, slot_id=slot_id, call_site_id=call_site_id)

    def direct_patch_props(self, node, kind, next_props):
        self.boundary.assert_main_thread()
        self._validate_role_props(self._spec_for(kind), next_props)
        remount = super().direct_patch_props(node, kind, self._motion_props(node, next_props))
        if not remount:
            # Native editing can change controlled values without changing element history.
            name = _VALUE_PROPS.get(node.spec.kind)
            if name is not None and next_props.get(name, MISSING) is not MISSING:
                self._apply_changed_props(node.mountable, node.spec, {name: next_props[name]})
        return remount

    def direct_remount_node(self, node, kind, next_props, **options):
        """Remount ``node``, deferring its hugging and compression arrival.

        Core syncs the parent (in ``after_swap``) before the replacement's
        ``on_mount`` fires. While ``node`` is marked, step 3 skips recording
        and writing its new view's hugging and compression; after core
        returns, the skipped values arrive with ``on_mount``'s value as the
        original, as in Transactional Mode. Each remount adds and discards
        only its own mark, so a nested remount cannot clear an outer one.
        """
        self.boundary.assert_main_thread()
        key = id(node)
        self._remount_marks[key] = node
        self._deferred_axis[key] = {}
        try:
            result = super().direct_remount_node(node, kind, next_props, **options)
        finally:
            del self._remount_marks[key]
            deferred = self._deferred_axis.pop(key)
        view = node.mountable
        for name, (stack, deferred_view, value) in deferred.items():
            # Only a view still arranged in that stack gets the arrival.
            if deferred_view is view and any(child is view for child in stack.arrangedSubviews()):
                arrive_axis_value(self.stack_layouts, stack, view, name, value)
        return result

    def unmount(self, node):
        self.boundary.assert_main_thread()
        super().unmount(node)

    @contextmanager
    def deferred_disposal(self) -> Iterator[None]:
        """Leave native disposal to a following ``dispose_all``.

        Inside this block ``unmount`` runs the subtree's ``on_unmount`` and
        forgets its nodes but disposes no native object, so ``dispose_all``
        can fence every connection first and attempt each disposal once.
        """
        self.boundary.assert_main_thread()
        self._disposal_deferred = True
        try:
            yield
        finally:
            self._disposal_deferred = False

    def _dispose_unless_deferred(self, native):
        if not self._disposal_deferred:
            self._dispose_now(native)

    def _validate_role_props(self, spec, props):
        if spec.kind == 'grid':
            count = props.get('columns', MISSING)
            if count is not MISSING and (type(count) is not int or count < 1):
                raise ValueError('grid columns must be a positive integer')
            gap = props.get('spacing', MISSING)
            if gap is not MISSING and (not isfinite(gap) or gap < 0):
                raise ValueError('grid spacing must be finite and nonnegative')
        checked = props.get('checked', MISSING)
        if spec.kind == 'toggle' and checked is not MISSING and type(checked) is not bool:
            raise TypeError('A1 toggle checked requires bool; mixed/integer states are unsupported')
        controller_type = _controller_type(spec.kind)
        if controller_type is not None:
            controller_type.validate(props)

    def update(self, node, element, *, slot_id=None, call_site_id=None):
        self.boundary.assert_main_thread()
        self._validate_role_props(self._spec_for(element.kind), element.props)
        node = super().update(node, element, slot_id=slot_id, call_site_id=call_site_id)
        # A code editor can have newer native edits while the model catches
        # up. Core already applies a changed value through the ordinary path.
        if node.spec.kind == 'code_view':
            return node
        # Native editing can change controlled values without changing element history.
        name = _VALUE_PROPS.get(node.spec.kind)
        if name is not None and element.props.get(name, MISSING) is not MISSING:
            self._apply_changed_props(node.mountable, node.spec, {name: element.props[name]})
        return node

    def _apply_prop(self, native, prop, value):
        self.boundary.assert_main_thread()
        if prop.name == 'checked':
            value = AppKit.NSControlStateValueOn if value else AppKit.NSControlStateValueOff
        if prop.name == 'value' and native.isEditable():
            self._apply_text(native, value)
            return
        if prop.name in ('checked', 'value') and getattr(native, prop.getter_name)() == value:
            return
        super()._apply_prop(native, prop, value)

    def _apply_text(self, native, value):
        identity = id(native)
        editor = native.currentEditor()
        current = editor.string() if editor is not None else native.stringValue()
        if current == value:
            self._pending_text.pop(identity, None)
            return
        if editor is not None and editor.hasMarkedText():
            self._pending_text[identity] = value
            return
        self._pending_text.pop(identity, None)
        native.setStringValue_(value)
        if editor is not None and editor.string() != value:
            editor.setString_(value)

    def _capture_native_placement(self, native):
        if not isinstance(native, AppKit.NSView):
            return None
        parent = native.superview()
        if isinstance(parent, AppKit.NSStackView):
            siblings = list(parent.arrangedSubviews())
            if native in siblings:
                return parent, siblings.index(native)
        return None

    def _restore_native_placement(self, native, placement):
        if placement is not None:
            parent, index = placement
            parent.insertArrangedSubview_atIndex_(native, index)

    def _event_dispatcher(self, native, event):
        owner, key, token = weakref.ref(self), (id(native), event.name), object()

        def dispatch(*args):
            engine = owner()
            if engine is None:
                return
            engine.boundary.assert_main_thread()
            if key[0] in engine._writing:
                return
            connection = engine.connections.get(key)
            if connection is None or connection[0] is not token:
                return
            controller = engine.controllers.get(key[0])
            if controller is not None:
                args = controller.payload(event.name, args)
            elif event.name == 'on_click':
                args = ()
            elif event.name == 'on_toggle':
                args = (args[0].state() == AppKit.NSControlStateValueOn,)
            elif event.name == 'on_edit':
                control = args[0].object()
                engine._pending_text.pop(id(control), None)
                editor = control.currentEditor()
                args = (str(editor.string() if editor is not None else control.stringValue()),)
            def deliver():
                current = engine.connections.get(key)
                if current is not None and current[0] is token:
                    callback = engine.current_event_callback(native, event.name)
                    if callback is not None:
                        callback(*args)
            # Deferred native events resolve the latest handler and live token.
            engine.boundary.submit(deliver)

        dispatch.token = token
        return dispatch

    def _participates(self, props):
        return (self.motion_policy != MotionPolicy() or props.get('motion', MISSING) is not MISSING
                or props.get('background', MISSING) is not MISSING)

    def _presentation(self, native, spec, props):
        if spec.kind == 'grid':
            native.configure(props)
        if 'motion' not in spec.props:
            return
        state = self.motions.get(id(native))
        if state is None:
            if not self._participates(props):
                return
            from .motion import Presentation
            state = self.motions[id(native)] = Presentation(native, spec.kind, self.motion_policy)
        state.apply(props)

    def _apply_mount_props(self, native, spec, props):
        sizes = self._merge_size_props(native, props)
        self._writing.add(id(native))
        try:
            super()._apply_mount_props(native, spec, props)
            self._apply_controller_props(native, props)
            self._presentation(native, spec, props)
        finally:
            self._writing.remove(id(native))
        self._set_size_props(native, sizes)

    def _apply_changed_props(self, native, spec, props):
        sizes = self._merge_size_props(native, props)
        self._writing.add(id(native))
        try:
            super()._apply_changed_props(native, spec, props)
            self._apply_controller_props(native, props)
            self._presentation(native, spec, props)
        finally:
            self._writing.remove(id(native))
        self._set_size_props(native, sizes)

    def _apply_controller_props(self, native, props):
        # Demo catalog props have no native setter; the kind's controller writes them.
        controller = self.controllers.get(id(native))
        if controller is not None:
            controller.apply(props)

    def _merge_size_props(self, native, props):
        """The view's size props merged with ``props``, or ``None`` if unchanged.

        Updates are sparse, so the merged set is validated before any prop of
        the view changes, including the props that go to core.
        """
        if not isinstance(native, AppKit.NSView):
            return None
        changes = {name: props[name] for name in SIZE_PROPS if name in props}
        if not changes:
            return None
        return self.size_layouts.merged(native, changes)

    def _set_size_props(self, native, sizes):
        if sizes is None:
            return
        parent = native.superview()
        arranged = isinstance(parent, AppKit.NSStackView) and any(
            view is native for view in parent.arrangedSubviews()
        )
        self.size_layouts.set_values(native, sizes, arranged=arranged)

    def connect(self, native, event, dispatch):
        self.boundary.assert_main_thread()
        target = _Target.alloc().init()
        owner = weakref.ref(self)

        def report_failure(error):
            engine = owner()
            if engine is not None:
                engine.boundary._report(error)

        controller = self.controllers.get(id(native))
        hub = None if controller is None else controller.connect(event.name, dispatch, report_failure)
        if hub is not None:
            # A code view's delegate and scroll observer route to each event's dispatcher.
            self.connections[(id(native), event.name)] = (dispatch.token, hub, None)
            return
        target.invoke = dispatch
        target.report_failure = report_failure
        if event.name in ('on_click', 'on_toggle') or controller is not None:
            previous = (native.target(), native.action())
            self.connections[(id(native), event.name)] = (dispatch.token, target, previous)
            native.setTarget_(target)
            native.setAction_('activate:')
        else:
            key = (id(native), event.name)

            def finish_editing(control):
                engine = owner()
                if engine is None:
                    return

                def finish():
                    connection = engine.connections.get(key)
                    if connection is None or connection[0] is not dispatch.token:
                        return
                    if key[0] in engine._pending_text:
                        value = engine._pending_text[key[0]]
                        engine._writing.add(key[0])
                        try:
                            engine._apply_text(control, value)
                        finally:
                            engine._writing.remove(key[0])

                engine.boundary.submit(finish)

            target.finish_editing = finish_editing
            previous = (native.delegate(),)
            self.connections[(id(native), event.name)] = (dispatch.token, target, previous)
            native.setDelegate_(target)

    def _fence_connections(self, native=None):
        # Keep retired bridges alive until native disconnection succeeds.
        for key in list(self.connections):
            if native is None or key[0] == id(native):
                self._retired_connections[key] = self.connections.pop(key)
        self.forget_events(native)

    def _disconnect_event(self, native, key, connection):
        _, target, previous = connection
        if previous is None:
            controller = self.controllers.get(key[0])
            if controller is not None:
                controller.disconnect(key[1])
        elif len(previous) == 2 and native.target() == target:
            # Restore action first so a failed target setter can be retried.
            native.setAction_(previous[1])
            native.setTarget_(previous[0])
        elif len(previous) == 1 and native.delegate() == target:
            native.setDelegate_(previous[0])

    def dispose(self, native):
        self.boundary.assert_main_thread()
        self._fence_connections(native)
        state = self.motions.pop(id(native), None)
        if state is not None:
            state.close()
        if WindowSet is not None and isinstance(native, WindowIconImages):
            return
        if isinstance(native, ManagedAppKitWindow):
            native.dispose()
            self.objects.pop(id(native), None)
            return
        if WindowSet is not None and isinstance(native, WindowSet):
            native.sync_windows(())
            self.objects.pop(id(native), None)
            return
        # Nothing is restored on a disposed view. A disposed stack's weight
        # constraints are deactivated with its record.
        layout = self.stack_layouts.drop_view(native)
        if layout is not None:
            deactivate_stretch(layout)
        # AppKit keeps a single-view constraint active after the view leaves
        # its superview, so the size constraints are deactivated here.
        self.size_layouts.drop_view(native)
        self._pending_text.pop(id(native), None)
        errors = []
        for key in [key for key in self._retired_connections if key[0] == id(native)]:
            try:
                self._disconnect_event(native, key, self._retired_connections[key])
            except BaseException as error:
                errors.append(error)
            else:
                self._retired_connections.pop(key)
        controller = self.controllers.pop(id(native), None)
        if controller is not None:
            try:
                controller.release()
            except BaseException as error:
                errors.append(error)
        try:
            parent = native.superview()
            if isinstance(parent, AppKit.NSStackView):
                parent.removeArrangedSubview_(native)
        except BaseException as error:
            errors.append(error)
        try:
            native.removeFromSuperview()
        except BaseException as error:
            errors.append(error)
        if errors:
            raise BaseExceptionGroup('AppKit object disposal failed', errors)
        self.objects.pop(id(native), None)

    def dispose_all(self):
        self.boundary.assert_main_thread()
        self._fence_connections()
        errors = []
        try:
            for native in list(self.objects.values())[::-1]:
                try:
                    self.dispose(native)
                except BaseException as error:
                    errors.append(error)
        finally:
            # No record may leak into a rebuilt tree, even after a failure.
            self.stack_layouts.clear()
            self.size_layouts.clear()
            self.controllers.clear()
        if errors:
            raise BaseExceptionGroup('AppKit tree disposal failed', errors)

    def _resolve_child_mount(self, parent_spec, child, selectors):
        # Every core path that resolves a child's selectors calls this, so a
        # bad stack parameter fails before any child of the stack is placed.
        mount_point, values = super()._resolve_child_mount(parent_spec, child, selectors)
        if parent_spec.kind in ('row', 'column') and mount_point.name == 'views':
            validate_views_params(values, child_kind=child.kind)
        return mount_point, values

    def _place_stack_children(self, parent, desired):
        """Step 1: arrange ``desired`` in order.

        Returns ``None`` when the order already matched, else the views that
        left the stack (possibly empty), so the caller knows placement changed.
        """
        current = list(parent.arrangedSubviews())
        if getattr(parent, '_pyrolyze_manual_layout', False):
            # The owner took existing views out of stack arrangement to place
            # them by frame. A property refresh must not put them back in a row.
            desired = [view for view in desired if view.superview() is not parent or view in current]
        if current == desired:
            return None
        if self.placement_probe is not None:
            probe, self.placement_probe = self.placement_probe, None
            probe(parent)
        removed = []
        retained = {id(native) for native in desired}
        for native in current:
            if id(native) not in retained:
                parent.removeArrangedSubview_(native)
                native.removeFromSuperview()
                removed.append(native)
        current = [native for native in current if id(native) in retained]
        arranged = {id(native) for native in current}
        for index, native in enumerate(desired):
            if index < len(current) and current[index] == native:
                continue
            if id(native) in arranged:
                parent.removeArrangedSubview_(native)
                current.remove(native)
            parent.insertArrangedSubview_atIndex_(native, index)
            current.insert(index, native)
        return removed

    def _apply_stack_values(self, parent, children, states, removed):
        """Steps 2 to 6 for a stack, after placement.

        ``removed`` is what ``_place_stack_children`` returned: ``None`` when
        placement did not change, else the views it took out of the stack.
        """
        values_by_child = {
            id(reference.value): mount_values_for(state, reference)
            for state in states.values()
            if state.mount_point.name == 'views'
            for reference in state.objects
        }
        entries = [(child.mountable, values_by_child.get(id(child.mountable), {})) for child in children]
        layout = self.stack_layouts.stack_record(parent)
        # With no parameter set and nothing recorded there is nothing to apply
        # or undo, so a stack without parameters never creates a record.
        if layout is not None or any(
            value is not None for _view, values in entries for value in values.values()
        ):
            layout = apply_stack_values(
                self.stack_layouts,
                parent,
                entries,
                placement_changed=removed is not None,
                defaults=_stack_defaults,
                defers_axis_arrival=lambda view, name, value: self._defers_axis_arrival(parent, view, name, value),
            )
        # Step 5: rebuild the weight constraints when the set is dirty or the
        # weighted (child, weight) pairs changed.
        if layout is not None:
            apply_stretch(layout, (child.mountable for child in children))
        # Step 6: activate arranged children's size constraints and
        # deactivate those of the views step 1 removed.
        self.size_layouts.apply_stack((child.mountable for child in children), removed)
        if layout is not None:
            self.stack_layouts.discard_if_empty(layout)

    def _defers_axis_arrival(self, stack, view, name, value):
        """Whether step 3 leaves ``name``'s arrival on ``view`` until after ``on_mount``.

        True when ``view`` is the new object of a node being remounted in
        Direct Mode; the deferred value is noted for that node's remount.
        """
        for key, node in self._remount_marks.items():
            if node.mountable is view:
                self._deferred_axis[key][name] = (stack, view, value)
                return True
        return False

    def _apply_child_mount_states(self, parent, children, states, old_states):
        self.boundary.assert_main_thread()
        desired = [child.mountable for child in children]
        if isinstance(parent, AppKit.NSStackView):
            removed = self._place_stack_children(parent, desired)
            self._apply_stack_values(parent, children, states, removed)
        elif isinstance(parent, getattr(AppKit, 'NSGridView', ())):
            parent.arrange(desired)
        elif isinstance(parent, AppKit.NSView):
            if len(desired) > 1:
                raise ValueError('A1 plain view accepts one root only')
            parent.setSubviews_(desired)
        else:
            super()._apply_child_mount_states(parent, children, states, old_states)


class NativeAppKitHost:
    """Reconcile a view or application root on the AppKit main thread."""

    def __init__(
        self,
        post: Callable[[Callable[[], None]], None] | None = None,
        *,
        content_rect: tuple = ((0, 0), (320, 160)),
        title: str = "",
        report_error: Callable[[BaseException], None] | None = None,
    ) -> None:
        self.boundary = MainThreadBoundary(post or AppHelper.callAfter, report_error)
        AppKit.NSApplication.sharedApplication()
        window_spec = proof_window_spec()
        initializer_values = (content_rect, AppKit.NSWindowStyleMaskTitled | AppKit.NSWindowStyleMaskResizable
                              | AppKit.NSWindowStyleMaskClosable | AppKit.NSWindowStyleMaskMiniaturizable,
                              AppKit.NSBackingStoreBuffered, False)
        self._legacy_window = AppKit.NSWindow(**dict(zip(window_spec.constructor_params, initializer_values, strict=True)))
        self._legacy_window.setReleasedWhenClosed_(False)
        self._legacy_window.setTitle_(title)
        self.engine = _AppKitEngine(self.boundary, post)
        self.node = None
        self.accepted = None
        self._shown = False
        self._using_managed_windows = False
        self._root_cleanup_pending = False
        self._close_requested = False
        self._cleanup_pending = False
        self._teardown_active = False

    @property
    def windows(self) -> tuple[AppKit.NSWindow, ...]:
        """The current top-level windows, in the order declared by the root."""
        if self.node is None:
            return ()
        if self._using_managed_windows:
            native = self.node.mountable
            if isinstance(native, ManagedAppKitWindow):
                return (native.window,)
            return tuple(window.window for window in native.windows)
        return (self._legacy_window,)

    @property
    def window(self) -> AppKit.NSWindow | None:
        """The host window for view roots, or the first WindowRoot window."""
        if self._using_managed_windows:
            windows = self.windows
            return windows[0] if windows else None
        return self._legacy_window

    @window.setter
    def window(self, window: AppKit.NSWindow) -> None:
        if self._using_managed_windows:
            raise AttributeError('managed windows come from the mounted root')
        self._legacy_window = window

    def _show_managed_root(self) -> None:
        if self.node is None:
            return
        native = self.node.mountable
        if isinstance(native, ManagedAppKitWindow):
            native.present()
        else:
            native.show()

    def show(self) -> None:
        def show_root() -> None:
            self._shown = True
            if self._using_managed_windows:
                self._show_managed_root()
            else:
                self._legacy_window.makeKeyAndOrderFront_(None)

        self.boundary.run(show_root)

    def reconcile(self, elements: Sequence[UIElement]) -> None:
        """Synchronously apply committed output, rebuilding after an apply failure."""
        self.boundary.run(lambda: self._publish(elements))

    def _attach_root(self, node: MountedMountableNode) -> None:
        was_managed = self._using_managed_windows
        self.node = node
        native = node.mountable
        self._using_managed_windows = isinstance(native, ManagedAppKitWindow) or (
            WindowSet is not None and isinstance(native, WindowSet)
        )
        if self._using_managed_windows:
            if self._shown:
                if not was_managed:
                    self._legacy_window.orderOut_(None)
                self._show_managed_root()
        else:
            self._legacy_window.setContentView_(native)
            native.setAutoresizingMask_(AppKit.NSViewWidthSizable | AppKit.NSViewHeightSizable)
            if self._shown and was_managed:
                self._legacy_window.makeKeyAndOrderFront_(None)

    def _raise_lifecycle_errors(self) -> None:
        errors = self.engine.take_lifecycle_errors()
        if len(errors) == 1:
            raise errors[0]
        if errors:
            raise ExceptionGroup("mountable lifecycle handlers failed", errors)

    def _apply(self, element):
        node = self.engine.mount(element) if self.node is None else self.engine.update(self.node, element)
        self._attach_root(node)

    def _publish(self, elements: Sequence[UIElement], *, allow_empty: bool = False) -> None:
        self.boundary.assert_main_thread()
        if not self.boundary._active:
            raise RuntimeError("native publication requires a guarded host operation")
        if self.node is None and (self.engine.objects or self._root_cleanup_pending):
            errors = self._clear_native_tree()
            for error in errors:
                self.boundary._report(error)
            if self.engine.objects or self._root_cleanup_pending:
                raise BaseExceptionGroup("AppKit cleanup must complete before rebuild", errors)
        try:
            if allow_empty and not elements:
                errors = self._clear_native_tree()
                if errors:
                    raise BaseExceptionGroup("AppKit empty-root cleanup failed", errors)
            else:
                element, = elements
                self._apply(element)
                self.accepted = element
        except BaseException:
            for error in self.engine.take_lifecycle_errors():
                self.boundary._report(error)
            for error in [*self._clear_native_tree(), *self.engine.take_lifecycle_errors()]:
                self.boundary._report(error)
            raise
        # Like MountableEngine: handler errors never abort the committed tree change.
        errors = self.engine.take_lifecycle_errors()
        if len(errors) == 1:
            raise errors[0]
        if errors:
            raise ExceptionGroup("mountable lifecycle handlers failed", errors)

    def _clear_native_tree(self):
        node, self.node = self.node, None
        self.accepted = None
        errors = []
        if node is not None:
            try:
                # on_unmount over the tree, parent first; dispose_all below
                # then disposes every native object it tracks.
                with self.engine.deferred_disposal():
                    self.engine.unmount(node)
            except BaseException as error:
                errors.append(error)
        try:
            self.engine.dispose_all()
        except BaseException as error:
            errors.append(error)
        self._root_cleanup_pending = True
        try:
            self._legacy_window.setContentView_(AppKit.NSView())
        except BaseException as error:
            errors.append(error)
            try:
                self._legacy_window.setContentView_(None)
            except BaseException as error:
                errors.append(error)
            else:
                self._root_cleanup_pending = False
        else:
            self._root_cleanup_pending = False
        if self._root_cleanup_pending:
            try:
                self._legacy_window.orderOut_(None)
            except BaseException as error:
                errors.append(error)
        return errors

    def _dispose_host(self):
        self._teardown_active = True
        try:
            errors = self._clear_native_tree()
            window_failed = False
            try:
                self._legacy_window.close()
            except BaseException as error:
                errors.append(error)
                window_failed = True
            self._cleanup_pending = bool(self.engine.objects or self._root_cleanup_pending or window_failed)
            for error in [*errors, *self.engine.take_lifecycle_errors()]:
                self.boundary._report(error)
        finally:
            self._teardown_active = False

    def close(self):
        self.boundary.assert_main_thread()
        if self._teardown_active:
            return
        if not self._close_requested:
            self._close_requested = True
            self._cleanup_pending = True
            self.boundary.close(self._dispose_host)
        elif self._cleanup_pending:
            # Closed admission must not prevent retrying fenced native cleanup.
            self.boundary._dispose = self._dispose_host
            self.boundary._drain()


@dataclass(slots=True, eq=False)
class AppKitRoot:
    """One mounted root component: its AppKit host, render context, and flushes."""

    host: NativeAppKitHost
    context: RenderContext | DirectRenderContext
    closed: bool = False
    _flush_depth: int = field(default=0, init=False, repr=False)
    _poster: Callable[[Callable[[], None]], object] | None = field(default=None, init=False, repr=False)

    def __post_init__(self) -> None:
        self._poster = self.host.boundary.flush_poster()

    @property
    def _is_direct(self) -> bool:
        return isinstance(self.context, DirectRenderContext)

    @property
    def view(self) -> object | None:
        node = self.host.node
        if node is None:
            return None
        if self.host._using_managed_windows:
            window = self.host.window
            return window.contentView() if window is not None else None
        return node.mountable

    @property
    def windows(self) -> tuple[AppKit.NSWindow, ...]:
        """The current top-level windows, in the order declared by the root."""
        return self.host.windows

    def show(self) -> None:
        self.host.show()

    def reconcile(self) -> None:
        if self._is_direct:
            return
        assert isinstance(self.context, RenderContext)
        if self.host.boundary._active:
            self.host._publish(self.context.committed_ui())
        else:
            self.host.reconcile(self.context.committed_ui())

    def post_flush(self, flush: Callable[[], None]) -> None:
        assert self._poster is not None

        def run() -> None:
            if self.closed:
                return
            self._flush_depth += 1
            try:
                flush()
            finally:
                self._flush_depth -= 1
                if self.closed and self._flush_depth == 0:
                    self._retire()
            if not self.closed:
                if self._is_direct:
                    self.host._raise_lifecycle_errors()
                else:
                    self.reconcile()

        self._poster(run)

    def close(self) -> None:
        """Retire the mounted tree, close app contexts, and close the AppKit host."""
        self.host.boundary.assert_main_thread()
        if self.closed:
            return
        self.closed = True
        if self._flush_depth:
            return
        self._retire()

    def _retire(self) -> None:
        def teardown() -> None:
            try:
                if self._is_direct:
                    with self.host.engine.deferred_disposal():
                        self.context.unmount()
                    self.host.node = None
                else:
                    self.context.unmount()
            finally:
                self.context.close_app_contexts()

        try:
            if self.host.boundary._active:
                teardown()
            else:
                self.host.boundary.run(teardown)
        finally:
            self.host.close()


def _configure_authored_mounts(store: AppContextStore, engine: MountableEngine) -> None:
    try:
        from pyrolyze.runtime.authored_mounts import AUTHORED_MOUNT_ENGINE, AUTHORED_MOUNT_ROOT_LIMIT
    except ModuleNotFoundError as error:
        if error.name != 'pyrolyze.runtime.authored_mounts':
            raise
        return
    store.provide(AUTHORED_MOUNT_ENGINE, engine)
    store.provide(AUTHORED_MOUNT_ROOT_LIMIT, 1)


def mount_root(
    component: object,
    *args: object,
    post: Callable[[Callable[[], None]], None] | None = None,
    content_rect=((0, 0), (480, 240)),
    title: str = '',
    report_error: Callable[[BaseException], None] | None = None,
    configure_store: Callable[[AppContextStore], None] | None = None,
) -> AppKitRoot:
    """Mount ``component(*args)`` as a root in a new native AppKit host.

    A ``WindowRoot`` owns top-level windows. A standalone ``Window`` owns its
    native window. A view root uses the host's ``content_rect`` and ``title``.

    Store notifications can arrive from worker threads. The default dispatcher
    queues them on the macOS main thread. A supplied ``post`` must accept calls
    from any thread and deliver callbacks on the main thread.
    """
    meta = getattr(component, '_pyrolyze_meta', None)
    if not isinstance(meta, ComponentMetadata) or meta._func is None:
        raise RuntimeError(
            f"component {getattr(component, '__name__', repr(component))} "
            "was not compiled by PyRolyze"
        )
    host = NativeAppKitHost(
        post=post,
        content_rect=content_rect,
        title=title,
        report_error=report_error,
    )
    store = AppContextStore(host_app=host.window)
    direct = is_direct_mode()
    if not direct:
        _configure_authored_mounts(store, host.engine)
    if configure_store is not None:
        configure_store(store)
    host.engine.motion_policy = _validate_policy(store.get(MOTION_POLICY))
    if direct:
        context = DirectRenderContext(
            engine=host.engine,
            app_context_store=store,
            on_root_replaced=host._attach_root,
        )
        root = AppKitRoot(host=host, context=context)
        context.set_flush_poster(root.post_flush)
        try:
            def _mount_direct() -> None:
                mounted = context.mount(component, *args)
                host._attach_root(mounted)
                host._raise_lifecycle_errors()

            host.boundary.run(_mount_direct)
        except BaseException:
            root.close()
            raise
        return root

    context_tx = RenderContext(app_context_store=store)
    root = AppKitRoot(host=host, context=context_tx)
    context_tx.set_flush_poster(root.post_flush)
    try:
        def _mount_tx() -> None:
            # The root's arguments never change after mounting. Mark them clean so a
            # re-render skips children whose inputs come only from those arguments;
            # an empty dirty state would treat every argument as changed.
            root_dirty_state = dirtyof(**{name: False for name in meta.param_names})
            context_tx.mount(lambda: meta._func(context_tx, root_dirty_state, *args))
            host._publish(context_tx.committed_ui())

        host.boundary.run(_mount_tx)
    except BaseException:
        root.close()
        raise
    return root


__all__ = ['AppKitRoot', 'NativeAppKitHost', 'mount_root']
