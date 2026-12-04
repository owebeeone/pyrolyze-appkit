"""AppKit authored fixture runtime retained for native contract tests."""

from threading import current_thread, main_thread

from pyrolyze.api import MISSING
from pyrolyze.compiler import load_transformed_namespace
from pyrolyze.runtime import RenderContext, dirtyof

from .native_host import AppKit, AppHelper, NativeAppKitHost, NSObject


class NativeProof(NativeAppKitHost):
    def __init__(self, source=None, post=None, *, content_rect: tuple = ((0, 0), (320, 160)), title: str = ""):
        if current_thread() is not main_thread():
            raise RuntimeError("AppKit runtime entry requires the main thread")
        if source is None:
            raise ValueError("Pass authored fixture source to the AppKit experiment")
        namespace = load_transformed_namespace(source, module_name="appkit_proof.form")
        self.form = namespace["form"]._pyrolyze_meta._func
        super().__init__(post, content_rect=content_rect, title=title)
        self.events, self.edits, self.toggles = [], [], []
        self.click = self.events.append
        self.change = self.toggles.append
        self.context = RenderContext()

    def publish_committed(self, *, allow_empty=False):
        """Apply accepted runtime output inside the caller's mutation guard."""
        self._publish(self.context.committed_ui(), allow_empty=allow_empty)

    def render(self, label, reverse=False, *, checked=MISSING, spacing=MISSING):
        def render_and_apply():
            if self.node is None and (self.engine.objects or self._root_cleanup_pending):
                errors = self._clear_native_tree()
                for error in errors:
                    self.boundary._report(error)
                if self.engine.objects or self._root_cleanup_pending:
                    raise BaseExceptionGroup('AppKit cleanup must complete before rebuild', errors)
            self.form(self.context, dirtyof(value=True, reverse=True, click=True, edit=True,
                                            checked=True, change=True, spacing=True),
                      label, reverse, self.click, self.edits.append, checked, self.change, spacing)
            self.publish_committed()
        return self.boundary.run(render_and_apply)

    def submit_render(self, label, reverse=False, *, checked=MISSING, spacing=MISSING):
        return self.boundary.submit_operation(
            lambda: self.render(label, reverse, checked=checked, spacing=spacing)
        )

