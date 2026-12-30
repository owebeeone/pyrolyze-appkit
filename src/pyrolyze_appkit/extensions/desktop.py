# fmt: off
#@pyrolyze
# fmt: on
from dataclasses import dataclass, replace
from functools import partial
from io import BytesIO
from time import monotonic

import AppKit as A
import Quartz  # noqa: F401 - registers CGColorRef conversions for CALayer
from pyrolyze.api import use_grip
from pyrolyze.api import (
    advertise_mount,
    keyed,
    mount,
    mount_key,
    pyrolyze,
    slotted,
    use_effect,
    use_memo,
)
from pyrolyze.magic_tabs import FloatingOutlet
from pyrolyze.motion import Motion
from pyrolyze.windows import Window, child_windows
from pyrolyze_appkit.extensions._tab_docking import AppKitDocking
from pyrolyze_appkit.extensions.magic_tabs import _TabContents, _host_boundary, _Pane
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK
from pyrolyze_appkit.native_host import mount_root as mount_root

from ._desktop_native import (
    PyrolyzeDesktopAction,
    PyrolyzeDesktopSlider,
    PyrolyzeDesktopBody,
    PyrolyzeDesktopGrip,
)
from pyrolyze.desktop import PanelSurface

display_name = "AppKit"


def focus_tab(docking, tab_id, region, caption):
    """Bring the existing window forward and retain its current editor."""
    if caption is not None:
        window = caption.window()
        page = window.contentView()
    else:
        page = docking._pages.get(region, {}).get(tab_id)
        if page is None or page.isHiddenOrHasHiddenAncestor() or not page.window():
            return False
        window = page.window()
    if window.isMiniaturized():
        window.deminiaturize_(None)
    window.makeKeyAndOrderFront_(None)
    current = window.firstResponder()
    if isinstance(current, A.NSTextView) and current.isFieldEditor():
        current = current.delegate()
    if (isinstance(current, A.NSView) and current.isDescendantOf_(page)
            and (caption is None or not current.isDescendantOf_(caption.widget))):
        return True

    def focus_content(view):
        if view.isHidden() or (caption is not None and view == caption.widget):
            return False
        if view.acceptsFirstResponder() and window.makeFirstResponder_(view):
            return True
        return any(focus_content(child) for child in view.subviews())

    focus_content(page)
    return True


def reduced_motion() -> bool:
    return bool(A.NSWorkspace.sharedWorkspace().accessibilityDisplayShouldReduceMotion())


def column(v):
    v.setAlignment_(A.NSLayoutAttributeLeading)
    v.setHuggingPriority_forOrientation_(490, 0)
    v.setContentHuggingPriority_forOrientation_(1, 0)
    v.setDistribution_(A.NSStackViewDistributionFill)


def row(v):
    v.setAlignment_(A.NSLayoutAttributeTop)
    v.setHuggingPriority_forOrientation_(490, 1)
    v.setContentHuggingPriority_forOrientation_(1, 0)
    v.setDistribution_(A.NSStackViewDistributionFill)


@pyrolyze
def panel(owner):
    AK.view(on_mount=owner.attach, on_unmount=owner.detach)


class WallpaperLayer:
    def __init__(self, widget):
        self.widget = widget
        self.view = None

    def bounds(self):
        w = self.widget
        if not w.window() or A.NSIsEmptyRect(w.bounds()):
            return None
        content = w.window().contentView()
        width, height = content.bounds().size
        rect = w.convertRect_toView_(w.bounds(), content)
        x = round(rect.origin.x)
        y = round(rect.origin.y if content.isFlipped() else height - A.NSMaxY(rect))
        return (round(width), round(height)), (
            x,
            y,
            x + round(rect.size.width),
            y + round(rect.size.height),
        )

    def draw(self, part):
        if self.view is None:
            self.view = A.NSImageView.alloc().init()
            self.view.setImageScaling_(A.NSImageScaleAxesIndependently)
            self.widget.addSubview_positioned_relativeTo_(
                self.view, A.NSWindowBelow, None
            )
        self.view.setFrame_(self.widget.bounds())
        self.view.setImage_(image(part))

    def clear(self):
        if self.view is not None:
            self.view.removeFromSuperview()
            self.view = None


class Docking(AppKitDocking):
    def pane_mounted(self, region, view):
        super().pane_mounted(region, view)
        view.setAlignment_(A.NSLayoutAttributeLeading)
        self.workbench.host.backdrop.attach(view, WallpaperLayer(view), region)

    def pane_unmounted(self, region, view):
        self.workbench.host.backdrop.detach(view)
        super().pane_unmounted(region, view)

    def _handle(self, event):
        if (
            event.type() == A.NSEventTypeLeftMouseUp
            and self._press
            and self._dragging
            and self._root
        ):
            drag, strip, _, token = self._press
            win = self._root.window()
            if win and event.window() is win and strip.window() is win:
                point = win.convertPointToScreen_(event.locationInWindow())
                if not A.NSPointInRect(point, win.frame()):
                    self.cancel()
                    if (
                        token is AppKitDocking._latest_press
                        and drag.arrangement is self.workbench.presentation
                    ):
                        self.workbench.host.tear_out(drag.tab_id, point)
                    return True
        return super()._handle(event)


@pyrolyze
def DockedTabs(board, state):
    boundary = slotted(_host_boundary)
    docking = use_memo(lambda: Docking(board, boundary), deps=(board, boundary))
    use_effect(lambda: board.host.bind_tabs(docking), deps=(docking,))
    use_effect(lambda: docking.project(state), deps=(docking, state))
    with AK.row(
        spacing=8, motion=Motion.OFF, on_mount=docking.mount, on_unmount=docking.unmount
    ):
        for region in keyed(state.regions, key=lambda r: r.id):
            with mount(AK.mounts.views()):
                with _Pane(board, region, boundary, docking):
                    for tab in keyed(region.tabs, key=lambda t: t.id):
                        advertise_mount(
                            tab.mount_name,
                            target=mount_key(tab.mount_name),
                            expose=True,
                        )


@pyrolyze
def _FloatingPage(board, child):
    state = use_grip(board._presentation_ref())
    with Window(state.current_tab(child).title, on_close_requested=partial(board.request_window_close, child)):
        with AK.column(spacing=0, motion=Motion.OFF):
            AK.view(on_mount=partial(board.host.attach_caption, child), on_unmount=board.host.detach_caption)
            with mount(AK.mounts.views(stretch=1)):
                with _TabContents(board, child.tab, True):
                    advertise_mount(child.tab.mount_name, target=mount_key(child.tab.mount_name), expose=True)


@pyrolyze
def surface(board, state):
    host = board.host
    with Window(
        host.title,
        width=1160,
        height=790,
        center=True,
        on_close_requested=host.request_close,
    ):
        with AK.row(spacing=6, motion=Motion.OFF, on_mount=row):
            with AK.column(spacing=6, motion=Motion.OFF, on_mount=column):
                AK.view(on_mount=host.bar.attach, on_unmount=host.bar.detach)
                with mount(AK.mounts.views(stretch=1)):
                    AK.view(
                        on_mount=host.sidebar.attach, on_unmount=host.sidebar.detach
                    )
            with mount(AK.mounts.views(stretch=1)):
                with DockedTabs(board, state):
                    for region in keyed(state.regions, key=lambda r: r.id):
                        for tab in keyed(region.tabs, key=lambda t: t.id):
                            advertise_mount(
                                tab.mount_name,
                                target=mount_key(tab.mount_name),
                                expose=True,
                            )
        with mount(child_windows):
            FloatingOutlet(board)
            for child in keyed(state.floating, key=lambda f: f):
                with _FloatingPage(board, child):
                    advertise_mount(
                        child.tab.mount_name,
                        target=mount_key(child.tab.mount_name),
                        expose=True,
                    )


def color(s):
    return A.NSColor.colorWithSRGBRed_green_blue_alpha_(
        *(int(s[i : i + 2], 16) / 255 for i in (1, 3, 5)), 1
    )


def image(im):
    data = BytesIO()
    im.save(data, format="PNG")
    return A.NSImage.alloc().initWithData_(
        A.NSData.dataWithBytes_length_(data.getvalue(), data.tell())
    )


class _Header:
    def window(self):
        return self.widget.window()

    def create_header(self):
        window = self.window()
        window.setStyleMask_(
            window.styleMask() | A.NSWindowStyleMaskFullSizeContentView
        )

        window.setMinSize_((max(390, window.minSize().width), window.minSize().height))
        header = A.NSTextField.labelWithString_("")
        header.setDrawsBackground_(True)
        header.setAlignment_(A.NSTextAlignmentCenter)
        header.setWantsLayer_(True)
        header.layer().setCornerRadius_(5)
        header.layer().setMasksToBounds_(True)
        header.setFont_(A.NSFont.boldSystemFontOfSize_(13))
        header.setLineBreakMode_(A.NSLineBreakByTruncatingTail)
        self.widget.addSubview_(header)
        return header

    def remove_header(self):
        if self.shell.docking:
            self.shell.docking.unbind_floating(self.float_header)
        self.float_header.removeFromSuperview()

    def place_float(self, point):
        w = self.window()
        w.setContentSize_((640, 480))
        w.setFrameTopLeftPoint_((point.x - 320, point.y + 12))
        w.makeKeyAndOrderFront_(None)

    def apply_scheme(self, win):
        # Let the window canvas show through the native title bar while
        # AppKit supplies the matching title text and traffic lights.
        win.setTitlebarAppearsTransparent_(True)
        win.setAppearance_(
            A.NSAppearance.appearanceNamed_(
                A.NSAppearanceNameDarkAqua
                if self.t.scheme == "dark"
                else A.NSAppearanceNameAqua
            )
        )
        win.setBackgroundColor_(color(self.t.canvas))

    def layout_header(self):
        w = self.widget
        width, height = w.bounds().size
        if self.float_header is not None:
            header = self.float_header
            # Keep the traffic lights and the title available for window movement.
            header.setFrame_(
                ((width - 126, 5 if w.isFlipped() else height - 25), (116, 20))
            )
            header.setBackgroundColor_(color(self.t.accent))
            header.setTextColor_(color(self.t.on_accent))
            header.setStringValue_("⠿  Drag to dock")


@dataclass
class Caption(_Header):
    widget: object
    shell: object
    floating: object
    float_header: object = None
    last: object = None
    fixed: object = None

    def width(self):
        return self.widget.bounds().size.width

    def arrange(self):
        self.apply_scheme(self.window())
        if self.fixed is None:
            self.fixed = self.widget.heightAnchor().constraintEqualToConstant_(32)
            self.fixed.setActive_(True)
        self.fixed.setConstant_(max(32, self.header_height))
        self.widget.superview().layoutSubtreeIfNeeded()
        self.layout_header()


def popup_choices(button):
    target = button.target()
    menu = A.NSMenu.alloc().init()
    for choice in target.surface.items[target.key].menu_actions:
        entry = menu.addItemWithTitle_action_keyEquivalent_(choice.label, "choose:", "")
        entry.setTarget_(target)
        entry.setRepresentedObject_(choice.object_name)
        entry.setState_(int(choice.checked))
    menu.popUpMenuPositioningItem_atLocation_inView_(None, (0, button.bounds().size.height), button)


class Surface(_Header, PanelSurface):
    supports_slider = True

    def __init__(self, w, m):
        super().__init__(w, m)
        self.accessories = {}
        self._keys = {}
        self._unmount = {}
        self.targets = {}
        self.scroll = s = A.NSScrollView.alloc().initWithFrame_(w.bounds())
        s.setAutoresizingMask_(A.NSViewWidthSizable | A.NSViewHeightSizable)
        s.setHasVerticalScroller_(self.kind != "bar")
        s.setAutohidesScrollers_(True)
        self.body = PyrolyzeDesktopBody.alloc().initWithFrame_(w.bounds())
        s.setDocumentView_(self.body)
        w.addSubview_(s)
        if self.kind == "bar":
            self.fixed = w.heightAnchor().constraintEqualToConstant_(78)
            self.shell.backdrop.attach(w, WallpaperLayer(self.body))
        elif self.kind == "rail":
            self.fixed = w.widthAnchor().constraintEqualToConstant_(
                self.shell.menu_width()
            )
            self.handle = PyrolyzeDesktopGrip.alloc().init()
            self.handle.shell = self.shell
            self.handle.setWantsLayer_(True)
            w.addSubview_(self.handle)
        if self.kind != "page":
            self.fixed.setActive_(True)

    def viewport_height(self):
        return self.widget.bounds().size.height

    def width(self):
        return round(self.widget.bounds().size.width) - 15

    def begin(self, width):
        w = self.widget
        if self.kind == "page":
            top = max(32, self.header_height) if self.float_header is not None else 0
            width, height = w.bounds().size
            self.scroll.setFrame_(
                ((0, top if w.isFlipped() else 0), (width, max(0, height - top)))
            )
            self.layout_header()
        self.scroll.setBackgroundColor_(color(self.bg))
        win = w.window()
        if win and (self.kind == "bar" or self.floating is not None):
            self.apply_scheme(win)
        if self.kind == "bar":
            h = round(64 * self.a.zoom)
            self.fixed.setConstant_(h)
        if self.kind == "rail":
            self.fixed.setConstant_(self.shell.menu_width())
            self.handle.setFrame_(((width - 6, 0), (6, w.bounds().size.height)))
            self.handle.layer().setBackgroundColor_(color(self.t.accent).CGColor())
            self.handle.setHidden_(width < 100)

    def put(self, item, box, size):
        key = item.id
        created = key not in self.controls
        closing = getattr(item, "close_action", None)
        x, y, w, h = box
        if closing or getattr(item, "copy_text", ""):
            pad = min(48, max(1, w // 3))
            box = x, y, max(1, w - pad), h
            label = getattr(item, "close_label", "Close") if closing else getattr(item, "copy_label", "Copy")
        else:
            self._remove_accessory(key)
            label = None
        self._put(item, box, size)
        c = self.controls[key]
        self._keys[c] = key
        c.setToolTip_(getattr(item, "tooltip", "") or None)
        c.setAccessibilityLabel_(getattr(item, "accessible_name", "") or self.accessible(item))
        if label is not None:
            if key not in self.accessories:
                btn = A.NSButton.buttonWithTitle_target_action_("", self.targets[key], "accessory:")
                self.accessories[key] = btn
                self.body.addSubview_(btn)
            btn = self.accessories[key]
            btn.setFrame_(((x + w - pad, y), (pad, h)))
            btn.setTitle_("×" if closing else "Copy")
            btn.setToolTip_(label)
            btn.setAccessibilityLabel_(label)
            btn.setEnabled_(item.enabled)
        if created:
            if unmount := getattr(item, "on_unmount", None):
                self._unmount[c] = unmount
            if mount := getattr(item, "on_mount", None):
                mount(c)

    def _remove_accessory(self, key):
        button = self.accessories.pop(key, None)
        if button is not None:
            button.removeFromSuperview()

    def _detach(self, c):
        self._remove_accessory(self._keys.pop(c))
        if unmount := self._unmount.pop(c, None):
            unmount(c)

    def choose(self, key, name):
        item = self.items.get(key)
        if item and item.enabled and id(self.widget) in self.shell.views:
            for choice in getattr(item, "menu_actions", ()):
                if choice.object_name == name:
                    self.mount.invoke(replace(item, action=choice.action))
                    return

    def accessory(self, key):
        # Resolve at click time so a refresh never leaves stale callbacks.
        item = self.items.get(key)
        if not item or not item.enabled or id(self.widget) not in self.shell.views:
            return
        if action := getattr(item, "close_action", None):
            self.mount.invoke(replace(item, action=action))
        elif text := getattr(item, "copy_text", ""):
            board = A.NSPasteboard.generalPasteboard()
            board.clearContents()
            board.setString_forType_(text, A.NSPasteboardTypeString)

    def _put(self, item, box, size):
        key = item.id
        x, y, w, h = box
        if key not in self.controls:
            action = PyrolyzeDesktopAction.alloc().init()
            self.targets[key] = action
            action.surface = self
            action.key = key
            if item.kind == "slider":
                c = PyrolyzeDesktopSlider.alloc().init()
                c.setTarget_(action)
                c.setAction_("slide:")
                c.setContinuous_(True)
                c.steps = []
                for sign, delta in (("−", -1), ("+", 1)):
                    button = A.NSButton.buttonWithTitle_target_action_(sign, action, "step:")
                    button.setTag_(delta)
                    self.body.addSubview_(button)
                    c.steps.append(button)
            elif item.kind == "input":
                c = A.NSTextField.alloc().init()
                c.setDelegate_(action)
            elif item.kind in ("hint", "label", "heading", "number"):
                c = A.NSTextField.wrappingLabelWithString_("")
                if item.kind == "number":
                    c.setAlignment_(A.NSTextAlignmentRight)
            else:
                c = A.NSButton.buttonWithTitle_target_action_("", action, "fire:")
                c.setBordered_(False)
                c.setWantsLayer_(True)
                c.layer().setCornerRadius_(6)
                if item.kind in ("check", "choice", "card"):
                    c.setButtonType_(A.NSButtonTypePushOnPushOff)
            self.body.addSubview_(c)
            self.controls[key] = c
        c = self.controls[key]
        c.setFrame_(((x, y), (w, h)))
        c.setEnabled_(item.enabled)
        c.setAccessibilityLabel_(self.accessible(item))
        if item.kind == "slider":
            end = round((item.maximum - item.minimum) / item.step)
            tick = round((item.value - item.minimum) / item.step)
            c.setMaxValue_(end)
            c.setIntegerValue_(tick)
            pad = min(32, w // 3)
            c.setFrame_(((x + pad, y), (max(1, w - 2 * pad), h)))
            for button in c.steps:
                less = button.tag() < 0
                button.setFrame_(((x if less else x + w - pad, y), (pad, h)))
                button.setEnabled_(item.enabled and (tick > 0 if less else tick < end))
                button.setAccessibilityLabel_(("Decrease " if less else "Increase ") + item.label)
            return
        c.setFont_(
            A.NSFont.boldSystemFontOfSize_(size)
            if item.kind == "heading"
            else A.NSFont.systemFontOfSize_(size)
        )
        t = self.t
        if isinstance(c, A.NSButton):
            selected = item.kind in ("check", "choice", "card") and bool(item.value)
            c.setState_(int(selected))
            c.setTitle_(("✓ " if selected else "") + item.label)
            c.layer().setBorderWidth_(2 if selected else 1)
            c.layer().setBorderColor_(
                color(t.accent if selected else t.panel).CGColor()
            )
            c.layer().setBackgroundColor_(
                color(t.accent if item.kind == "primary" else self.bg).CGColor()
            )
            ink = color(t.on_accent if item.kind == "primary" else t.text)
            c.setContentTintColor_(ink)
            if item.kind == "primary":
                c.setAttributedTitle_(
                    A.NSAttributedString.alloc().initWithString_attributes_(
                        item.label,
                        {
                            A.NSForegroundColorAttributeName: ink,
                            A.NSFontAttributeName: c.font(),
                        },
                    )
                )
            if item.kind == "card" and item.image is not None:
                c.setImage_(image(item.image))
                c.setImagePosition_(A.NSImageLeft)
                c.setAlignment_(A.NSTextAlignmentLeft)
        else:
            c.setTextColor_(color(t.text))
            if item.kind == "input":
                c.setPlaceholderString_(item.label)
                if c.stringValue() != item.value:
                    c.setStringValue_(item.value)
            else:
                c.setStringValue_(item.label)

    def end(self, height):
        self.body.setFrameSize_((max(1, self.width() + 15), height))

    def remove(self, c):
        self._detach(c)
        if isinstance(c, PyrolyzeDesktopSlider):
            for button in c.steps:
                button.removeFromSuperview()
        c.removeFromSuperview()
        for key in tuple(self.targets):
            if key not in self.items:
                self.targets.pop(key)

    def close(self):
        for control in tuple(self._keys):
            self._detach(control)
        if self.float_header is not None:
            self.remove_header()
        self.shell.backdrop.detach(self.widget)
        self.targets.clear()
        self.scroll.removeFromSuperview()
        if self.kind != "page":
            self.fixed.setActive_(False)
        if self.kind == "rail":
            self.handle.removeFromSuperview()

    def focus_control(self, key):
        self.window().makeFirstResponder_(self.controls[key])

    def focus(self):
        self.widget.window().makeFirstResponder_(self.controls["menu"])

    def menu(self, items):
        menu = A.NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)
        action = PyrolyzeDesktopAction.alloc().init()
        action.surface = self
        action.choices = items
        for i, item in enumerate(items):
            entry = menu.addItemWithTitle_action_keyEquivalent_(item.label, "pick:", "")
            entry.setTarget_(action)
            entry.setTag_(i)
            entry.setEnabled_(item.enabled and bool(item.action))
        menu.popUpMenuPositioningItem_atLocation_inView_(
            None, (0, 0), self.controls["menu"]
        )


def run(root, host, seconds):
    app = A.NSApplication.sharedApplication()
    app.setActivationPolicy_(A.NSApplicationActivationPolicyRegular)

    def stop():
        app.stop_(None)
        app.postEvent_atStart_(
            A.NSEvent.otherEventWithType_location_modifierFlags_timestamp_windowNumber_context_subtype_data1_data2_(
                A.NSEventTypeApplicationDefined, (0, 0), 0, 0, 0, None, 0, 0, 0
            ),
            True,
        )

    host.set_quit(stop)
    root.show()
    app.activateIgnoringOtherApps_(True)
    start = monotonic()

    def tick(timer):
        if seconds and monotonic() - start > seconds:
            stop()
        else:
            host.tick()

    def shortcut(e):
        if e.modifierFlags() & A.NSEventModifierFlagCommand:
            chord = (
                "Mod+"
                + ("Shift+" if e.modifierFlags() & A.NSEventModifierFlagShift else "")
                + (e.charactersIgnoringModifiers() or "")
            )
            if (
                e.window()
                and not isinstance(e.window().firstResponder(), A.NSTextView)
                and host.shortcut(chord)
            ):
                return None
        return e

    monitor = A.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(
        A.NSEventMaskKeyDown, shortcut
    )
    timer = A.NSTimer.scheduledTimerWithTimeInterval_repeats_block_(0.032, True, tick)
    try:
        app.run()
    finally:
        timer.invalidate()
        A.NSEvent.removeMonitor_(monitor)


def window_screens():
    return A.NSScreen.screens()


def window_size(window):
    if window.isVisible() and not (window.isMiniaturized() or window.isZoomed()
                                   or window.styleMask() & A.NSWindowStyleMaskFullScreen):
        size = window.frame().size
        return round(size.width), round(size.height)


def resize_window(window, width, height):
    area = (window.screen() or A.NSScreen.mainScreen()).visibleFrame()
    width = min(max(600, width), area.size.width)
    height = min(max(400, height), area.size.height)
    window.setFrame_display_(((A.NSMidX(area) - width / 2, A.NSMidY(area) - height / 2),
                              (width, height)), True)


def placement(window):
    """Return a callback that restores the main window geometry."""
    frame = window.frame()
    return lambda w: w.setFrame_display_(frame, True)
