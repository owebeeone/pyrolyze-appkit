"""Real AppKit input, painted cues, and arrangement geometry for Magic Tabs."""

from collections.abc import Callable
from functools import partial
from weakref import ref

from AppKit import (
    NSBackingStoreBuffered, NSFloatingWindowLevel, NSPanel, NSScreen,
    NSWindowStyleMaskNonactivatingPanel, NSWindowCollectionBehaviorFullScreenAuxiliary,
    NSEventModifierFlagCommand, NSEventModifierFlagControl, NSEventModifierFlagOption,
    NSEventModifierFlagShift, NSUserInterfaceLayoutDirectionRightToLeft,
    NSBezierPath, NSFont, NSFontAttributeName, NSForegroundColorAttributeName,
    NSApplication, NSColor, NSCursor, NSContainsRect, NSIntersectionRect, NSIntersectsRect, NSIsEmptyRect, NSPointInRect,
    NSEvent, NSEventMaskKeyDown, NSEventMaskLeftMouseDown, NSEventMaskLeftMouseDragged,
    NSEventMaskLeftMouseUp, NSEventTypeKeyDown, NSEventTypeLeftMouseDown, NSEventTypeLeftMouseDragged,
    NSEventMaskScrollWheel, NSEventPhaseBegan, NSEventTypeScrollWheel,
    NSEventTypeLeftMouseUp, NSPopUpButton, NSRectFill, NSSegmentedControl, NSStackView,
    NSView, NSViewFrameDidChangeNotification, NSViewHeightSizable, NSViewWidthSizable,
    NSSegmentDistributionFillEqually, NSSegmentDistributionFillProportionally, NSWindowBelow, NSWindowDidResignKeyNotification,
)
from Foundation import NSNotificationCenter, NSObject, NSRect, NSString
from objc import python_method

from pyrolyze.magic_tabs import Arrangement, Floating, Region, TabId, Workbench, tab_choice_labels
from pyrolyze.magic_tabs.splitters import Splitters
from pyrolyze.magic_tabs.drag import DockDrag, DragFeedback, DropCue, HitBounds, PaneHit, TabHit, contains, cue_strokes
from pyrolyze_appkit._contracts import MainThreadBoundary

from ._tab_strip import mount_face, on_close, segment_frames, set_strip_colors
from ..motion import Tracks


def _ns_rect(bounds: HitBounds) -> tuple[tuple[float, float], tuple[float, float]]:
    x, y, width, height = bounds
    return (x, y), (width, height)


def _view_covers(view: NSView, parent: NSView, footprints: tuple[NSRect, ...]) -> bool:
    if view.isHidden() or not view.alphaValue():
        return False
    visible = NSIntersectionRect(view.bounds(), view.visibleRect())
    bounds = view.convertRect_toView_(visible, parent)
    return (any(NSIntersectsRect(bounds, footprint) for footprint in footprints)
            or any(_view_covers(child, parent, footprints) for child in view.subviews()))


def _incoming_bounds(cue: DropCue) -> HitBounds:
    assert cue.incoming is not None
    if cue.edge is None and cue.pane.native_bounds is not None:
        return cue.pane.native_bounds
    return cue.incoming


class _MagicTabsSplitter(NSView):
    vertical = False

    def resetCursorRects(self):
        cursor = NSCursor.resizeUpDownCursor() if self.vertical else NSCursor.resizeLeftRightCursor()
        self.addCursorRect_cursor_(self.bounds(), cursor)

    def drawRect_(self, dirty):
        NSColor.separatorColor().setFill()
        NSRectFill(self.bounds())
        width, height = self.bounds().size
        NSColor.secondaryLabelColor().setFill()
        if self.vertical:
            NSRectFill(((width / 2 - 16, 0), (32, height)))
        else:
            NSRectFill(((0, height / 2 - 16), (width, 32)))


def _draw_guides(feedback: DragFeedback, *, badge: bool = False) -> None:
    def color(rgb: int):
        return NSColor.colorWithSRGBRed_green_blue_alpha_(
            (rgb >> 16) / 255, ((rgb >> 8) & 255) / 255, (rgb & 255) / 255, 1.0,
        )

    for label in ((feedback.badge,) if badge else feedback.zones):
        active = label is feedback.active
        x, y, w, h = label.bounds
        if badge:
            x = y = 0
        path = NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(
            _ns_rect((x + 1, y + 1, w - 2, h - 2)), 6, 6,
        )
        color(0x142943 if badge else 0x075FC6 if active else 0xEEF6FF).setFill()
        path.fill()
        color(0xFFFFFF if badge or active else 0x2471C9).setStroke()
        path.setLineWidth_(2 if active else 1)
        path.stroke()
        attributes = {
            NSFontAttributeName: NSFont.boldSystemFontOfSize_(12),
            NSForegroundColorAttributeName: color(0xFFFFFF if badge or active else 0x123D73),
        }
        text = NSString.stringWithString_(label.text)
        width, height = text.sizeWithAttributes_(attributes)
        text.drawInRect_withAttributes_(
            _ns_rect((x + max(3, (w - width) / 2), y + (h - height) / 2, w - 6, height)), attributes,
        )


class _MagicTabsDragBadge(NSView):
    def isFlipped(self):
        return True

    def drawRect_(self, dirty):
        _draw_guides(self.feedback, badge=True)


class _DropMarker(NSView):
    badge = None

    @python_method
    def show_badge(self, feedback: DragFeedback | None) -> None:
        if feedback is None:
            if self.badge is not None:
                self.badge.orderOut_(None)
                self.badge.close()
                self.badge = None
            return
        local = self.convertRect_toView_(_ns_rect(feedback.badge.bounds), None)
        frame = self.window().convertRectToScreen_(local)
        if self.badge is None:
            panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
                frame, NSWindowStyleMaskNonactivatingPanel, NSBackingStoreBuffered, False,
            )
            panel.setReleasedWhenClosed_(False)
            panel.setIgnoresMouseEvents_(True)
            panel.setLevel_(NSFloatingWindowLevel)
            panel.setCollectionBehavior_(NSWindowCollectionBehaviorFullScreenAuxiliary)
            panel.setOpaque_(False)
            panel.setBackgroundColor_(NSColor.clearColor())
            panel.setContentView_(_MagicTabsDragBadge.alloc().initWithFrame_(panel.contentView().bounds()))
            self.badge = panel
        view = self.badge.contentView()
        view.feedback = feedback
        view.setNeedsDisplay_(True)
        self.badge.setFrame_display_(frame, True)
        if not self.badge.isVisible():
            self.badge.orderFront_(None)

    def isFlipped(self):
        return True

    def hitTest_(self, _point):
        return None

    @python_method
    def strokes(self, cue: DropCue):
        if cue.incoming is not None:
            if cue.edge is None:
                x, y, width, height = _incoming_bounds(cue)
                stroke = 2
                if min(width, height) <= 2 * stroke:
                    return (_ns_rect((x, y, width, height)),)
                return tuple(_ns_rect(rectangle) for rectangle in (
                    (x, y, width, stroke), (x, y + height - stroke, width, stroke),
                    (x, y + stroke, stroke, height - 2 * stroke),
                    (x + width - stroke, y + stroke, stroke, height - 2 * stroke),
                ))
            return tuple(_ns_rect(stroke) for stroke in cue_strokes(cue))
        strip = cue.pane.strip
        assert strip is not None
        slot = (cue.pane.tabs[-1] if cue.before is None
                else next(tab for tab in cue.pane.tabs if tab.tab_id == cue.before))
        x, _, width, _ = slot.bounds
        if cue.pane.right_to_left != (cue.before is None):
            x += width
        _, y, _, height = strip
        line = NSIntersectionRect(_ns_rect((x - 1, y, 3, height)), _ns_rect(strip))
        line = NSIntersectionRect(line, self.bounds())
        return () if NSIsEmptyRect(line) else (line,)

    @python_method
    def exposed(self, cue: DropCue, returning_window=None) -> bool:
        window = self.window()
        if window is None or not window.isVisible() or self.isHiddenOrHasHiddenAncestor():
            return False
        strokes = self.strokes(cue)
        if not strokes or not all(NSContainsRect(self.bounds(), stroke) and NSContainsRect(self.visibleRect(), stroke)
                                  for stroke in strokes):
            return False
        content = window.contentView()
        view = self
        while view is not content:
            parent = view.superview()
            if parent is None:
                return False
            footprints = tuple(self.convertRect_toView_(stroke, parent) for stroke in strokes)
            siblings = tuple(parent.subviews())
            if any(_view_covers(above, parent, footprints) for above in siblings[siblings.index(view) + 1:]):
                return False
            view = parent
        screen_strokes = tuple(window.convertRectToScreen_(self.convertRect_toView_(stroke, None)) for stroke in strokes)
        for foreground in NSApplication.sharedApplication().orderedWindows():
            if foreground is self.badge or foreground is returning_window:
                continue
            if foreground is window:
                return True
            if (foreground.isVisible() and foreground.alphaValue()
                    and any(NSIntersectsRect(foreground.frame(), stroke) for stroke in screen_strokes)):
                return False
        return False

    def drawRect_(self, dirty):
        cue = self.cue
        if cue is None:
            if self.feedback is not None:
                _draw_guides(self.feedback)
            return
        color = NSColor.controlAccentColor()
        if cue.incoming is not None:
            color.colorWithAlphaComponent_(0.18).setFill()
            NSRectFill(_ns_rect(_incoming_bounds(cue)))
        color.setFill()
        strokes = self.strokes(cue)
        for stroke in strokes:
            NSRectFill(stroke)
        if self.feedback is not None:
            _draw_guides(self.feedback)
        if all(NSContainsRect(dirty, stroke) for stroke in strokes):
            self.painted = cue if self.exposed(cue) else None


class _ChoiceTarget(NSObject):
    def choose_(self, sender):
        item = sender.selectedItem()
        if item is not None and item.tag() > 0:
            self.activate(TabId(item.tag()))

    def menu_willHighlightItem_(self, _menu, item):
        self.peek(TabId(item.tag()) if item is not None and item.tag() > 0 else None)

    def menuDidClose_(self, _menu):
        self.peek(None)


class AppKitDocking:
    # A monitor can consume a press before the other mounted workbenches see it.
    _latest_press = object()

    def __init__(self, workbench: Workbench, boundary: MainThreadBoundary) -> None:
        self.workbench = workbench
        self._tab_colors: dict[str, str] | None = None
        self._scale = 1.0
        self._tab_font = None
        self._splitters = Splitters(workbench)
        self._handles: list[_MagicTabsSplitter] = []
        self.boundary = boundary
        self._root: NSStackView | None = None
        self._marker: _DropMarker | None = None
        self._hovered: PaneHit | None = None
        self._monitor = None
        self._scroll_region: str | None = None
        self._scroll_total = 0.0
        self._scroll_time = 0.0
        self._observers: list[object] = []
        self._panes: dict[str, NSView] = {}
        self._tracks = {}
        self._refocus = None
        self._faces: dict[str, NSView] = {}
        self._strip_widths: dict[str, float] = {}
        self._strips: dict[str, tuple[NSSegmentedControl, tuple[TabId, ...], Callable[[TabId], None]]] = {}
        self._pages: dict[str, dict[TabId, NSView]] = {}
        self._choosers: dict[str, tuple[NSView, NSPopUpButton, _ChoiceTarget]] = {}
        self._scheduled = False
        self._press: tuple[DockDrag, NSView, tuple[float, float], object] | None = None
        self._floating_headers: dict[NSView, Floating] = {}
        self._restore_drag_window: Callable[[], None] | None = None
        self._closing = False
        self._pending_release: object | None = None
        self._dragging = False

    def set_tab_scale(self, zoom: float, font_scale: float) -> None:
        self._scale = max(0.7, zoom * font_scale)
        self._tab_font = NSFont.systemFontOfSize_(max(7, 13 * zoom * font_scale))
        for region in self._strips:
            self._scale_strip(region)
        for _, button, target in self._choosers.values():
            self._scale_chooser(button, target)
        self._schedule()

    def _segment_width(self, strip, index):
        title = NSString.stringWithString_(strip.labelForSegment_(index) or "")
        font = self._tab_font or NSFont.systemFontOfSize_(13)
        inset = 48 if self.workbench.closable_tabs else 28
        return round(title.sizeWithAttributes_({NSFontAttributeName: font}).width + inset * self._scale)

    def _scale_strip(self, region):
        strip = self._strips[region][0]
        face = self._faces[region]
        face.scale = self._scale
        strip.setFont_(self._tab_font)
        if not hasattr(face, "strip_height"):
            face.strip_height = strip.heightAnchor().constraintEqualToConstant_(24)
            face.strip_height.setActive_(True)
        face.strip_height.setConstant_(round(24 * self._scale))
        self._strip_widths[region] = 8 + sum(
            self._segment_width(strip, i) + 3 for i in range(strip.segmentCount())
        )
        strip.invalidateIntrinsicContentSize()
        face.setNeedsDisplay_(True)

    def _scale_chooser(self, button, target):
        if self._tab_font is not None:
            button.setFont_(self._tab_font)
            button.menu().setFont_(self._tab_font)
        target.chooser_height.setConstant_(round(24 * self._scale))

    def set_tab_colors(self, colors: dict[str, str]) -> None:
        """Apply a palette to current and future tab strips on this workbench."""
        self._tab_colors = dict(colors)
        for face in self._faces.values():
            set_strip_colors(face, self._tab_colors)

    def mount(self, root: NSStackView) -> None:
        self._root = root
        root._pyrolyze_manual_layout = True
        marker = _DropMarker.alloc().initWithFrame_(root.bounds())
        marker.cue = marker.painted = marker.feedback = None
        marker.setIdentifier_("magic-tabs-drop-marker")
        root.addSubview_(marker)
        self._marker = marker
        owner = ref(self)

        def monitor(event):
            docking = owner()
            if docking is not None:
                try:
                    if docking._handle(event):
                        return None
                except Exception as error:
                    docking.cancel()
                    docking.boundary._report(error)
            return event

        self._monitor = NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
            NSEventMaskLeftMouseDown | NSEventMaskLeftMouseDragged | NSEventMaskLeftMouseUp
            | NSEventMaskKeyDown | NSEventMaskScrollWheel,
            monitor,
        )
        center = NSNotificationCenter.defaultCenter()
        root.setPostsFrameChangedNotifications_(True)

        def resized(_notification) -> None:
            self.cancel()
            self._schedule()

        def key_changed(notification) -> None:
            source = self._press[1] if self._press else self._root
            if source is not None and notification.object() is source.window():
                self.cancel()

        self._observers = [
            center.addObserverForName_object_queue_usingBlock_(NSViewFrameDidChangeNotification, root, None, resized),
            center.addObserverForName_object_queue_usingBlock_(NSWindowDidResignKeyNotification, None, None, key_changed),
        ]
        self._schedule()

    def unmount(self, root: NSStackView) -> None:
        if self._root is root:
            root._pyrolyze_manual_layout = False
            self.cancel()
            self._tracks.clear()
            self._floating_headers.clear()
            self._refocus = None
            if self._monitor is not None:
                NSEvent.removeMonitor_(self._monitor)
                self._monitor = None
            center = NSNotificationCenter.defaultCenter()
            for observer in self._observers:
                center.removeObserver_(observer)
            self._observers.clear()
            if self._marker is not None:
                self._marker.removeFromSuperview()
                self._marker = None
            for handle in self._handles:
                handle.removeFromSuperview()
            self._handles.clear()
            self._root = None

    def pane_mounted(self, region: str, view: NSView) -> None:
        if region in self._panes:
            self.cancel()
        self._panes[region] = view
        self._schedule()

    def pane_unmounted(self, region: str, view: NSView) -> None:
        if self._panes.get(region) is view:
            self.cancel()
            del self._panes[region]
            parent = view.superview()
            if isinstance(parent, NSStackView) and view not in parent.arrangedSubviews():
                view.removeFromSuperview()

    def strip_mounted(self, region: str, strip: NSSegmentedControl, tabs: tuple[TabId, ...],
                      activate: Callable[[TabId], None]) -> None:
        if region in self._strips:
            self._remember_focus(region, self._strips[region][0])
            self.cancel()
        strip.setSegmentDistribution_(NSSegmentDistributionFillProportionally)
        self._strip_widths[region] = strip.intrinsicContentSize().width
        if self.workbench.closable_tabs:
            self._strip_widths[region] += len(tabs) * 28
        self._strips[region] = strip, tabs, activate
        self._faces[region] = mount_face(strip, tabs, self._tracks.setdefault(region, Tracks()))
        self._faces[region].closable = self.workbench.closable_tabs
        if self._tab_font is not None:
            self._scale_strip(region)
        if self._tab_colors is not None:
            set_strip_colors(self._faces[region], self._tab_colors)
        self._schedule()
        current = self._region(region)
        if current is not None:
            self.update_chooser(current)

    def _remember_focus(self, region, strip):
        # The keyed segmented control is replaced when its tab IDs change.
        window = strip.window()
        if window and window.firstResponder() == strip:
            self._refocus = region

    def strip_unmounted(self, region: str, strip: NSSegmentedControl) -> None:
        binding = self._strips.get(region)
        if binding is not None and binding[0] is strip:
            self.cancel()
            self._remember_focus(region, strip)
            del self._strips[region]
            del self._strip_widths[region]
            face = self._faces.pop(region)
            if hasattr(face, "strip_height"):
                face.strip_height.setActive_(False)
            face.removeFromSuperview()

    def page_mounted(self, region: str, tab_id: TabId, page: NSView) -> None:
        self._pages.setdefault(region, {})[tab_id] = page

    def page_unmounted(self, region: str, tab_id: TabId, page: NSView) -> None:
        pages = self._pages.get(region)
        if pages is not None and pages.get(tab_id) is page:
            del pages[tab_id]
            if not pages:
                del self._pages[region]

    def chooser_mounted(self, region: str, view: NSView) -> None:
        button = NSPopUpButton.alloc().initWithFrame_pullsDown_(view.bounds(), True)
        button.setIdentifier_("magic-tabs-chooser")
        button.setAccessibilityLabel_("Choose a tab")
        button.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
        target = _ChoiceTarget.alloc().init()
        target.activate = partial(self._choose, region)
        target.peek = partial(self._peek, region)
        button.setTarget_(target)
        button.setAction_("choose:")
        button.menu().setDelegate_(target)
        self._choosers[region] = view, button, target
        target.chooser_height = view.heightAnchor().constraintEqualToConstant_(24)
        target.chooser_height.setActive_(True)
        self._scale_chooser(button, target)
        view.addSubview_(button)
        current = self._region(region)
        if current is not None:
            self.update_chooser(current)

    def chooser_unmounted(self, region: str, view: NSView) -> None:
        record = self._choosers.get(region)
        if record is not None and record[0] is view:
            _, button, target = self._choosers.pop(region)
            target.chooser_height.setActive_(False)
            button.menu().setDelegate_(None)
            button.setTarget_(None)
            button.setAction_(None)
            button.removeFromSuperview()

    def update_chooser(self, region: Region) -> None:
        labels = tab_choice_labels(region.tabs)
        binding = self._strips.get(region.id)
        if binding is not None and binding[1] == tuple(tab.id for tab in region.tabs):
            for index, label in enumerate(labels):
                binding[0].setToolTip_forSegment_(label, index)
        chooser = self._choosers.get(region.id)
        if chooser is not None:
            button = chooser[1]
            button.removeAllItems()
            selected = next((tab.title for tab in region.tabs if tab.id == region.selected), "")
            # Keep the current title readable even if the native segments compress.
            button.addItemWithTitle_(f"Tabs ({len(labels)})  ·  {selected}")
            button.setToolTip_(f"Choose a tab · {selected}")
            for tab, label in zip(region.tabs, labels, strict=True):
                button.addItemWithTitle_(label)
                item = button.lastItem()
                item.setTag_(tab.id)
                item.setState_(int(tab.id == region.selected))
                item.setToolTip_(label)

    def _region(self, region_id: str) -> Region | None:
        return next((region for region in self.workbench.presentation.regions if region.id == region_id), None)

    def _peek(self, region_id: str, tab_id: TabId | None) -> None:
        region = self._region(region_id)
        if region is not None:
            selected = tab_id if tab_id is not None else region.selected
            for shown, page in self._pages.get(region_id, {}).items():
                page.setHidden_(shown != selected)

    def _choose(self, region: str, tab_id: TabId) -> None:
        binding = self._strips.get(region)
        if binding is not None:
            binding[2](tab_id)

    def project(self, arrangement: Arrangement) -> None:
        if self._press is not None and self._press[0].arrangement is not arrangement:
            self.cancel()
        self._schedule()

    def _schedule(self) -> None:
        if self._root is not None and not self._scheduled:
            self._scheduled = True
            self.boundary.submit(self._layout)

    def _layout(self) -> None:
        self._scheduled = False
        root = self._root
        if root is None or root.window() is None:
            return
        # A Retina stack can end on a half point. Rounding up would put the
        # bottom drop outline outside the marker, invalidating its release.
        native_width, native_height = root.bounds().size
        width, height = int(native_width), int(native_height)
        self.workbench.report_extent(width, height)
        bounds = self._splitters.layout((0, 0, width, height))
        arranged = tuple(root.arrangedSubviews())
        marker = self._marker
        for region, pane in self._panes.items():
            if region in bounds and pane.superview() is root:
                if pane in arranged:
                    root.removeArrangedSubview_(pane)
                siblings = tuple(root.subviews())
                if marker in siblings and siblings.index(pane) > siblings.index(marker):
                    root.addSubview_positioned_relativeTo_(pane, NSWindowBelow, marker)
                pane.setTranslatesAutoresizingMaskIntoConstraints_(True)
                x, y, w, h = bounds[region]
                if region in self._strips:
                    # Native proportional compression can shrink individual targets
                    # to a single point. Keep every segment hittable when crowded.
                    strip = self._strips[region][0]
                    self._faces[region].setNeedsDisplay_(True)
                    crowded = self._strip_widths[region] > w
                    distribution = NSSegmentDistributionFillEqually if crowded else NSSegmentDistributionFillProportionally
                    if strip.segmentDistribution() != distribution:
                        strip.setSegmentDistribution_(distribution)
                    count = strip.segmentCount()
                    if count:
                        # Reserve the native bezel and inter-segment separators.
                        share = max(1, (w - 8) // count - 3) if crowded else 0
                        for segment in range(count):
                            if not crowded and (self.workbench.closable_tabs or self._tab_font is not None):
                                share = self._segment_width(strip, segment)
                            if strip.widthForSegment_(segment) != share:
                                strip.setWidth_forSegment_(share, segment)
                pane.setFrame_(_ns_rect((x, y if root.isFlipped() else native_height - y - h, w, h)))
        if self._refocus is not None:
            binding = self._strips.get(self._refocus)
            self._refocus = None
            window = root.window()
            if binding and binding[0].window() == window and window.firstResponder() == window:
                window.makeFirstResponder_(binding[0])
        for region in self._tracks.keys() - self._strips.keys():
            del self._tracks[region]
        dividers = self._splitters.handles
        while len(self._handles) > len(dividers):
            self._handles.pop().removeFromSuperview()
        for index, divider in enumerate(dividers):
            if index == len(self._handles):
                handle = _MagicTabsSplitter.alloc().initWithFrame_(((0, 0), (0, 0)))
                handle.setIdentifier_("magic-tabs-splitter")
                handle.setAccessibilityLabel_("Resize panes")
                root.addSubview_positioned_relativeTo_(handle, NSWindowBelow, marker)
                self._handles.append(handle)
            handle = self._handles[index]
            x, y, w, h = divider.bounds
            handle.vertical = divider.vertical
            handle.setFrame_(_ns_rect((x, y if root.isFlipped() else native_height - y - h, w, h)))
            root.window().invalidateCursorRectsForView_(handle)
        root.layoutSubtreeIfNeeded()
        if marker is not None:
            marker.setFrame_(root.bounds())

    def _rect(self, view: NSView, local) -> HitBounds:
        root = self._root
        rect = view.convertRect_toView_(local, root)
        return self._root_rect(rect)

    def _root_rect(self, rect) -> HitBounds:
        root = self._root
        x, y = rect.origin
        width, height = rect.size
        top = y if root.isFlipped() else root.bounds().size.height - y - height
        return x, top, width, height

    def _point(self, event: NSEvent) -> tuple[float, float]:
        location = event.locationInWindow()
        window = self._root.window()
        if event.window() is not window:
            location = window.convertPointFromScreen_(event.window().convertPointToScreen_(location))
        return self._from_window(location)

    def _from_window(self, point) -> tuple[float, float]:
        root = self._root
        x, y = root.convertPoint_fromView_(point, None)
        return x, y if root.isFlipped() else root.bounds().size.height - y

    def _to_view(self, point: tuple[float, float], target: NSView | None):
        root = self._root
        x, y = point
        return root.convertPoint_toView_((x, y if root.isFlipped() else root.bounds().size.height - y), target)

    def _hit(self, point: tuple[float, float]) -> NSView | None:
        window = self._root.window() if self._root is not None else None
        if window is None or not window.isVisible():
            return None
        content = window.contentView()
        return content.hitTest_(self._to_view(point, content.superview()))

    def _measure(self, region: str, pane: NSView) -> PaneHit:
        native = self._rect(pane, pane.bounds())
        x, y, width, height = native
        bounds = round(x), round(y), round(width), round(height)
        binding = self._strips.get(region)
        if binding is None:
            return PaneHit(region, bounds, native_bounds=native)
        strip, ids, _ = binding
        face = self._faces[region]
        frames = face.frames()
        native_frames = segment_frames(strip)
        if len(frames) != len(ids):
            return PaneHit(region, bounds, native_bounds=native)
        # The public accessibility frames give the rendered segment bounds in
        # screen coordinates, including AppKit's actual insets and widths.
        slots = tuple(TabHit(tab, self._root_rect(self._root.convertRect_fromView_(
            frame, None
        ))) for tab, frame in zip(ids, frames, strict=True))
        return PaneHit(region, bounds, slots, self._rect(strip, strip.bounds()),
                       len(native_frames) > 1 and native_frames[0].origin.x > native_frames[-1].origin.x, native_bounds=native)

    def _resolve(self, drag: DockDrag, point: tuple[float, float]) -> DropCue | None:
        self._hovered = None
        hit = self._hit(point)
        if hit is None:
            return None
        for region, pane in self._panes.items():
            if hit is pane or hit.isDescendantOf_(pane):
                measured = self._measure(region, pane)
                self._hovered = measured
                binding = self._strips.get(region)
                if binding is None:
                    return drag.resolve(measured, point, strip_hit=False)
                strip = binding[0]
                strip_hit = hit is strip or hit.isDescendantOf_(strip)
                if not strip_hit and NSPointInRect(self._to_view(point, strip), strip.bounds()):
                    return None
                face = self._faces[region]
                if strip_hit and face.tracks.moves:
                    for index in reversed(face.order(face.frames())):
                        if index < len(measured.tabs) and contains(measured.tabs[index].bounds, point):
                            break
                    else:
                        return None
                    ids = binding[1]
                    slots = (measured.tabs[index],)
                    if index + 1 < len(ids):
                        x, y, width, height = slots[0].bounds
                        edge = x - width if measured.right_to_left else x + width
                        slots += (TabHit(ids[index + 1], (edge, y, width, height)),)
                    measured = PaneHit(region, measured.bounds, slots, measured.strip, measured.right_to_left,
                                       native_bounds=measured.native_bounds, attached_ids=ids)
                    self._hovered = measured
                return drag.resolve(measured, point, strip_hit=strip_hit)
        return None

    def _scroll(self, event: NSEvent) -> bool:
        hit = self._hit(self._point(event))
        if hit is None or self._press is not None or self._splitters.active:
            return False
        for region, (strip, ids, activate) in self._strips.items():
            if hit is not strip and not hit.isDescendantOf_(strip):
                continue
            if len(ids) < 2 or not strip.isEnabled():
                return False
            # Avoid coasting past the selected tab after the fingers lift.
            if event.momentumPhase():
                return True
            dx, dy = event.scrollingDeltaX(), event.scrollingDeltaY()
            delta = dx if abs(dx) > abs(dy) else dy
            if not delta:
                return True
            if event.hasPreciseScrollingDeltas():
                now = event.timestamp()
                if (event.phase() == NSEventPhaseBegan or region != self._scroll_region
                        or now - self._scroll_time > 0.25 or delta * self._scroll_total < 0):
                    self._scroll_total = 0.0
                self._scroll_region, self._scroll_time = region, now
                self._scroll_total += delta
                if abs(self._scroll_total) < 32:
                    return True
            self._scroll_total = 0.0
            direction = -1 if delta > 0 else 1
            index = strip.selectedSegment() + direction
            while 0 <= index < len(ids):
                if strip.isEnabledForSegment_(index):
                    # Mirror a native click before queuing the ID so consecutive
                    # wheel ticks can advance even within one dispatch cycle.
                    strip.setSelectedSegment_(index)
                    activate(ids[index])
                    break
                index += direction
            return True
        return False

    def bind_floating(self, header: NSView, host: Floating) -> None:
        self._floating_headers[header] = host

    def _focused_region(self, window):
        focused = window.firstResponder()
        # AppKit's shared field editor may live outside the edited view.
        if getattr(focused, "isFieldEditor", lambda: False)():
            focused = focused.delegate()
        if isinstance(focused, NSView):
            return next((key for key, pane in self._panes.items() if focused.isDescendantOf_(pane)), None)
        return None

    def _navigate(self, event: NSEvent) -> bool:
        flags = event.modifierFlags() & (
            NSEventModifierFlagCommand | NSEventModifierFlagControl |
            NSEventModifierFlagOption | NSEventModifierFlagShift
        )
        code = event.keyCode()
        cycle = code == 48 and flags in (
            NSEventModifierFlagControl, NSEventModifierFlagControl | NSEventModifierFlagShift
        )
        if not cycle and (code not in (123, 124) or flags):
            return False
        window = event.window()
        focused = window.firstResponder()
        target = (self._focused_region(window) or self.workbench.tab_cycle_region()) if cycle else None
        for region, (strip, ids, activate) in self._strips.items():
            if len(ids) < 2:
                continue
            if cycle:
                if region != target:
                    continue
                direction = -1 if flags & NSEventModifierFlagShift else 1
            else:
                if focused is not strip:
                    continue
                direction = 1 if code == 124 else -1
                if strip.userInterfaceLayoutDirection() == NSUserInterfaceLayoutDirectionRightToLeft:
                    direction = -direction
            for offset in range(1, len(ids)):
                index = (strip.selectedSegment() + offset * direction) % len(ids)
                if strip.isEnabledForSegment_(index):
                    if cycle and not window.makeFirstResponder_(strip):
                        return False
                    strip.setSelectedSegment_(index)
                    activate(ids[index])
                    break
            return True
        return False

    def unbind_floating(self, header: NSView) -> None:
        if self._press is not None and self._press[1] is header:
            self.cancel()
        self._floating_headers.pop(header, None)

    def _handle(self, event: NSEvent) -> bool:
        root = self._root
        if root is None or root.window() is None:
            return False
        kind = event.type()
        if (kind == NSEventTypeKeyDown and self.workbench.closable_tabs and event.window() is not None
                and event.modifierFlags() & (NSEventModifierFlagCommand | NSEventModifierFlagControl |
                                             NSEventModifierFlagShift | NSEventModifierFlagOption) == NSEventModifierFlagCommand
                and (event.charactersIgnoringModifiers() or "").lower() == "w"):
            if event.window() is root.window():
                self.cancel()
                self.workbench.close_selected(self._focused_region(root.window()))
                return True
            for header, floating in self._floating_headers.items():
                if event.window() is header.window():
                    self.cancel()
                    self.workbench.request_window_close(floating)
                    return True
        if kind == NSEventTypeLeftMouseDown:
            AppKitDocking._latest_press = object()
            self.cancel()
            if event.window() is not None and event.window() is not root.window():
                for header, host in self._floating_headers.items():
                    if header.window() is not event.window() or host not in self.workbench.presentation.floating:
                        continue
                    local = header.convertPoint_fromView_(event.locationInWindow(), None)
                    if NSPointInRect(local, header.bounds()):
                        for face in self._faces.values():
                            face.paused = True
                        drag = DockDrag(self.workbench, host, host.tab.id)
                        self._press = drag, header, self._point(event), AppKitDocking._latest_press
                        return True
        source = self._press[1] if self._press else root
        if event.window() is None or event.window() is not source.window():
            return False
        if kind == NSEventTypeScrollWheel:
            return event.window() is root.window() and self._scroll(event)
        if kind == NSEventTypeKeyDown:
            if (self._press is not None or self._pending_release is not None or self._splitters.active) and event.charactersIgnoringModifiers() == "\x1b":
                self.cancel()
                return True
            return self._press is None and self._navigate(event)
        point = self._point(event)
        if kind == NSEventTypeLeftMouseDown:
            front = self._hit(point)
            if front in self._handles:
                self._splitters.begin(self._handles.index(front), point)
                return True
            for region, (strip, _, _) in self._strips.items():
                if front is None or (front is not strip and not front.isDescendantOf_(strip)):
                    continue
                hit = self._measure(region, self._panes[region])
                face = self._faces[region]
                for index in reversed(face.order(face.frames())):
                    if index >= len(hit.tabs):
                        continue
                    slot = hit.tabs[index]
                    if contains(slot.bounds, point) and strip.isEnabledForSegment_(index):
                        for active in self._faces.values():
                            active.paused = True
                        self._closing = self.workbench.closable_tabs and on_close(slot.bounds, point, self._scale)
                        self._press = DockDrag(self.workbench, region, slot.tab_id), strip, point, AppKitDocking._latest_press
                        root.window().makeFirstResponder_(strip)
                        return True
                # A gap between animated slots must not activate the destination underneath.
                if face.tracks.moves:
                    return True
            return False
        if self._splitters.active and kind in (NSEventTypeLeftMouseDragged, NSEventTypeLeftMouseUp):
            self._splitters.move(point)
            if kind == NSEventTypeLeftMouseUp:
                self._splitters.release()
            self._layout()
            return True
        if self._press is None:
            return False
        drag, strip, start, press = self._press
        if press is not AppKitDocking._latest_press:
            self.cancel()
            return False
        if self._closing and isinstance(drag.source, str):
            if kind == NSEventTypeLeftMouseUp:
                pane = self._panes.get(drag.source)
                front = self._hit(point)
                matched = (pane is not None and front is not None
                           and (front is strip or front.isDescendantOf_(strip))
                           and self.workbench.presentation is drag.arrangement
                           and any(slot.tab_id == drag.tab_id and on_close(slot.bounds, point, self._scale)
                                   for slot in self._measure(drag.source, pane).tabs))
                self.cancel()
                if matched:
                    self.workbench.close(drag.tab_id)
            return True
        if kind == NSEventTypeLeftMouseDragged:
            if self._dragging or abs(start[0] - point[0]) + abs(start[1] - point[1]) >= 6:
                if not self._dragging and isinstance(drag.source, Floating):
                    # Expose the whole destination while keeping the original
                    # window as the owner of the mouse and Escape key events.
                    floating = strip.window()
                    self._restore_drag_window = partial(floating.setAlphaValue_, floating.alphaValue())
                    floating.setAlphaValue_(0.0)
                self._dragging = True
                cue = self._resolve(drag, point)
                window = root.window()
                pointer = event.window().convertPointToScreen_(event.locationInWindow())
                screen = next((s for s in NSScreen.screens() if NSPointInRect(pointer, s.frame())), None)
                if screen is None:
                    viewport = (round(point[0]) - 512, round(point[1]) - 512, 1024, 1024)
                else:
                    rect = root.convertRect_fromView_(window.convertRectFromScreen_(screen.visibleFrame()), None)
                    viewport = tuple(map(round, self._root_rect(rect)))
                self._show(cue, drag.feedback(self._hovered, point, viewport, cue))
            return True
        if kind == NSEventTypeLeftMouseUp:
            if self._dragging:
                painted = self._marker.painted
                current = self._resolve(drag, point)
                exposed = painted is not None and self._marker.exposed(painted)
                self.cancel()
                if painted is not None and painted == current and exposed:
                    self._queue_release(drag, painted, point, press, strip)
            else:
                self.cancel()
                if isinstance(drag.source, Floating):
                    return True
                pane = self._panes.get(drag.source)
                binding = self._strips.get(drag.source)
                front = self._hit(point)
                if (pane is not None and binding is not None and binding[0] is strip
                        and front is not None and (front is strip or front.isDescendantOf_(strip))):
                    hit = self._measure(drag.source, pane)
                    if any(slot.tab_id == drag.tab_id and contains(slot.bounds, point) for slot in hit.tabs):
                        binding[2](drag.tab_id)
            return True
        return False

    def _queue_release(self, drag: DockDrag, painted: DropCue, point: tuple[float, float], press: object,
                       header: NSView) -> None:
        owner = ref(self)
        root = self._root
        window = root.window()
        screen = window.convertPointToScreen_(self._to_view(point, None))
        pane = self._panes.get(painted.pane.region)
        source_window = header.window()
        source = self._strips.get(drag.source) if isinstance(drag.source, str) else None
        target = self._strips.get(painted.pane.region) if painted.incoming is None else None
        marker = self._marker
        authorization = object()
        self._pending_release = authorization
        # Keep the painted insertion boundary fixed through deferred validation.
        for face in self._faces.values():
            face.paused = True

        def commit() -> None:
            docking = owner()
            if docking is None or docking._pending_release is not authorization:
                return
            docking._pending_release = None
            for face in docking._faces.values():
                face.paused = False
            if (press is AppKitDocking._latest_press
                    and docking._root is root and root.window() is window and docking._marker is marker
                    and source_window is not None and header.window() is source_window
                    and (docking._floating_headers.get(header) is drag.source if isinstance(drag.source, Floating)
                         else source is not None and source_window is window and docking._strips.get(drag.source) is source)
                    and docking._panes.get(painted.pane.region) is pane
                    and (target is None or (target[0].window() is window
                                            and docking._strips.get(painted.pane.region) is target))
                    and marker.exposed(painted, source_window if isinstance(drag.source, Floating) else None)):
                local = docking._from_window(window.convertPointFromScreen_(screen))
                drag.release(painted, docking._resolve(drag, local))

        def deliver() -> None:
            docking = owner()
            if docking is not None and docking._root is not None:
                boundary = docking.boundary
                boundary._submit(commit, post=False)
                boundary._drain()

        self.boundary._post(deliver)

    def cancel(self) -> None:
        if self._restore_drag_window is not None:
            restore, self._restore_drag_window = self._restore_drag_window, None
            restore()
        for face in self._faces.values():
            face.paused = False
        if self._splitters.active:
            self._splitters.cancel()
            self._schedule()
        self._press = None
        self._closing = False
        self._pending_release = None
        self._dragging = False
        self._hovered = None
        self._show(None)

    def _show(self, cue: DropCue | None, feedback: DragFeedback | None = None) -> None:
        marker = self._marker
        if marker is None or (marker.cue == cue and marker.feedback == feedback):
            return
        if marker.cue != cue:
            marker.cue, marker.painted = cue, None
        marker.feedback = feedback
        marker.show_badge(feedback)
        marker.setNeedsDisplay_(True)
