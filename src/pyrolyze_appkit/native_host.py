"""Native AppKit window and engine for committed Pyrolyze UI trees."""

from collections.abc import Callable, Iterator, Sequence
from contextlib import contextmanager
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

from pyrolyze.api import MISSING, UIElement
from pyrolyze.backends.mountable_engine import MountableEngine

from ._contracts import MainThreadBoundary
from ._proof_manifest import proof_window_spec
from .generated_library import AppKitUiLibrary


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


class _AppKitEngine(MountableEngine):
    def __init__(self, boundary):
        self.boundary = boundary
        self.connections = {}
        self._retired_connections = {}
        self.objects = {}
        self.placement_probe = None
        self._writing = set()
        self._pending_text = {}
        self._lifecycle_errors: list[Exception] = []
        self._disposal_deferred = False
        self._dispose_now = self.dispose
        super().__init__(AppKitUiLibrary.WIDGET_SPECS, connect_event_signal=self.connect,
                         capture_placement=self._capture_native_placement,
                         restore_placement=self._restore_native_placement,
                         dispose_mountable=self._dispose_unless_deferred)

    def _create_mountable(self, spec, props):
        self.boundary.assert_main_thread()
        self._validate_role_props(spec, props)
        # Track construction before setters/events can fail, including partial trees.
        native = self._mountable_type_for(spec)(frame=props.get('frame', ((0, 0), (240, 40))))
        self.objects[id(native)] = native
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
        checked = props.get('checked', MISSING)
        if spec.kind == 'toggle' and checked is not MISSING and type(checked) is not bool:
            raise TypeError('A1 toggle checked requires bool; mixed/integer states are unsupported')

    def update(self, node, element, *, slot_id=None, call_site_id=None):
        self.boundary.assert_main_thread()
        self._validate_role_props(self._spec_for(element.kind), element.props)
        node = super().update(node, element, slot_id=slot_id, call_site_id=call_site_id)
        # Native editing can change controlled values without changing element history.
        name = 'checked' if node.spec.kind == 'toggle' else 'value'
        if node.spec.kind in ('toggle', 'text') and element.props.get(name, MISSING) is not MISSING:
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
            if event.name == 'on_click':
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

    def _apply_mount_props(self, native, spec, props):
        self._writing.add(id(native))
        try:
            super()._apply_mount_props(native, spec, props)
        finally:
            self._writing.remove(id(native))

    def _apply_changed_props(self, native, spec, props):
        self._writing.add(id(native))
        try:
            super()._apply_changed_props(native, spec, props)
        finally:
            self._writing.remove(id(native))

    def connect(self, native, event, dispatch):
        self.boundary.assert_main_thread()
        target = _Target.alloc().init()
        owner = weakref.ref(self)

        def report_failure(error):
            engine = owner()
            if engine is not None:
                engine.boundary._report(error)

        target.invoke = dispatch
        target.report_failure = report_failure
        if event.name in ('on_click', 'on_toggle'):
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
        if key[1] in ('on_click', 'on_toggle') and native.target() == target:
            # Restore action first so a failed target setter can be retried.
            native.setAction_(previous[1])
            native.setTarget_(previous[0])
        elif key[1] == 'on_edit' and native.delegate() == target:
            native.setDelegate_(previous[0])

    def dispose(self, native):
        self.boundary.assert_main_thread()
        self._fence_connections(native)
        self._pending_text.pop(id(native), None)
        errors = []
        for key in [key for key in self._retired_connections if key[0] == id(native)]:
            try:
                self._disconnect_event(native, key, self._retired_connections[key])
            except BaseException as error:
                errors.append(error)
            else:
                self._retired_connections.pop(key)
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
        for native in list(self.objects.values())[::-1]:
            try:
                self.dispose(native)
            except BaseException as error:
                errors.append(error)
        if errors:
            raise BaseExceptionGroup('AppKit tree disposal failed', errors)

    def _apply_child_mount_states(self, parent, children, states, old_states):
        self.boundary.assert_main_thread()
        desired = [child.mountable for child in children]
        if isinstance(parent, AppKit.NSStackView):
            current = list(parent.arrangedSubviews())
            if current == desired:
                return
            if self.placement_probe is not None:
                probe, self.placement_probe = self.placement_probe, None
                probe(parent)
            retained = {id(native) for native in desired}
            for native in current:
                if id(native) not in retained:
                    parent.removeArrangedSubview_(native)
                    native.removeFromSuperview()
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
        elif isinstance(parent, AppKit.NSView):
            if len(desired) > 1:
                raise ValueError('A1 plain view accepts one root only')
            parent.setSubviews_(desired)
        else:
            super()._apply_child_mount_states(parent, children, states, old_states)


class NativeAppKitHost:
    """Own a single window and reconcile one committed root on the main thread."""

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
        self.window = AppKit.NSWindow(**dict(zip(window_spec.constructor_params, initializer_values, strict=True)))
        self.window.setReleasedWhenClosed_(False)
        self.window.setTitle_(title)
        self.engine = _AppKitEngine(self.boundary)
        self.node = None
        self.accepted = None
        self._root_cleanup_pending = False
        self._close_requested = False
        self._cleanup_pending = False
        self._teardown_active = False
    def show(self) -> None:
        self.boundary.run(lambda: self.window.makeKeyAndOrderFront_(None))

    def reconcile(self, elements: Sequence[UIElement]) -> None:
        """Synchronously apply committed output, rebuilding after an apply failure."""
        self.boundary.run(lambda: self._publish(elements))

    def _apply(self, element):
        self.node = self.engine.mount(element) if self.node is None else self.engine.update(self.node, element)
        self.window.setContentView_(self.node.mountable)
        self.node.mountable.setAutoresizingMask_(AppKit.NSViewWidthSizable | AppKit.NSViewHeightSizable)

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
            self.window.setContentView_(AppKit.NSView())
        except BaseException as error:
            errors.append(error)
            try:
                self.window.setContentView_(None)
            except BaseException as error:
                errors.append(error)
            else:
                self._root_cleanup_pending = False
        else:
            self._root_cleanup_pending = False
        if self._root_cleanup_pending:
            try:
                self.window.orderOut_(None)
            except BaseException as error:
                errors.append(error)
        return errors

    def _dispose_host(self):
        self._teardown_active = True
        try:
            errors = self._clear_native_tree()
            window_failed = False
            try:
                self.window.close()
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
