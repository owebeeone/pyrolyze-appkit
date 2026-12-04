"""Provisional A1 main-thread boundary; not a frozen host API."""

from collections import deque
from concurrent.futures import Future
from contextlib import contextmanager
from threading import Lock, get_ident, main_thread
import weakref


class ClosedHostError(RuntimeError):
    pass


class ReentryError(RuntimeError):
    pass


class _FlushFuture(Future):
    # Core owns the latched invalidation; cancelling delivery would strand it.
    def cancel(self):
        return False


class FlushPoster:
    """Keep an undispatched runtime flush in the host queue after post failure."""

    def __init__(self, boundary):
        self._boundary = boundary
        self.last_submission = None
        self.future = None

    def __call__(self, callback):
        self._boundary.assert_main_thread()
        started = False

        def flush():
            nonlocal started
            started = True
            return callback()

        submitted = self._boundary._submit(flush, cancellable=False)
        self.last_submission = self.future = submitted

        def completed(future):
            if started:
                return
            error = None if future.cancelled() else future.exception()
            if isinstance(error, ClosedHostError):
                return
            # Core already latched the post. Retain the callback rather than
            # changing runtime flags or repeating a failing native post.
            self.future = self._boundary._submit(flush, post=False, cancellable=False)

        submitted.add_done_callback(completed)
        return submitted

    def retry(self):
        """Drain retained work on the main thread; no dispatcher tick is needed."""
        self._boundary._drain()
        return self.future


class MainThreadBoundary:
    def __init__(self, post, report_error=None):
        self._owner = main_thread().ident
        self.assert_main_thread()
        self._post = post
        self._report_error = report_error
        self._lock = Lock()
        self._queue = deque()
        self._closed = False
        self._active = False
        self._draining = False
        self._current_future = None
        self._closing_pending = []
        self._dispose = None
        self.errors = []

    def assert_main_thread(self):
        if get_ident() != self._owner:
            raise RuntimeError('AppKit runtime entry requires the main thread')

    def _report(self, error):
        with self._lock:
            self.errors.append(error)
        if self._report_error is not None and get_ident() == self._owner:
            try:
                self._report_error(error)
            except BaseException:
                # An error reporter cannot unwind through a native callback.
                pass

    @contextmanager
    def operation(self):
        self.assert_main_thread()
        if self._active:
            raise ReentryError('recursive host mutation is not allowed')
        with self._lock:
            if self._closed:
                raise ClosedHostError('AppKit host is closed')
        self._active = True
        try:
            yield
        finally:
            try:
                if self._current_future is None:
                    self._finish_close()
            finally:
                self._active = False
                self._drain()

    def run(self, callback):
        self.assert_main_thread()
        if self._active:
            raise ReentryError('recursive host mutation is not allowed')
        self._drain()
        with self.operation():
            return callback()

    def submit(self, callback):
        """Queue a mutation under the guard, including its Future callbacks."""
        return self._submit(callback)

    def submit_operation(self, callback):
        """Queue an entry thunk that calls a guarded host API such as render()."""
        return self._submit(callback, operation=True)

    def flush_poster(self):
        """Create a backend-local adapter for RenderContext.set_flush_poster()."""
        self.assert_main_thread()
        return FlushPoster(self)

    def _submit(self, callback, *, operation=False, post=True, cancellable=True):
        future = Future() if cancellable else _FlushFuture()
        with self._lock:
            if self._closed:
                rejected = True
            else:
                rejected = False
                self._queue.append((future, callback, operation))
        if rejected:
            future.set_exception(ClosedHostError('AppKit host is closed'))
            return future
        if not post:
            return future
        owner = weakref.ref(self)

        def dispatched():
            boundary = owner()
            if boundary is not None:
                boundary._drain()

        try:
            self._post(dispatched)
        except Exception as error:
            with self._lock:
                removed = next((item for item in self._queue if item[0] is future), None)
                if removed is not None:
                    self._queue.remove(removed)
            if removed is not None and future.set_running_or_notify_cancel():
                future.set_exception(error)
                self._report(error)
        return future

    def _drain(self):
        self.assert_main_thread()
        if self._active or self._draining:
            return
        self._draining = True
        self._active = True
        try:
            while True:
                with self._lock:
                    if self._closed or not self._queue:
                        break
                    future, callback, operation = self._queue.popleft()
                if not future.set_running_or_notify_cancel():
                    continue
                self._current_future = future
                # An entry thunk is outside the mutation guard, but never
                # outside the queue guard. Its run()/operation() owns mutation.
                self._active = not operation
                try:
                    value = callback()
                except BaseException as error:
                    self._active = True
                    future.set_exception(error)
                    self._report(error)
                else:
                    self._active = True
                    future.set_result(value)
                finally:
                    self._active = True
                    self._current_future = None
        finally:
            try:
                self._finish_close()
            finally:
                self._active = False
                self._draining = False

    def _finish_close(self):
        # Disposal and pending completion callbacks can synchronously notify.
        if self._dispose is not None:
            dispose, self._dispose = self._dispose, None
            try:
                dispose()
            except BaseException as error:
                self._report(error)
        pending, self._closing_pending = self._closing_pending, []
        for future, _, _ in pending:
            if future.set_running_or_notify_cancel():
                future.set_exception(ClosedHostError('AppKit host is closed'))

    def close(self, dispose=None):
        self.assert_main_thread()
        with self._lock:
            if self._closed:
                return
            self._closed = True
            pending = list(self._queue)
            self._queue.clear()
        self._dispose = dispose
        if self._current_future is not None:
            self._closing_pending.extend(pending)
        else:
            for future, _, _ in pending:
                if future.set_running_or_notify_cancel():
                    future.set_exception(ClosedHostError('AppKit host is closed'))
        if not self._active:
            self._drain()

    def notification(self, callback):
        self.assert_main_thread()
        active = True
        owner = weakref.ref(self)

        def deliver():
            boundary = owner()
            if boundary is not None:
                def invoke():
                    if active:
                        callback()
                return boundary.submit(invoke)

        def retire():
            nonlocal active, callback
            self.assert_main_thread()
            active = False
            callback = None

        return deliver, retire

    def wrap_store(self, ref):
        """Install ingress before subscribe can synchronously notify."""
        self.assert_main_thread()
        from pyrolyze.runtime import ExternalStoreRef

        def get():
            self.assert_main_thread()
            return ref.get()

        def subscribe(callback):
            self.assert_main_thread()
            deliver, retire = self.notification(callback)
            try:
                unsubscribe = ref.subscribe(deliver)
                if not callable(unsubscribe):
                    raise TypeError('subscribe must return a cleanup callable')
            except BaseException:
                retire()
                raise

            def cleanup():
                retire()
                unsubscribe()

            return cleanup

        return ExternalStoreRef(identity=ref.identity, subscribe=subscribe, get=get)
