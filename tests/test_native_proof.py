import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='native macOS proof')


def make_proof():
    from pyrolyze_appkit._native_proof import NativeProof
    return NativeProof(source=Path('tests/fixtures/native_form.py').read_text(), post=lambda callback: callback())


def form_row(proof):
    return proof.node.mountable.subviews()[0].arrangedSubviews()[0]


def test_compiled_form_uses_real_engine_and_native_callbacks():
    from pyrolyze_appkit._native_proof import NativeProof
    proof = make_proof()
    try:
        proof.render('first')
        root = proof.node.mountable
        row = form_row(proof)
        button, text, toggle = row.arrangedSubviews()
        column = root.subviews()[0]
        trailing = column.arrangedSubviews()[1]
        import AppKit
        assert column.orientation() == AppKit.NSUserInterfaceLayoutOrientationVertical
        assert row.orientation() == AppKit.NSUserInterfaceLayoutOrientationHorizontal
        assert not trailing.isEditable() and not trailing.isSelectable()
        assert not trailing.isBezeled() and not trailing.drawsBackground()
        assert trailing.stringValue() == 'first'
        assert text.isEditable() and text.isSelectable()
        assert text.isBezeled() and text.drawsBackground() and text.usesSingleLineMode()
        assert not toggle.allowsMixedState()
        toggle.performClick_(None)
        assert proof.toggles == [True]
        assert button.title() == 'first'
        assert text.stringValue() == 'first'
        button.performClick_(None)
        assert proof.events == ['first']
        proof.render('second')
        assert proof.node.mountable is root
        assert list(column.arrangedSubviews()) == [row, trailing]
        assert list(row.arrangedSubviews()) == [button, text, toggle]
        button.performClick_(None)
        assert proof.events == ['first', 'second']
        text.setStringValue_('typed')
        from Foundation import NSNotification
        notice = NSNotification.notificationWithName_object_('NSControlTextDidChangeNotification', text)
        proof.engine._writing.add(id(text))
        text.delegate().controlTextDidChange_(notice)
        proof.engine._writing.remove(id(text))
        assert proof.edits == []
        text.delegate().controlTextDidChange_(notice)
        assert proof.edits == ['typed']
        def fail(label):
            raise ValueError('application callback')
        proof.click = fail
        proof.render('failing callback')
        button.performClick_(None)
        assert len(proof.boundary.errors) == 1
        assert str(proof.boundary.errors[0]) == 'application callback'
        proof.click = proof.events.append
        proof.render('recovered callback')
        button.performClick_(None)
        assert proof.events == ['first', 'second', 'recovered callback']
        proof.render('', checked=False, spacing=0)
        assert proof.node.mountable is root
        assert list(column.arrangedSubviews()) == [row, trailing]
        assert list(row.arrangedSubviews()) == [button, text, toggle]
        assert button.title() == toggle.title() == text.stringValue() == trailing.stringValue() == ''
        assert toggle.state() == AppKit.NSControlStateValueOff
        assert row.spacing() == column.spacing() == 0
        target = button.target()
        proof.close()
        target.activate_(button)
        assert proof.events == ['first', 'second', 'recovered callback']
        assert button.target() is None
        assert toggle.target() is None
        assert text.delegate() is None
    finally:
        proof.close()


def test_toggle_live_value_omission_and_deferred_payloads():
    import AppKit
    from pyrolyze.api import MISSING, UIElement

    proof = make_proof()
    first, latest = [], []
    try:
        with proof.boundary.operation():
            node = proof.engine.mount(UIElement('toggle', {'checked': False, 'on_toggle': first.append}))
            native = node.mountable
            native.performClick_(None)
            native.performClick_(None)
            proof.engine.update(node, UIElement('toggle', {'on_toggle': latest.append}))
            assert first == latest == []
        assert first == []
        assert latest == [True, False]
        assert all(type(value) is bool for value in latest)
        with proof.boundary.operation():
            native.setState_(AppKit.NSControlStateValueOn)
            proof.engine.update(node, UIElement('toggle', {'checked': MISSING}))
            assert native.state() == AppKit.NSControlStateValueOn
            # False equals the prior element but differs from the live control.
            proof.engine.update(node, UIElement('toggle', {'checked': False}))
            assert node.mountable is native
            assert native.state() == AppKit.NSControlStateValueOff
            proof.engine.update(node, UIElement('toggle', {'on_toggle': None}))
        native.performClick_(None)
        assert latest == [True, False]
        with proof.boundary.operation():
            target = native.target()
            proof.engine.update(node, UIElement('label', {'value': 'replacement'}))
            assert native.target() is None
            target.activate_(native)
        assert latest == [True, False]
    finally:
        proof.close()


@pytest.mark.parametrize('checked', [0, 1, -1, None, 'false'])
def test_invalid_toggle_state_fails_closed_and_retry_rebuilds(checked):
    proof = make_proof()
    try:
        proof.render('accepted', checked=True)
        old = form_row(proof).arrangedSubviews()[2]
        target = old.target()
        with pytest.raises(TypeError, match='requires bool'):
            proof.render('invalid', checked=checked)
        assert proof.node is proof.accepted is None
        assert proof.engine.objects == proof.engine.connections == {}
        assert proof.window.contentView().subviews() == ()
        target.activate_(old)
        assert proof.toggles == []
        proof.render('retry', checked=False)
        assert form_row(proof).arrangedSubviews()[2] is not old
    finally:
        proof.close()


@pytest.mark.parametrize('entry', ['render', 'submit_render'])
def test_two_root_publication_fences_rebound_handler_and_retry_rebuilds(entry):
    from pyrolyze_appkit._native_proof import NativeProof

    source = Path('tests/fixtures/native_form.py').read_text() + """
    if value == 'two roots':
        with view():
            label(value=value)
"""
    proof = NativeProof(source=source, post=lambda callback: callback())
    try:
        proof.render('accepted')
        old_button = form_row(proof).arrangedSubviews()[0]
        old_target = old_button.target()
        with pytest.raises(ValueError, match='too many values to unpack'):
            result = getattr(proof, entry)('two roots')
            if entry == 'submit_render':
                result.result(timeout=0)
        assert len(proof.context.committed_ui()) == 2
        old_target.activate_(old_button)
        assert proof.events == []
        assert proof.node is proof.accepted is None
        assert proof.engine.objects == proof.engine.connections == {}
        assert proof.engine._retired_connections == {} and not proof.engine.has_event_bindings()
        assert proof.window.contentView().subviews() == ()

        proof.render('retry')
        new_button = form_row(proof).arrangedSubviews()[0]
        assert new_button is not old_button
        old_target.activate_(old_button)
        assert proof.events == []
        new_button.performClick_(None)
        assert proof.events == ['retry']
    finally:
        proof.close()


def test_host_window_signature_and_engine_admission_are_distinct():
    import inspect
    from pyrolyze.api import UIElement
    from pyrolyze_appkit._native_proof import NativeProof
    from pyrolyze_appkit._proof_manifest import proof_signatures

    signature = inspect.signature(NativeProof)
    for name, param in proof_signatures()['window'].parameters.items():
        assert signature.parameters[name] == param
    proof = NativeProof(source=Path('tests/fixtures/native_form.py').read_text(),
                        title='A1 roles', content_rect=((0, 0), (400, 200)))
    try:
        assert proof.window.title() == 'A1 roles'
        assert tuple(proof.window.contentView().frame().size) == (400, 200)
        with proof.boundary.operation():
            with pytest.raises(ValueError, match='unsupported mountable kind'):
                proof.engine.mount(UIElement('window', {}))
            with pytest.raises(ValueError, match='one root|max_children|at most'):
                proof.engine.mount(UIElement('view', {}, children=(UIElement('label', {}), UIElement('text', {}))))
    finally:
        proof.close()


def test_container_frame_remount_retires_old_subtree_and_mount_states():
    from pyrolyze.api import UIElement

    proof = make_proof()
    events = []
    def tree(width):
        return UIElement('column', {'frame': ((0, 0), (width, 100))}, children=(
            UIElement('row', {}, children=(UIElement('toggle', {'on_toggle': events.append}),)),
            UIElement('label', {'value': 'trailing'}),
        ))
    try:
        with proof.boundary.operation():
            node = proof.engine.mount(tree(100))
            old_objects = list(proof.engine.objects.values())
            old_toggle = node.child_nodes[0].child_nodes[0].mountable
            target = old_toggle.target()
            proof.engine.update(node, tree(200))
            assert len(proof.engine.objects) == 4
            assert all(id(native) not in proof.engine.objects for native in old_objects)
            assert old_toggle.target() is None
            target.activate_(old_toggle)
            state, = node.mount_states.values()
            assert tuple(ref.value for ref in state.objects) == tuple(node.mountable.arrangedSubviews())
            retained = list(node.mountable.arrangedSubviews())
            proof.engine.update(node, tree(200))
            assert list(node.mountable.arrangedSubviews()) == retained
        assert events == []
    finally:
        proof.close()


def test_placement_reentry_close_and_failed_apply_requires_retry():
    from pyrolyze_appkit._contracts import ClosedHostError, ReentryError
    from pyrolyze_appkit._native_proof import NativeProof
    proof = make_proof()
    try:
        proof.render('accepted')
        def fail(parent):
            raise ValueError('placement')
        proof.engine.placement_probe = fail
        old_button = form_row(proof).arrangedSubviews()[0]
        old_target = old_button.target()
        with pytest.raises(ValueError, match='placement'):
            proof.render('candidate', reverse=True)
        assert proof.node is None
        assert proof.engine.objects == {}
        assert proof.window.contentView().subviews() == ()
        old_target.activate_(old_button)
        assert proof.events == []
        proof.render('retry')
        assert form_row(proof).arrangedSubviews()[0].title() == 'retry'
        outcomes, pending = [], []
        def on_native_notification(label):
            with pytest.raises(ReentryError):
                proof.render('recursive')
            queued = proof.boundary.submit(lambda: proof.events.append('must-not-run'))
            proof.close()
            assert not queued.done()
            pending.append(queued)
            outcomes.append('guarded')
        proof.click = on_native_notification
        proof.engine.placement_probe = lambda parent: parent.arrangedSubviews()[0].target().activate_(parent.arrangedSubviews()[0])
        proof.render('closing', reverse=True)
        assert outcomes == ['guarded']
        with pytest.raises(ClosedHostError):
            pending[0].result(timeout=0)
        assert proof.node is None
        assert proof.events == []
    finally:
        proof.close()


def test_actual_apphelper_worker_dispatch_and_direct_construction(monkeypatch):
    import AppKit
    from Foundation import NSDate, NSRunLoop
    from threading import Thread, get_ident
    import time
    from pyrolyze.api import UIElement
    from pyrolyze.backends.mountable_engine import MountableEngine
    from pyrolyze_appkit._native_proof import NativeProof
    from pyrolyze_appkit._proof_manifest import proof_specs

    native_types = (AppKit.NSWindow, AppKit.NSView, AppKit.NSStackView, AppKit.NSButton, AppKit.NSTextField)
    assert all(isinstance(native, type) for native in native_types)
    AppKit.NSApplication.sharedApplication()
    plain = MountableEngine(proof_specs())
    node = plain.mount(UIElement('button', {'frame': ((0, 0), (80, 25)), 'title': 'direct'}))
    assert node.mountable.title() == 'direct'
    for kind in ('view', 'row', 'column', 'button', 'toggle', 'label', 'text'):
        default = plain.mount(UIElement(kind, {}))
        assert default.mountable is not None
        default.mountable.removeFromSuperview()
    node.mountable.removeFromSuperview()
    proof = NativeProof(source=Path('tests/fixtures/native_form.py').read_text())
    completed, threads = [], []
    try:
        apply = proof._apply

        def record_apply(element):
            threads.append(get_ident())
            apply(element)

        monkeypatch.setattr(proof, '_apply', record_apply)
        worker = Thread(target=lambda: completed.append(proof.submit_render('worker render')))
        worker.start()
        worker.join()
        deadline = time.monotonic() + 2
        while not completed[0].done() and time.monotonic() < deadline:
            NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.01))
        assert completed[0].done()
        completed[0].result()
        assert threads == [get_ident()]
        assert form_row(proof).arrangedSubviews()[0].title() == 'worker render'
    finally:
        proof.close()


def test_queued_render_orders_native_apply_and_recovers_after_failure():
    from pyrolyze_appkit._contracts import ClosedHostError, ReentryError
    from pyrolyze_appkit._native_proof import NativeProof

    posted = []
    proof = NativeProof(source=Path('tests/fixtures/native_form.py').read_text(), post=posted.append)
    try:
        first = proof.submit_render('first')
        completed = []

        def completion(future):
            completed.append('first')
            with pytest.raises(ReentryError):
                proof.render('recursive completion')

        first.add_done_callback(completion)
        second = proof.submit_render('second')
        assert not first.done() and not second.done()
        while posted:
            posted.pop(0)()
        first.result(timeout=0)
        second.result(timeout=0)
        assert completed == ['first']
        assert form_row(proof).arrangedSubviews()[0].title() == 'second'

        def fail(parent):
            raise ValueError('queued placement fault')

        proof.engine.placement_probe = fail
        failed = proof.submit_render('candidate', reverse=True)
        recovered = proof.submit_render('recovered')
        while posted:
            posted.pop(0)()
        with pytest.raises(ValueError, match='queued placement fault'):
            failed.result(timeout=0)
        recovered.result(timeout=0)
        assert form_row(proof).arrangedSubviews()[0].title() == 'recovered'

        requested = []

        def request_update(label):
            requested.append(proof.submit_render('event update'))
            assert not requested[-1].done()

        proof.click = request_update
        proof.render('event source')
        button = form_row(proof).arrangedSubviews()[0]
        button.target().activate_(button)
        while posted:
            posted.pop(0)()
        requested[0].result(timeout=0)
        assert form_row(proof).arrangedSubviews()[0].title() == 'event update'
        proof.close()
        with pytest.raises(ClosedHostError):
            proof.submit_render('closed').result(timeout=0)
    finally:
        proof.close()


def test_failed_apply_fences_every_connection_and_attempts_all_disposals(monkeypatch):
    proof = make_proof()
    try:
        proof.render('accepted')
        button, text, toggle = form_row(proof).arrangedSubviews()
        targets = ((button.target(), button), (toggle.target(), toggle))
        attempted = []
        failed_ids = {id(button), id(text)}
        dispose = proof.engine.dispose

        def fail_cleanup(native):
            attempted.append(id(native))
            assert proof.engine.connections == {}
            assert not proof.engine.has_event_bindings()
            for target, sender in targets:
                target.activate_(sender)
            if id(native) in failed_ids:
                raise ValueError('cleanup fault')
            dispose(native)

        def fail_placement(parent):
            targets[0][0].activate_(button)
            raise ValueError('placement fault')

        monkeypatch.setattr(proof.engine, 'dispose', fail_cleanup)
        proof.engine.placement_probe = fail_placement
        with pytest.raises(ValueError, match='placement fault'):
            proof.render('candidate', reverse=True)
        assert len(attempted) == len(set(attempted))
        assert set(proof.engine.objects) == failed_ids
        assert len(attempted) > len(failed_ids)
        assert proof.node is proof.accepted is None
        assert proof.window.contentView().subviews() == ()
        assert proof.engine.connections == {} and not proof.engine.has_event_bindings()
        assert proof.events == proof.toggles == []
        assert proof.boundary.errors
        monkeypatch.setattr(proof.engine, 'dispose', dispose)
        proof.render('retry')
        assert form_row(proof).arrangedSubviews()[0].title() == 'retry'
        assert failed_ids.isdisjoint(proof.engine.objects)
    finally:
        monkeypatch.undo()
        proof.close()


def test_failed_disconnect_keeps_bridge_alive_for_cleanup_retry(monkeypatch):
    proof = make_proof()
    try:
        proof.render('accepted')
        text = form_row(proof).arrangedSubviews()[1]
        target = text.delegate()
        disconnect = getattr(proof.engine, '_disconnect_event', None)

        def fail_disconnect(native, key, connection):
            if native is text:
                raise ValueError('delegate cleanup fault')
            disconnect(native, key, connection)

        monkeypatch.setattr(proof.engine, '_disconnect_event', fail_disconnect, raising=False)
        proof.close()
        assert proof.engine.connections == {} and not proof.engine.has_event_bindings()
        assert set(proof.engine.objects) == {id(text)}
        assert text.delegate() is target
        assert proof.engine._retired_connections[(id(text), 'on_edit')][1] is target
        assert text.superview() is None
        assert proof.node is proof.accepted is None
        assert proof.window.contentView().subviews() == ()
        from Foundation import NSNotification
        target.controlTextDidChange_(NSNotification.notificationWithName_object_('change', text))
        assert proof.edits == []
        monkeypatch.setattr(proof.engine, '_disconnect_event', disconnect)
        proof.close()
        assert text.delegate() is None
        assert proof.engine.objects == {}
        assert proof.engine._retired_connections == {}
    finally:
        monkeypatch.undo()
        proof.close()


def test_deferred_close_contains_cleanup_errors_and_retries_under_guard(monkeypatch):
    from pyrolyze_appkit._contracts import ClosedHostError, ReentryError
    from pyrolyze_appkit._native_proof import NativeProof

    posted = []
    proof = NativeProof(source=Path('tests/fixtures/native_form.py').read_text(), post=posted.append)
    try:
        proof.click = lambda label: proof.close()
        proof.render('accepted')
        objects = set(proof.engine.objects)
        dispose = proof.engine.dispose
        attempts = []

        def fail_cleanup(native):
            attempts.append(id(native))
            assert proof.boundary._active
            with pytest.raises(ReentryError):
                proof.render('recursive')
            proof.close()
            raise ValueError('deferred cleanup fault')

        monkeypatch.setattr(proof.engine, 'dispose', fail_cleanup)
        button = form_row(proof).arrangedSubviews()[0]
        button.target().activate_(button)
        while posted:
            posted.pop(0)()
        assert set(attempts) == objects
        assert proof.node is proof.accepted is None
        assert proof.window.contentView().subviews() == ()
        assert proof.boundary.errors
        assert len(attempts) == len(objects)
        with pytest.raises(ClosedHostError):
            proof.boundary.submit(lambda: None).result()

        def retry_cleanup(native):
            assert proof.boundary._active
            with pytest.raises(ReentryError):
                proof.render('recursive')
            dispose(native)

        monkeypatch.setattr(proof.engine, 'dispose', retry_cleanup)
        proof.close()
        assert proof.engine.objects == proof.engine.connections == {}
        assert proof.engine._retired_connections == {}
        assert not proof.boundary._active
    finally:
        monkeypatch.undo()
        proof.close()


def test_root_and_window_cleanup_failures_are_contained_and_retryable(monkeypatch):
    proof = make_proof()
    try:
        proof.render('accepted')
        attempts = []

        window = proof.window

        class FaultyWindow:
            def __getattr__(self, name):
                return getattr(window, name)

            def setContentView_(self, value):
                attempts.append('root')
                raise ValueError('root cleanup fault')

            def close(self):
                attempts.append('window')
                raise ValueError('window cleanup fault')

        with monkeypatch.context() as patch:
            patch.setattr(proof, 'window', FaultyWindow())
            proof.close()
        assert proof.node is proof.accepted is None
        assert proof.engine.objects == {}
        assert 'root' in attempts and 'window' in attempts
        assert proof.boundary.errors
        proof.close()
        assert proof.window.contentView().subviews() == ()
    finally:
        proof.close()
