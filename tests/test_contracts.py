from concurrent.futures import ThreadPoolExecutor
from threading import Thread

import pytest

from pyrolyze_appkit._contracts import ClosedHostError, MainThreadBoundary, ReentryError


def test_notification_waits_for_outer_boundary_and_retirement():
    posted, received = [], []
    gate = MainThreadBoundary(posted.append)
    delivery, retire = gate.notification(lambda: received.append('delivered'))
    with gate.operation():
        worker = Thread(target=delivery)
        worker.start()
        worker.join()
        assert received == []
        posted.pop(0)()
        assert received == []
    while posted:
        posted.pop(0)()
    assert received == ['delivered']
    delivery()
    retire()
    while posted:
        posted.pop(0)()
    assert received == ['delivered']


def test_reentry_rejected_and_deferred_close_settles_without_dispatch():
    posted, applied = [], []
    gate = MainThreadBoundary(posted.append)
    with gate.operation():
        with pytest.raises(ReentryError):
            gate.run(lambda: applied.append('recursive'))
        pending = gate.submit(lambda: applied.append('queued'))
        gate.close(lambda: applied.append('dispose'))
        assert applied == []
        with pytest.raises(ClosedHostError):
            pending.result()
    assert applied == ['dispose']
    while posted:
        posted.pop(0)()
    assert applied == ['dispose']


def test_posting_and_apply_errors_settle_and_queue_recovers():
    def fail_post(callback):
        raise ValueError('posting')
    gate = MainThreadBoundary(fail_post)
    with pytest.raises(ValueError, match='posting'):
        gate.submit(lambda: None).result()
    posted = []
    gate = MainThreadBoundary(posted.append)
    failure = gate.submit(lambda: 1 / 0)
    success = gate.submit(lambda: 7)
    while posted:
        posted.pop(0)()
    with pytest.raises(ZeroDivisionError):
        failure.result()
    assert success.result() == 7


def test_main_thread_calls_do_not_overtake_queue():
    posted, applied = [], []
    gate = MainThreadBoundary(posted.append)
    earlier = gate.submit(lambda: applied.append(1))
    gate.run(lambda: applied.append(2))
    assert earlier.done()
    assert applied == [1, 2]


def test_close_racing_admission_always_settles():
    posted, applied = [], []
    gate = MainThreadBoundary(posted.append)
    with ThreadPoolExecutor(max_workers=4) as pool:
        submissions = [pool.submit(gate.submit, lambda: applied.append(1)) for _ in range(40)]
        gate.close()
    for item in submissions:
        with pytest.raises(ClosedHostError):
            item.result().result()
    while posted:
        posted.pop(0)()
    assert applied == []


def test_wrong_thread_runtime_entry_rejected():
    gate = MainThreadBoundary(lambda callback: None)
    with ThreadPoolExecutor(max_workers=1) as pool:
        with pytest.raises(RuntimeError, match='main thread'):
            pool.submit(gate.run, lambda: None).result()


@pytest.mark.parametrize('fail', [False, True])
def test_close_waits_for_active_submission_terminal_before_pending_settlement(fail):
    posted, order, pending = [], [], []
    gate = MainThreadBoundary(posted.append)

    def active_callback():
        gate.close(lambda: order.append('dispose'))
        assert not pending[0].done()
        rejected = gate.submit(lambda: order.append('late'))
        with pytest.raises(ClosedHostError):
            rejected.result(timeout=0)
        if fail:
            raise ValueError('active failure')
        return 7

    active = gate.submit(active_callback)
    pending.append(gate.submit(lambda: order.append('must-not-run')))
    active.add_done_callback(lambda future: order.append('active'))
    pending[0].add_done_callback(lambda future: order.append('pending'))
    posted.pop(0)()
    if fail:
        with pytest.raises(ValueError, match='active failure'):
            active.result(timeout=0)
    else:
        assert active.result(timeout=0) == 7
    with pytest.raises(ClosedHostError):
        pending[0].result(timeout=0)
    assert order == ['active', 'dispose', 'pending']
    while posted:
        posted.pop(0)()
    assert order == ['active', 'dispose', 'pending']


@pytest.mark.parametrize('queued', [False, True])
def test_deferred_disposal_failure_is_reported_without_masking_result(queued):
    posted, reported = [], []
    gate = MainThreadBoundary(posted.append, reported.append)

    def dispose():
        with pytest.raises(ReentryError):
            gate.run(lambda: None)
        raise ValueError('disposal')

    def callback():
        gate.close(dispose)
        return 7

    if queued:
        result = gate.submit(callback)
        pending = gate.submit(lambda: None)
        posted.pop(0)()
        assert result.result(timeout=0) == 7
        with pytest.raises(ClosedHostError):
            pending.result(timeout=0)
    else:
        assert gate.run(callback) == 7
    assert len(gate.errors) == 1
    assert reported == gate.errors
    assert str(reported[0]) == 'disposal'
    assert not gate._active
    while posted:
        posted.pop(0)()
    assert len(gate.errors) == 1


def test_queued_operation_enters_host_without_permitting_sync_reentry():
    posted, order = [], []
    gate = MainThreadBoundary(posted.append)

    def render():
        with pytest.raises(ReentryError):
            gate.run(lambda: order.append('recursive'))
        with pytest.raises(ReentryError):
            with gate.operation():
                pass
        order.append('render')
        return 7

    with gate.operation():
        ordinary = gate.submit(lambda: gate.run(render))
        queued = gate.submit_operation(lambda: gate.run(render))
        tail = gate.submit(lambda: order.append('tail'))
        def completed(future):
            with pytest.raises(ReentryError):
                gate.run(lambda: order.append('future reentry'))
            order.append('completed')
        queued.add_done_callback(completed)
        assert order == []
    with pytest.raises(ReentryError):
        ordinary.result(timeout=0)
    assert queued.result(timeout=0) == 7
    assert tail.done()
    assert order == ['render', 'completed', 'tail']


def test_queued_operation_close_keeps_pending_until_entry_future_finishes():
    posted, order = [], []
    gate = MainThreadBoundary(posted.append)
    def render():
        gate.close(lambda: order.append('dispose'))
        assert not pending.done()
        return 7
    active = gate.submit_operation(lambda: gate.run(render))
    pending = gate.submit(lambda: order.append('must-not-run'))
    active.add_done_callback(lambda future: order.append('active'))
    posted.pop(0)()
    assert active.result(timeout=0) == 7
    with pytest.raises(ClosedHostError):
        pending.result(timeout=0)
    assert order == ['active', 'dispose']
