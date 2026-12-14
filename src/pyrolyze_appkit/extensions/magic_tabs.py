#@pyrolyze
"""Native AppKit panes and owned windows for a Magic Tabs workbench."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import TYPE_CHECKING
from weakref import ref

from pyrolyze.motion import Motion
from pyrolyze.api import use_grip
from pyrolyze.api import advertise_mount, keyed, mount, mount_key, pyrolyze, slotted, use_effect, use_memo
from pyrolyze.magic_tabs import Arrangement, Floating, Region, Rejected, Tab, TabId, Workbench
from pyrolyze.runtime import SlotRuntimeContext
from pyrolyze.runtime.authored_mounts import AUTHORED_MOUNT_ENGINE
from pyrolyze.windows import Window
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


if TYPE_CHECKING:
    from AppKit import NSSegmentedControl, NSView
    from pyrolyze_appkit._contracts import MainThreadBoundary
    from ._tab_docking import AppKitDocking


@dataclass(slots=True)
class _PagePresentation:
    workbench: Workbench
    tab_id: TabId
    docking: AppKitDocking | None
    region: str | None
    view: NSView | None = None
    visible: bool = True
    endings: dict[NSView, Callable[[], None]] = field(default_factory=dict)

    def mount_view(self, view: NSView) -> None:
        self.view = view
        view.setHidden_(not self.visible)
        if self.docking is not None and self.region is not None:
            self.docking.page_mounted(self.region, self.tab_id, view)

    def unmount_view(self, view: NSView) -> None:
        if self.view is view:
            self.view = None
        if self.docking is not None and self.region is not None:
            self.docking.page_unmounted(self.region, self.tab_id, view)

    def set_visible(self, visible: bool) -> None:
        self.visible = visible
        if self.view is not None:
            self.view.setHidden_(not visible)

    def mount_marker(self, marker: NSView) -> None:
        marker.setHidden_(True)
        self.endings[marker] = self.workbench.hold_presentation(self.tab_id)

    def unmount_marker(self, marker: NSView) -> None:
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
    docking: AppKitDocking
    _current: NSSegmentedControl | None = None
    _strips: dict[NSSegmentedControl, _StripBinding] = field(default_factory=dict)

    def mount_pane(self, pane: NSView) -> None:
        self.docking.pane_mounted(self.region_id, pane)

    def unmount_pane(self, pane: NSView) -> None:
        self.docking.pane_unmounted(self.region_id, pane)

    def mount(self, tab_ids: tuple[TabId, ...], strip: NSSegmentedControl) -> None:
        from pyrolyze_appkit.native_host import _Target

        target = _Target.alloc().init()
        target.invoke = self._capture
        target.report_failure = self.boundary._report
        self._strips[strip] = _StripBinding(tab_ids, target, strip.target(), strip.action())
        self._current = strip
        strip.setTarget_(target)
        strip.setAction_("activate:")
        self.docking.strip_mounted(self.region_id, strip, tab_ids, self._queue_activation)

    def unmount(self, strip: NSSegmentedControl) -> None:
        self.docking.strip_unmounted(self.region_id, strip)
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
            self._queue_activation(binding.tab_ids[index])

    def _queue_activation(self, tab_id: TabId) -> None:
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
        else:
            strip.setSelectedSegment_(self._strips[strip].tab_ids.index(tab_id))

    def _restore_selection(self) -> None:
        strip = self._current
        if strip is None:
            return
        region = next((region for region in self.workbench.presentation.regions if region.id == self.region_id), None)
        if region is not None:
            index = _selected_index(self._strips[strip].tab_ids, region.selected)
            strip.setSelectedSegment_(index if index is not None else -1)


@pyrolyze
def _TabContents(workbench: Workbench, tab: Tab, visible: bool,
                 docking: AppKitDocking | None = None, region: str | None = None) -> None:
    presentation = use_memo(lambda: _PagePresentation(workbench, tab.id, docking, region),
                            deps=(workbench, tab.id, docking, region))
    use_effect(lambda: presentation.set_visible(visible), deps=(presentation, visible))
    with AK.column(on_mount=presentation.mount_view, on_unmount=presentation.unmount_view):
        with mount(AK.mounts.views(stretch=1)):
            with AK.column():
                advertise_mount(tab.mount_name, target=AK.mounts.views(stretch=1), expose=True)
        # Run after the content subtree's native unmount handlers, including
        # when tearing down a workbench after AppKit's event loop has stopped.
        AK.view(on_mount=presentation.mount_marker, on_unmount=presentation.unmount_marker)


@pyrolyze
def _Pane(workbench: Workbench, region: Region, boundary: MainThreadBoundary, docking: AppKitDocking) -> None:
    selection = use_memo(lambda: _PaneSelection(workbench, region.id, boundary, docking),
                         deps=(workbench, region.id, boundary, docking))
    use_effect(lambda: docking.update_chooser(region), deps=(docking, region))
    with AK.column(spacing=6, motion=Motion.OFF, on_mount=selection.mount_pane, on_unmount=selection.unmount_pane):
        if region.tabs:
            for tabs in keyed((region.tabs,), key=_tab_ids):
                tab_ids = _tab_ids(tabs)
                AK.segmented(
                    labels=_labels(tabs),
                    selected=_selected_index(tab_ids, region.selected),
                    on_mount=partial(selection.mount, tab_ids),
                    on_unmount=selection.unmount,
                )
        if workbench.show_tab_chooser and len(region.tabs) > 1:
            AK.view(min_height=24, max_height=24, on_mount=partial(docking.chooser_mounted, region.id),
                    on_unmount=partial(docking.chooser_unmounted, region.id))
        for tab in keyed(region.tabs, key=lambda tab: tab.id):
            with mount(AK.mounts.views(stretch=1)):
                with _TabContents(workbench, tab, tab.id == region.selected, docking, region.id):
                    advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)


def _host_boundary(*, __pyrolyze_ctx: SlotRuntimeContext) -> MainThreadBoundary:
    from pyrolyze_appkit.native_host import _AppKitEngine

    engine = __pyrolyze_ctx.get_app_context(AUTHORED_MOUNT_ENGINE)
    if not isinstance(engine, _AppKitEngine):
        raise RuntimeError("AppKit Magic Tabs requires a host with authored mount planning")
    return engine.boundary


def _make_docking(workbench: Workbench, boundary: MainThreadBoundary) -> AppKitDocking:
    from ._tab_docking import AppKitDocking

    return AppKitDocking(workbench, boundary)


@pyrolyze
def DockedTabs(workbench: Workbench, arrangement: Arrangement) -> None:
    """Compose side-by-side regions with native segmented tab selectors."""
    boundary = slotted(_host_boundary)
    docking = use_memo(lambda: _make_docking(workbench, boundary), deps=(workbench, boundary))
    use_effect(lambda: docking.project(arrangement), deps=(docking, arrangement))
    with AK.row(spacing=8, motion=Motion.OFF, on_mount=docking.mount, on_unmount=docking.unmount):
        for region in keyed(arrangement.regions, key=lambda region: region.id):
            with mount(AK.mounts.views()):
                with _Pane(workbench, region, boundary, docking):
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
    state = use_grip(workbench._presentation_ref())
    tab = state.current_tab(host)
    with Window(tab.title, on_close_requested=partial(_request_close, workbench, host)):
        with _TabContents(workbench, tab, True):
            advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)
