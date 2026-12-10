import os
import subprocess
import sys
from pathlib import Path
from threading import Thread, get_ident
from time import monotonic
from types import SimpleNamespace

import pytest


pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='native macOS publication proof')


@pytest.fixture
def native_store(grip_store):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze.runtime import dirtyof
    from pyrolyze_appkit._native_proof import NativeProof

    posted, publications = [], []
    state = {'show': True, 'pause': lambda: None, 'fail_post': False}

    def post(callback):
        if state['fail_post']:
            raise ValueError('native flush posting fault')
        posted.append(callback)

    proof = NativeProof(source=Path('tests/fixtures/native_form.py').read_text(), post=post)
    boundary, context = proof.boundary, proof.context
    drip, store = grip_store('first')
    ref = boundary.wrap_store(store)
    body = load_transformed_namespace(Path('tests/fixtures/store_reader.py').read_text(),
                                      module_name='appkit_proof.native_store')['reader']._pyrolyze_meta._func

    def mounted():
        body(context, dirtyof(show=True, read=True, pause=True), state['show'], lambda: ref, state['pause'])

    def publish():
        boundary.assert_main_thread()
        assert boundary._active
        proof.publish_committed(allow_empty=True)
        if proof.node is not None:
            publications.append((get_ident(), proof.node.mountable.stringValue()))

    poster = boundary.flush_poster()

    def post_flush(flush):
        def flush_and_publish():
            flush()
            publish()
        return poster(flush_and_publish)

    context.set_flush_poster(post_flush)

    def render():
        def render_and_publish():
            context.mount(mounted)
            publish()
        boundary.run(render_and_publish)

    def dispatch():
        while posted:
            posted.pop(0)()

    harness = SimpleNamespace(proof=proof, boundary=boundary, context=context, drip=drip,
                              state=state, posted=posted, publications=publications,
                              poster=poster, mounted=mounted, render=render, dispatch=dispatch)
    try:
        render()
        yield harness
    finally:
        state.update(show=False, pause=lambda: None, fail_post=False)
        if not proof._close_requested:
            render()
        proof.close()


def test_grip_worker_flush_automatically_publishes_native_text_after_paused_attempt(native_store):
    store = native_store
    native = store.proof.node.mountable
    owner = get_ident()

    def pause():
        store.state['pause'] = lambda: None
        pending = store.context.debug_pending_boundaries()
        worker = Thread(target=lambda: store.drip.next('worker'))
        worker.start()
        worker.join()
        assert native.stringValue() == 'first'
        assert store.context.committed_ui()[0].props['value'] == 'first'
        assert store.context.debug_pending_boundaries() == pending
        store.posted.pop(0)()
        assert native.stringValue() == 'first'

    store.state['pause'] = pause
    store.render()
    assert store.proof.node.mountable is native
    assert native.stringValue() == 'worker'
    assert store.proof.accepted.props['value'] == 'worker'
    assert store.publications[-1] == (owner, 'worker')
    assert all(thread == owner for thread, _ in store.publications)
    assert store.context.debug_pending_boundaries() == ()

    with store.boundary.operation():
        worker = Thread(target=lambda: store.drip.next('stale'))
        worker.start()
        worker.join()
        store.state['show'] = False
        store.context.mount(store.mounted)
        assert store.context.committed_ui() == ()
        assert store.proof._clear_native_tree() == []
    store.dispatch()
    assert store.proof.node is store.proof.accepted is None
    assert store.proof.engine.objects == {}
    assert not store.drip.has_subscribers()
    assert store.publications[-1] == (owner, 'worker')
    assert store.boundary.errors == []


def test_failed_flush_dispatch_recovers_native_publication_without_runtime_flag_changes(native_store):
    store = native_store
    native = store.proof.node.mountable
    worker = Thread(target=lambda: store.drip.next('second'))
    worker.start()
    worker.join()
    store.state['fail_post'] = True
    store.dispatch()
    assert store.proof.node.mountable is native
    assert native.stringValue() == 'second'
    with pytest.raises(ValueError, match='native flush posting fault'):
        store.poster.last_submission.result(timeout=0)
    assert store.poster.future.result(timeout=0) is None
    assert store.context.debug_pending_boundaries() == ()
    assert len(store.boundary.errors) == 1
    store.state['fail_post'] = False
    worker = Thread(target=lambda: store.drip.next('third'))
    worker.start()
    worker.join()
    store.dispatch()
    assert native.stringValue() == 'third'
    assert store.publications[-1] == (get_ident(), 'third')


def test_grip_publication_content_setter_failure_clears_native_state_and_rebuilds(native_store, monkeypatch):
    store = native_store
    proof = store.proof
    native = proof.node.mountable
    window = proof.window
    published = list(store.publications)
    attempts = []
    failure = ValueError('native content setter fault')

    class FaultyWindow:
        def __getattr__(self, name):
            return getattr(window, name)

        def setContentView_(self, value):
            attempts.append(value)
            assert store.boundary._active
            if len(attempts) == 1:
                assert value is native
                assert native.stringValue() == 'candidate'
                raise failure
            window.setContentView_(value)

    with monkeypatch.context() as patch:
        patch.setattr(proof, 'window', FaultyWindow())
        worker = Thread(target=lambda: store.drip.next('candidate'))
        worker.start()
        worker.join()
        store.dispatch()
        with pytest.raises(ValueError, match='native content setter fault') as caught:
            store.poster.future.result(timeout=0)
        assert caught.value is failure
        assert store.boundary.errors == [failure]
        assert proof.node is proof.accepted is None
        assert proof.engine.objects == proof.engine.connections == {}
        assert proof.engine._retired_connections == {} and not proof.engine.has_event_bindings()
        assert window.contentView().subviews() == ()
        assert native.superview() is None
        assert len(attempts) == 2
        assert not proof._root_cleanup_pending
        assert store.context.committed_ui()[0].props['value'] == 'candidate'
        assert store.publications == published

    worker = Thread(target=lambda: store.drip.next('recovered'))
    worker.start()
    worker.join()
    store.dispatch()
    store.poster.future.result(timeout=0)
    assert proof.node.mountable is not native
    assert proof.node.mountable.stringValue() == 'recovered'
    assert proof.accepted.props['value'] == 'recovered'
    assert store.publications[-1] == (get_ident(), 'recovered')
    assert store.boundary.errors == [failure]


def test_rejected_compiled_store_render_does_not_publish_native_candidate(native_store):
    store = native_store
    native = store.proof.node.mountable
    accepted = store.proof.accepted
    published = list(store.publications)

    def reject():
        raise ValueError('store render fault')

    store.state['pause'] = reject
    worker = Thread(target=lambda: store.drip.next('rejected'))
    worker.start()
    worker.join()
    store.dispatch()
    with pytest.raises(ValueError, match='store render fault'):
        store.poster.future.result(timeout=0)
    assert store.proof.node.mountable is native
    assert native.stringValue() == 'first'
    assert store.proof.accepted is accepted
    assert store.publications == published
    assert store.context.committed_ui()[0].props['value'] == 'first'
    store.state['pause'] = lambda: None
    worker = Thread(target=lambda: store.drip.next('recovered'))
    worker.start()
    worker.join()
    store.dispatch()
    assert native.stringValue() == 'recovered'
    assert store.proof.node.mountable is native
    assert store.publications[-1] == (get_ident(), 'recovered')


def run_mount_root_grip_worker_publication():
    from Foundation import NSDate, NSRunLoop
    from grip_core import GripRegistry, Grok, create_atom_value_tap
    from grip_pyrolyze import install_grip_session
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    source = """
#@pyrolyze
from grip_pyrolyze import use_grip
from pyrolyze.api import pyrolyze
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK

@pyrolyze
def scene(grip, record):
    value = use_grip(grip)
    record(value)
    AK.label(value=value)
"""
    component = load_transformed_namespace(source, module_name='appkit_grip_worker')['scene']
    registry = GripRegistry()
    grip = registry.add('label', 'initial')
    grok = Grok(registry)
    tap = create_atom_value_tap(grip, initial='initial')
    grok.main_presentation_context.register_tap(tap)
    errors, renders = [], []
    owner = get_ident()
    try:
        root = mount_root(component, grip, lambda value: renders.append((get_ident(), value)),
                          configure_store=lambda store: install_grip_session(store, grok),
                          report_error=errors.append)
        try:
            native = root.view
            assert native.stringValue() == 'initial'
            worker = Thread(target=lambda: tap.set('worker update'))
            worker.start()
            worker.join()
            assert native.stringValue() == 'initial'

            deadline = monotonic() + 2
            while native.stringValue() != 'worker update' and monotonic() < deadline:
                NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.01))

            assert native.stringValue() == 'worker update'
            assert root.view is native
            assert renders[-1] == (owner, 'worker update')
            assert all(thread == owner for thread, _ in renders)
            assert errors == []
        finally:
            root.close()
    finally:
        grok.close()


@pytest.mark.parametrize('mode', ['transactional', 'direct'])
def test_mount_root_accepts_worker_notifications_from_grip(mode):
    command = ('import sys; sys.path.insert(0, "tests"); '
               'from test_native_store_publication import run_mount_root_grip_worker_publication; '
               'run_mount_root_grip_worker_publication()')
    env = {**os.environ, 'PYROLYZE_RUNTIME_MODE': mode,
           'PYTHONPATH': os.pathsep.join(('src', os.environ.get('PYTHONPATH', '')))}
    result = subprocess.run([sys.executable, '-c', command], env=env, capture_output=True,
                            text=True, timeout=30)
    assert result.returncode == 0, result.stderr
