#@pyrolyze
"""Native AppKit panes and owned windows for a Magic Tabs workbench."""

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial
from typing import Protocol

from pyrolyze.api import advertise_mount, keyed, mount, mount_key, pyrolyze, use_effect, use_memo
from pyrolyze.magic_tabs import Arrangement, Floating, Region, Tab, TabId, Workbench
from pyrolyze.windows import Window
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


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


def _selected_index(tabs: tuple[Tab, ...], selected: TabId | None) -> int | None:
    return next((i for i, tab in enumerate(tabs) if tab.id == selected), None)


def _select(workbench: Workbench, region_id: str, tabs: tuple[Tab, ...], index: int) -> None:
    if 0 <= index < len(tabs):
        workbench.select(tabs[index].id, from_region=region_id)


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
def _Pane(workbench: Workbench, region: Region) -> None:
    with AK.column(spacing=6):
        if region.tabs:
            # Recreate an index-based strip if the attached IDs change. A
            # queued action from its old labels then loses its native token.
            for tabs in keyed((region.tabs,), key=_tab_ids):
                AK.segmented(
                    labels=_labels(tabs),
                    selected=_selected_index(tabs, region.selected),
                    on_select=partial(_select, workbench, region.id, tabs),
                )
        for tab in keyed(region.tabs, key=lambda tab: tab.id):
            with mount(AK.mounts.views(stretch=1)):
                with _TabContents(workbench, tab, tab.id == region.selected):
                    advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)


@pyrolyze
def DockedTabs(workbench: Workbench, arrangement: Arrangement) -> None:
    """Compose side-by-side regions with native segmented tab selectors."""
    with AK.row(spacing=8):
        for region in keyed(arrangement.regions, key=lambda region: region.id):
            with mount(AK.mounts.views(stretch=1)):
                with _Pane(workbench, region):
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
