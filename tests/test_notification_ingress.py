from pathlib import Path
from threading import Thread, get_ident

import pytest

from pyrolyze.compiler import load_transformed_namespace
from pyrolyze.runtime import ExternalStoreRef, RenderContext, dirtyof
from pyrolyze_appkit._contracts import ClosedHostError, MainThreadBoundary


def test_grip_worker_notification_cannot_mutate_paused_attempt_or_retired_subscription():
    from grip_core import Drip
    from grip_pyrolyze import use_grip

    class Context:
        def lookup_grip(self, key):
            return drip

    posted = []
    boundary = MainThreadBoundary(posted.append)
    drip = Drip('first')
    ref = boundary.wrap_store(use_grip('weather', Context()))
    context = RenderContext()
    context.set_flush_poster(boundary.flush_poster())
    source = Path('tests/fixtures/store_reader.py').read_text()
    body = load_transformed_namespace(source, module_name='appkit_proof.store')['reader']._pyrolyze_meta._func

    state = {'show': True, 'pause': lambda: None}
    def mounted():
        body(context, dirtyof(show=True, read=True, pause=True), state['show'], lambda: ref, state['pause'])
    def render(show=True, pause=lambda: None):
        state.update(show=show, pause=pause)
        return boundary.run(lambda: context.mount(mounted))

    def resource():
        for slot in context._slots_by_id.values():
            manager = getattr(slot, 'call_site_context_manager', None)
            if manager is not None:
                for call in manager._current.values():
                    if call.binding is not None:
                        return call.binding.binding.resource
        raise AssertionError('missing compiled subscription')

    render()
    subscription = resource()
    def pause():
        revision = subscription.revision
        pending = context.debug_pending_boundaries()
        worker = Thread(target=lambda: drip.next('worker'))
        worker.start()
        worker.join()
        assert subscription.revision == revision
        assert context.debug_pending_boundaries() == pending
        assert context.committed_ui()[0].props['value'] == 'first'
    render(pause=pause)
    assert subscription.revision == 1
    assert context.committed_ui()[0].props['value'] == 'worker'
    # Queue delivery before retiring the subscription, then hold the boundary.
    with boundary.operation():
        worker = Thread(target=lambda: drip.next('stale'))
        worker.start()
        worker.join()
        state.update(show=False, pause=lambda: None)
        context.mount(mounted)
        revision = subscription.revision
    while posted:
        posted.pop(0)()
    assert subscription.revision == revision
    assert context.committed_ui() == ()
    assert not drip.has_subscribers()
    assert boundary.errors == []
    boundary.close()


@pytest.mark.parametrize('flush_entry', ['dispatch', 'boundary_exit', 'explicit_retry'])
def test_compiled_grip_flush_post_failure_retains_retry_without_runtime_flag_writes(flush_entry):
    from grip_core import Drip
    from grip_pyrolyze import use_grip

    posted, reported = [], []
    fail = False
    def post(callback):
        if fail:
            raise ValueError('flush posting')
        posted.append(callback)
    boundary = MainThreadBoundary(post, reported.append)
    poster = boundary.flush_poster()
    drip = Drip('first')
    class Context:
        def lookup_grip(self, key):
            return drip
    context = RenderContext()
    context.set_flush_poster(poster)
    ref = use_grip('weather', Context())
    if flush_entry != 'explicit_retry':
        ref = boundary.wrap_store(ref)
    body = load_transformed_namespace(Path('tests/fixtures/store_reader.py').read_text(),
                                      module_name='appkit_proof.retry')['reader']._pyrolyze_meta._func
    boundary.run(lambda: context.mount(lambda: body(
        context, dirtyof(show=True, read=True, pause=True), True, lambda: ref, lambda: None)))
    if flush_entry == 'explicit_retry':
        # Main-thread scheduler probe with no enclosing ingress drain.
        fail = True
        drip.next('second')
        assert context.committed_ui()[0].props['value'] == 'first'
        assert context.debug_pending_boundaries()
        assert not poster.future.done()
        drip.next('second, coalesced')
        assert len(reported) == 1
        poster.retry()
        expected = 'second, coalesced'
    else:
        drip.next('second')
        ingress = posted.pop(0)
        fail = True
        if flush_entry == 'boundary_exit':
            with boundary.operation():
                ingress()
                assert context.committed_ui()[0].props['value'] == 'first'
        else:
            ingress()
        expected = 'second'
    assert context.committed_ui()[0].props['value'] == expected
    assert len(reported) == 1
    assert str(reported[0]) == 'flush posting'
    with pytest.raises(ValueError, match='flush posting'):
        poster.last_submission.result(timeout=0)
    assert poster.future.result(timeout=0) is None
    assert context.debug_pending_boundaries() == ()
    fail = False
    drip.next('third')
    while posted:
        posted.pop(0)()
    assert context.committed_ui()[0].props['value'] == 'third'
    assert len(reported) == 1
    boundary.close()


def test_flush_poster_explicit_retry_preserves_error_and_close_discards_fallback():
    def post(callback):
        raise ValueError('posting')
    boundary = MainThreadBoundary(post)
    poster = boundary.flush_poster()
    received = []
    failed = poster(lambda: received.append('flush'))
    with pytest.raises(ValueError, match='posting'):
        failed.result(timeout=0)
    assert received == []
    retry = poster.retry()
    assert retry.result(timeout=0) is None
    assert received == ['flush']
    assert len(boundary.errors) == 1
    poster(lambda: received.append('closed flush'))
    pending = poster.future
    assert pending.cancel() is False
    boundary.close()
    with pytest.raises(ClosedHostError):
        pending.result(timeout=0)
    poster.retry()
    assert received == ['flush']


def test_retained_compiled_grip_flush_cannot_be_cancelled():
    from grip_core import Drip
    from grip_pyrolyze import use_grip

    posted = []
    fail = False
    def post(callback):
        if fail:
            raise ValueError('flush posting')
        posted.append(callback)
    boundary = MainThreadBoundary(post)
    poster = boundary.flush_poster()
    drip = Drip('first')
    class Lookup:
        def lookup_grip(self, key):
            return drip
    ref = boundary.wrap_store(use_grip('weather', Lookup()))
    context = RenderContext()
    context.set_flush_poster(poster)
    body = load_transformed_namespace(Path('tests/fixtures/store_reader.py').read_text(),
                                      module_name='appkit_proof.cancel')['reader']._pyrolyze_meta._func
    boundary.run(lambda: context.mount(lambda: body(
        context, dirtyof(show=True, read=True, pause=True), True, lambda: ref, lambda: None)))
    original_submit = boundary._submit
    cancellation_attempts = []
    def inspect_retained(callback, **options):
        future = original_submit(callback, **options)
        if options.get('post') is False:
            assert not future.done()
            cancellation_attempts.append(future.cancel())
        return future
    boundary._submit = inspect_retained
    drip.next('second')
    fail = True
    posted.pop(0)()
    assert cancellation_attempts == [False]
    fail = False
    poster.retry()
    drip.next('third')
    while posted:
        posted.pop(0)()
    assert context.committed_ui()[0].props['value'] == 'third'
    assert context.debug_pending_boundaries() == ()
    context.close_app_contexts()
    boundary.close()


@pytest.mark.parametrize('immediate', [False, True])
def test_flush_execution_failure_is_observable_and_not_automatically_replayed(immediate):
    posted, attempted = [], []
    boundary = MainThreadBoundary((lambda callback: callback()) if immediate else posted.append)
    poster = boundary.flush_poster()
    def fail():
        attempted.append('failure')
        raise ValueError('flush execution')
    result = poster(fail)
    while posted:
        posted.pop(0)()
    with pytest.raises(ValueError, match='flush execution'):
        result.result(timeout=0)
    assert poster.future is result
    poster.retry()
    assert attempted == ['failure']
    assert len(boundary.errors) == 1
    success = poster(lambda: attempted.append('success'))
    while posted:
        posted.pop(0)()
    assert success.result(timeout=0) is None
    assert attempted == ['failure', 'success']
    boundary.close()


def test_synchronous_subscribe_notification_and_failed_delivery_recover():
    posted, threads = [], []
    boundary = MainThreadBoundary(posted.append)
    def subscribe(callback):
        callback()
        return lambda: None
    ref = boundary.wrap_store(ExternalStoreRef('immediate', subscribe, lambda: 1))
    with boundary.operation():
        cleanup = ref.subscribe(lambda: threads.append(get_ident()))
        assert threads == []
    assert threads == [get_ident()]
    cleanup()
    bad, retire = boundary.notification(lambda: 1 / 0)
    bad()
    while posted:
        posted.pop(0)()
    assert len(boundary.errors) == 1
    good, _ = boundary.notification(lambda: threads.append(get_ident()))
    good()
    while posted:
        posted.pop(0)()
    assert threads == [get_ident(), get_ident()]
    retire()
    boundary.close()
