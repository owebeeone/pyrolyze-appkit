"""Native window operations for the shared declarative window component."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any
import weakref

import AppKit
from Foundation import NSObject

from ._contracts import MainThreadBoundary

if TYPE_CHECKING:
    from pyrolyze.backends.windows import WindowIconImages


def create_window(content_rect: tuple, title: str) -> AppKit.NSWindow:
    style = (
        AppKit.NSWindowStyleMaskTitled
        | AppKit.NSWindowStyleMaskResizable
        | AppKit.NSWindowStyleMaskClosable
        | AppKit.NSWindowStyleMaskMiniaturizable
    )
    window = AppKit.NSWindow(contentRect=content_rect, styleMask=style,
                            backing=AppKit.NSBackingStoreBuffered, defer=False)
    window.setReleasedWhenClosed_(False)
    window.setTitle_(title)
    return window


def _load_icon(images: Sequence[str]) -> AppKit.NSImage:
    loaded = []
    for path in images:
        image = AppKit.NSImage.alloc().initWithContentsOfFile_(path)
        if image is None:
            raise ValueError(f"window icon is not a readable image: {path}")
        loaded.append(image)
    # The Dock scales one large picture better than several small ones.
    return max(loaded, key=lambda image: image.size().width)


def _post_close_request(callback: Callable[[], None]) -> None:
    from Foundation import NSRunLoop

    # AppHelper.callAfter can run inline when a native close is already on the
    # main thread. Let Cocoa finish asking the delegate before applying state.
    NSRunLoop.mainRunLoop().performBlock_(callback)


class _PyrolyzeManagedWindowDelegate(NSObject):
    owner: weakref.ReferenceType[ManagedAppKitWindow]

    def windowShouldClose_(self, _sender: Any) -> bool:
        owner = self.owner()
        if owner is None or owner.on_close_requested is None:
            return True
        owner.queue_close_request()
        return False

    def windowWillClose_(self, _notification: Any) -> None:
        owner = self.owner()
        if owner is not None:
            owner.close_child_windows()


class ManagedAppKitWindow:
    """One NSWindow, its retained delegate, and its native child relationships."""

    def __init__(
        self,
        boundary: MainThreadBoundary,
        close_dispatcher: Callable[[Callable[[], None]], None] | None = None,
    ) -> None:
        self.boundary = boundary
        self._close_dispatcher = close_dispatcher if close_dispatcher is not None else _post_close_request
        self.window = create_window(((0, 0), (480, 320)), "")
        self.on_close_requested: Callable[[], None] | None = None
        self._children: tuple[ManagedAppKitWindow, ...] = ()
        self._presented = False
        self._center_on_show = False
        self._icon_node: WindowIconImages | None = None
        self._has_icon = False
        self._delegate = _PyrolyzeManagedWindowDelegate.alloc().init()
        self._delegate.owner = weakref.ref(self)
        self.window.setDelegate_(self._delegate)

    def set_title(self, title: str) -> None:
        self.window.setTitle_(title)

    def set_width(self, width: int) -> None:
        size = self.window.contentRectForFrameRect_(self.window.frame()).size
        self._resize_content(width, size.height)

    def set_height(self, height: int) -> None:
        size = self.window.contentRectForFrameRect_(self.window.frame()).size
        self._resize_content(size.width, height)

    def set_min_width(self, width: int) -> None:
        self._set_content_minimum(width, self.window.contentMinSize().height)

    def set_min_height(self, height: int) -> None:
        self._set_content_minimum(self.window.contentMinSize().width, height)

    def _resize_content(self, width: float, height: float) -> None:
        minimum = self.window.contentMinSize()
        self.window.setContentSize_((max(width, minimum.width), max(height, minimum.height)))

    def _set_content_minimum(self, width: float, height: float) -> None:
        self.window.setContentMinSize_((width, height))
        size = self.window.contentRectForFrameRect_(self.window.frame()).size
        if size.width < width or size.height < height:
            self._resize_content(size.width, size.height)

    def set_center(self, center: bool) -> None:
        if center and self.window.isVisible():
            self.window.center()
        else:
            self._center_on_show = center

    def set_on_close_requested(self, callback: Callable[[], None] | None) -> None:
        self.on_close_requested = callback

    def queue_close_request(self) -> None:
        owner_ref = weakref.ref(self)

        def enqueue() -> None:
            owner = owner_ref()
            if owner is not None and owner.on_close_requested is not None:
                owner.boundary.submit(owner._deliver_close_request)

        # Defer before entering the boundary queue. Earlier AppKit events may
        # drain that queue while Cocoa is still processing the close request.
        try:
            self._close_dispatcher(enqueue)
        except Exception as error:
            self.boundary._report(error)

    def _deliver_close_request(self) -> None:
        callback = self.on_close_requested
        if callback is not None:
            callback()

    def sync_content(self, children: Sequence[AppKit.NSView]) -> None:
        view = children[0] if children else AppKit.NSView.alloc().init()
        view.setAutoresizingMask_(AppKit.NSViewWidthSizable | AppKit.NSViewHeightSizable)
        self.window.setContentView_(view)

    def detach_content(self, view: AppKit.NSView) -> None:
        if self.window.contentView() is view:
            self.sync_content(())

    def sync_icon(self, icons: Sequence[WindowIconImages]) -> None:
        """Show the icon in the Dock. macOS windows have no icon of their own."""
        self._icon_node = icons[0] if icons else None
        image = _load_icon(icons[0].images) if icons else None
        if image is not None or self._has_icon:
            # None restores the icon of the application bundle.
            AppKit.NSApplication.sharedApplication().setApplicationIconImage_(image)
        self._has_icon = image is not None

    def detach_icon(self, icon: WindowIconImages) -> None:
        if self._icon_node is icon:
            self.sync_icon(())

    def sync_windows(self, windows: Sequence[ManagedAppKitWindow]) -> None:
        previous = self._children
        self._children = tuple(windows)
        for child in previous:
            if child not in self._children and child.window.parentWindow() is self.window:
                self.window.removeChildWindow_(child.window)
        for child in self._children:
            if child not in previous:
                self.window.addChildWindow_ordered_(child.window, AppKit.NSWindowAbove)
                if self.window.isVisible():
                    child.present()

    def present(self) -> None:
        if self._presented:
            return
        if self._center_on_show:
            self.window.center()
            self._center_on_show = False
        self.window.makeKeyAndOrderFront_(None)
        self._presented = True
        for child in self._children:
            child.present()

    def close_child_windows(self) -> None:
        for child in self._children:
            child.window.close()

    def dispose(self) -> None:
        self.on_close_requested = None
        self.sync_icon(())
        self.sync_windows(())
        parent = self.window.parentWindow()
        if parent is not None:
            parent.removeChildWindow_(self.window)
        self.window.setDelegate_(None)
        self.window.close()
        self.window.setContentView_(None)
