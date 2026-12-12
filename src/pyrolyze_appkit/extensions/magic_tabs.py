#@pyrolyze
"""Native AppKit panes and owned windows for a Magic Tabs workbench."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING, Protocol
from weakref import ref

from pyrolyze.api import advertise_mount, keyed, mount, mount_key, pyrolyze, slotted, use_effect, use_memo
from pyrolyze.magic_tabs import Arrangement, Floating, Region, Rejected, Tab, TabId, Workbench
from pyrolyze.runtime import SlotRuntimeContext
from pyrolyze.runtime.authored_mounts import AUTHORED_MOUNT_ENGINE
from pyrolyze.windows import Window
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


if TYPE_CHECKING:
    from AppKit import NSSegmentedControl
    from pyrolyze_appkit._contracts import MainThreadBoundary


class _View(Protocol):
    def setHidden_(self, hidden: bool) -> None: ...


@dataclass(slots=True)
class _PagePresentation:
    workbench: Workbench
    tab_id: TabId
    view: _View | None = None
    visible: bool = True
    endings: dict[_View, Callable[[], None]] = field(default_factory=dict)

    def mount_view(self, view: _View) -> None:
        self.view = view
        view.setHidden_(not self.visible)

    def unmount_view(self, view: _View) -> None:
        if self.view is view:
            self.view = None

    def set_visible(self, visible: bool) -> None:
        self.visible = visible
        if self.view is not None:
            self.view.setHidden_(not visible)

    def mount_marker(self, marker: _View) -> None:
        marker.setHidden_(True)
        self.endings[marker] = self.workbench.hold_presentation(self.tab_id)

    def unmount_marker(self, marker: _View) -> None:
        self.endings.pop(marker)()


def _tab_ids(tabs: tuple[Tab, ...]) -> tuple[TabId, ...]:
    return tuple(tab.id for tab in tabs)


def _labels(tabs: tuple[Tab, ...]) -> tuple[str, ...]:
    return tuple(tab.title for tab in tabs)


def _selected_index(tab_ids: tuple[TabId, ...], selected: TabId | None) -> int | None:
    return next((index for index, tab_id in enumerate(tab_ids) if tab_id == selected), None)


@dataclass(slots=True)
class _StripBinding:
    tab_ids: tuple[TabId, ...]
    target: object
    previous_target: object
    previous_action: bytes | str | None


@dataclass(slots=True, weakref_slot=True)
class _PaneSelection:
    workbench: Workbench
    region_id: str
    boundary: MainThreadBoundary
    _current: NSSegmentedControl | None = None
    _strips: dict[NSSegmentedControl, _StripBinding] = field(default_factory=dict)

    def mount(self, tab_ids: tuple[TabId, ...], strip: NSSegmentedControl) -> None:
        from pyrolyze_appkit.native_host import _Target

        target = _Target.alloc().init()
        target.invoke = self._capture
        target.report_failure = self.boundary._report
        self._strips[strip] = _StripBinding(tab_ids, target, strip.target(), strip.action())
        self._current = strip
        strip.setTarget_(target)
        strip.setAction_("activate:")

    def unmount(self, strip: NSSegmentedControl) -> None:
        if self._current is strip:
            self._current = None
        # The old strip can still receive an action until native placement ends.
        # The completion also runs if host teardown closes the queue.
        self.boundary.submit(lambda: None).add_done_callback(lambda _future: self._restore_target(strip))

    def _restore_target(self, strip: NSSegmentedControl) -> None:
        binding = self._strips.pop(strip)
        try:
            strip.setAction_(binding.previous_action)
            strip.setTarget_(binding.previous_target)
        except Exception as error:
            self.boundary._report(error)

    def _capture(self, strip: NSSegmentedControl) -> None:
        binding = self._strips.get(strip)
        index = strip.selectedSegment()
        if binding is not None and strip.superview() is not None and 0 <= index < len(binding.tab_ids):
            # Capture the attached ID before a reorder can replace the strip.
            tab_id = binding.tab_ids[index]
            owner = ref(self)

            def deliver() -> None:
                selection = owner()
                if selection is None:
                    return
                boundary = selection.boundary
                boundary._submit(partial(selection._activate, tab_id), post=False)
                boundary._drain()

            # Root shutdown drains admitted work before tearing down its view.
            # Wait for the dispatcher before putting the action on that queue.
            self.boundary._post(deliver)

    def _activate(self, tab_id: TabId) -> None:
        strip = self._current
        if strip is None or tab_id not in self._strips[strip].tab_ids:
            return
        if isinstance(self.workbench.select(tab_id, from_region=self.region_id), Rejected):
            self._restore_selection()

    def _restore_selection(self) -> None:
        strip = self._current
        if strip is None:
            return
        region = next((region for region in self.workbench.snapshot.regions if region.id == self.region_id), None)
        if region is not None:
            index = _selected_index(self._strips[strip].tab_ids, region.selected)
            strip.setSelectedSegment_(index if index is not None else -1)


@pyrolyze
def _TabContents(workbench: Workbench, tab: Tab, visible: bool) -> None:
    presentation = use_memo(lambda: _PagePresentation(workbench, tab.id), deps=(workbench, tab.id))
    use_effect(lambda: presentation.set_visible(visible), deps=(presentation, visible))
    with AK.column(on_mount=presentation.mount_view, on_unmount=presentation.unmount_view):
        with mount(AK.mounts.views(stretch=1)):
            with AK.column():
                advertise_mount(tab.mount_name, target=AK.mounts.views(stretch=1), expose=True)
        # Run after the content subtree's native unmount handlers, including
        # when tearing down a workbench after AppKit's event loop has stopped.
        AK.view(on_mount=presentation.mount_marker, on_unmount=presentation.unmount_marker)


@pyrolyze
def _Pane(workbench: Workbench, region: Region, boundary: MainThreadBoundary) -> None:
    selection = use_memo(lambda: _PaneSelection(workbench, region.id, boundary), deps=(workbench, region.id, boundary))
    with AK.column(spacing=6):
        if region.tabs:
            for tabs in keyed((region.tabs,), key=_tab_ids):
                tab_ids = _tab_ids(tabs)
                AK.segmented(
                    labels=_labels(tabs),
                    selected=_selected_index(tab_ids, region.selected),
                    on_mount=partial(selection.mount, tab_ids),
                    on_unmount=selection.unmount,
                )
        for tab in keyed(region.tabs, key=lambda tab: tab.id):
            with mount(AK.mounts.views(stretch=1)):
                with _TabContents(workbench, tab, tab.id == region.selected):
                    advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)


def _host_boundary(*, __pyrolyze_ctx: SlotRuntimeContext) -> MainThreadBoundary:
    from pyrolyze_appkit.native_host import _AppKitEngine

    engine = __pyrolyze_ctx.get_app_context(AUTHORED_MOUNT_ENGINE)
    if not isinstance(engine, _AppKitEngine):
        raise RuntimeError("AppKit Magic Tabs requires a host with authored mount planning")
    return engine.boundary


@pyrolyze
def DockedTabs(workbench: Workbench, arrangement: Arrangement) -> None:
    """Compose side-by-side regions with native segmented tab selectors."""
    boundary = slotted(_host_boundary)
    with AK.row(spacing=8):
        for region in keyed(arrangement.regions, key=lambda region: region.id):
            with mount(AK.mounts.views(stretch=1)):
                with _Pane(workbench, region, boundary):
                    for tab in keyed(region.tabs, key=lambda tab: tab.id):
                        advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)


def _request_close(workbench: Workbench, host: Floating) -> None:
    workbench.request_window_close(host)


@pyrolyze
def FloatingTab(workbench: Workbench, host: Floating) -> None:
    """Compose a floating host alongside the app's FloatingOutlet registration.

    Key the outlet loop by the Floating object so a delayed native close
    request belongs to the proper window. The content keeps its logical tab ID.
    """
    tab = host.tab
    with Window(tab.title, on_close_requested=partial(_request_close, workbench, host)):
        with _TabContents(workbench, tab, True):
            advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)
