#@pyrolyze
"""Native inspection canvas and checkable outlines for desktop panels."""
from collections.abc import Callable
from dataclasses import dataclass
from functools import partial
from pyrolyze.api import pyrolyze
import AppKit as A
from io import BytesIO
from ._desktop_native import (
    PyrolyzeDesktopBody, PyrolyzeInspectionAction, PyrolyzeInspectionHandle,
    PyrolyzeInspectionView,
)
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


@dataclass(frozen=True)
class Action:
    label: str
    invoke: Callable | None  # None requests the native image save dialog.
    enabled: bool = True
    tooltip: str = ""


@dataclass(frozen=True)
class ImageView:
    """Renderer exposes render(state, width, height), pick(x, y) and close()."""
    name: str
    state: object
    renderer: Callable
    command: Callable
    actions: tuple[Action, ...]
    position: tuple[int, int, bool]
    on_position: Callable
    theme: object
    background: str
    title: str
    message: str
    filename: str
    toast: str = ""
    # Opt into (steps, u, v) for wheel and zoom. Coordinates are centered,
    # right/up positive, in units of the shorter canvas dimension.
    cursor_zoom: bool = False


@dataclass(frozen=True)
class Row:
    key: object
    parent: object | None
    label: str
    value: object
    checked: bool | None
    selected: bool
    swatch: str = ""
    tooltip: str = ""


@dataclass(frozen=True)
class Outline:
    name: str
    headings: tuple[str, str]
    modes: tuple[str, ...]
    mode: int
    on_mode: Callable
    extra: Action
    rows: tuple[Row, ...]
    on_select: Callable
    on_check: Callable
    item_actions: tuple[Action, ...]
    actions: tuple[Action, ...]


class SurfaceBinding:
    """Keep the peer attached to its own host across tab moves."""
    widget = None

    def attach(self, host):
        self.widget = (Viewport if isinstance(self.spec, ImageView) else CheckTree)(host)
        self.widget.present(self.spec)

    def detach(self, host):
        if self.widget is not None and self.widget.host is host:
            self.widget.release()
            self.widget = None

    def update(self, spec):
        self.spec = spec
        if self.widget is not None:
            self.widget.present(spec)


class Gestures:
    """Use logical pixels and keep the original zoom centre throughout a drag."""
    buttons = frozenset()
    renderer = None
    anchor = None

    def point(self, x, y):
        w, h = self.size()
        span = max(1, min(w, h))
        return (x - w / 2) / span, (h / 2 - y) / span

    def zoom(self, kind, steps, anchor):
        self.spec.command(kind, (steps, *anchor) if self.spec.cursor_zoom else steps)

    def wheel(self, steps, x, y):
        self.dragging = True
        self.zoom("wheel", steps, self.point(x, y))

    def transition(self, buttons, x, y):
        self.dragging = bool(self.buttons)
        self.buttons = buttons
        self.last = x, y
        if 2 in buttons or {1, 3} <= buttons:
            self.anchor = self.anchor or self.point(x, y)
        else:
            self.anchor = None

    def down(self, button, x, y):
        if not self.buttons:
            self.spec.command("begin-drag")
        self.transition(self.buttons | {button}, x, y)

    def move(self, x, y):
        if not self.buttons:
            return
        dx, dy = x - self.last[0], y - self.last[1]
        if not self.dragging and self.buttons == {1} and abs(dx) + abs(dy) <= 3:
            return
        self.last = x, y
        self.dragging = True
        if self.anchor is not None:
            if dy:
                self.zoom("zoom", dy / 24, self.anchor)
        elif dx or dy:
            self.spec.command("move", (dx, dy, min(self.size()), self.buttons == {3}))

    def up(self, button, x, y):
        if button not in self.buttons:
            return
        pick = button == 1 and not self.dragging and self.renderer and (
            abs(x - self.last[0]) + abs(y - self.last[1]) <= 3)
        self.transition(self.buttons - {button}, x, y)
        if not self.buttons:
            self.spec.command("end-drag")
            if pick:
                self.spec.command("select", self.renderer.pick(int(x), int(y)))

    def image(self):
        from PIL import Image
        if self.renderer is None:
            self.renderer = self.spec.renderer()
        size = self.size()
        pixels, shape = self.renderer.render(self.spec.state, *size)
        image = Image.frombytes("RGBA", tuple(shape), bytes(pixels)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        return image if image.size == size else image.resize(size)


class Rows:
    def choose(self, key):
        self.spec.on_select(self.rows[key].value)

    def toggle(self, key):
        row = self.rows[key]
        self.spec.on_check(row.value, not row.checked)


@pyrolyze
def inspection(binding, spec):
    binding.update(spec)
    AK.view(on_mount=binding.attach, on_unmount=binding.detach)


class Controls:
    def __init__(self, host):
        self.host = host
        self.targets = []
        self.controls = []

    def target(self, callback):
        target = PyrolyzeInspectionAction.alloc().init()
        target.callback = callback
        self.targets.append(target)
        return target

    def button(self, text, callback, frame, enabled=True):
        button = A.NSButton.buttonWithTitle_target_action_(text, self.target(callback), "fire:")
        button.setFrame_(frame)
        button.setEnabled_(enabled)
        self.body.addSubview_(button)
        self.controls.append(button)
        return button

    def clear(self):
        for control in self.controls:
            control.removeFromSuperview()
        self.controls.clear()
        self.targets.clear()


class Viewport(Controls, Gestures):
    photo = None
    rendered = None

    def __init__(self, host):
        super().__init__(host)
        view = self.body = PyrolyzeInspectionView.alloc().initWithFrame_(host.bounds())
        view.owner = self
        view.setAutoresizingMask_(A.NSViewWidthSizable | A.NSViewHeightSizable)
        host.addSubview_(view)

    def size(self):
        return tuple(max(1, round(v)) for v in self.body.bounds().size)

    def paint(self):
        if self.rendered == self.size():
            return
        from PIL import Image, ImageDraw
        message = self.spec.message or self.spec.toast
        try:
            image = self.image()
        except Exception as exc:
            image = Image.new("RGBA", self.size(), self.spec.background)
            message = str(exc)
        draw = ImageDraw.Draw(image)
        ink = getattr(self.spec.theme, "text", "white")
        draw.text((image.width/2, 6), self.spec.title, fill=ink, anchor="mt")
        draw.text((image.width/2, image.height/2), message,
                  fill=ink, anchor="mm")
        stream = BytesIO()
        image.save(stream, "PNG")
        self.photo = A.NSImage.alloc().initWithData_(stream.getvalue())
        self.rendered = self.size()

    def save(self):
        panel = A.NSSavePanel.savePanel()
        panel.setNameFieldStringValue_(self.spec.filename)
        if panel.runModal() == A.NSModalResponseOK:
            self.image().save(panel.URL().path(), "PNG")

    def present(self, spec):
        self.spec = spec
        self.rendered = None
        self.body.setNeedsDisplay_(True)
        self.clear()
        x, y, expanded = spec.position
        handle = PyrolyzeInspectionHandle.labelWithString_("⠿")
        handle.owner = self
        handle.setFrame_(((x, y), (20, 24)))
        self.body.addSubview_(handle)
        self.controls.append(handle)
        self.button("Tools −" if expanded else "Tools +",
                    lambda: spec.on_position((x, y, not expanded)), ((x+20, y), (100, 26)))
        if expanded:
            for i, action in enumerate(spec.actions):
                button = self.button(action.label, action.invoke or self.save,
                                     ((x, y+26*(i+1)), (120, 26)), action.enabled)
                button.setToolTip_(action.tooltip)

    def release(self):
        self.clear()
        self.body.owner = None
        self.body.removeFromSuperview()
        if self.renderer is not None:
            self.renderer.close()


class CheckTree(Controls, Rows):
    def __init__(self, host):
        super().__init__(host)
        self.scroll = A.NSScrollView.alloc().initWithFrame_(host.bounds())
        self.scroll.setHasVerticalScroller_(True)
        self.scroll.setAutoresizingMask_(A.NSViewWidthSizable | A.NSViewHeightSizable)
        self.body = PyrolyzeDesktopBody.alloc().initWithFrame_(host.bounds())
        self.scroll.setDocumentView_(self.body)
        host.addSubview_(self.scroll)
        self.closed = set()

    def expand(self, key):
        self.closed.symmetric_difference_update({key})
        self.present(self.spec)

    def menu(self, row):
        menu = A.NSMenu.alloc().init()
        menu.setAutoenablesItems_(False)
        for action in (*self.spec.item_actions, *self.spec.actions):
            callback = partial(action.invoke, row.value) if action in self.spec.item_actions else action.invoke
            entry = menu.addItemWithTitle_action_keyEquivalent_(action.label, "fire:", "")
            entry.setTarget_(self.target(callback))
            entry.setEnabled_(action.enabled)
        return menu

    def present(self, spec):
        self.spec = spec
        self.clear()
        self.rows = {r.key: r for r in spec.rows}
        parents = {r.parent for r in spec.rows}
        width = max(150, self.scroll.contentSize().width)
        mode_width = width / (len(spec.modes) + 1)
        for i, name in enumerate(spec.modes):
            b = self.button(name, partial(spec.on_mode, i), ((i*mode_width, 0), (mode_width, 26)))
            b.setEnabled_(i != spec.mode)
        self.button(spec.extra.label, spec.extra.invoke, ((width-mode_width, 0), (mode_width, 26)),
                    spec.extra.enabled)
        depth, hidden, selected = {}, set(), []
        y = 28
        for row in spec.rows:
            if row.parent in self.closed or row.parent in hidden:
                hidden.add(row.key)
                continue
            depth[row.key] = depth.get(row.parent, -1) + 1
            x = min(width-98, depth[row.key] * 14)
            if row.key in parents:
                self.button("▸" if row.key in self.closed else "▾",
                            partial(self.expand, row.key), ((x, y), (26, 26)))
            b = self.button(row.label, partial(self.choose, row.key), ((x+26, y), (width-x-64, 26)))
            b.setToolTip_(row.tooltip or row.label)
            b.setMenu_(self.menu(row))
            b.setButtonType_(A.NSButtonTypePushOnPushOff)
            b.setState_(int(row.selected))
            if row.selected:
                selected.append(b)
            mark = "−" if row.checked is None else "✓" if row.checked else "□"
            self.button(mark, partial(self.toggle, row.key), ((width-38, y), (38, 26)))
            y += 26
        self.body.setFrameSize_((width, y))
        if selected and not any(A.NSIntersectsRect(self.body.visibleRect(), b.frame()) for b in selected):
            self.body.scrollRectToVisible_(selected[0].frame())

    def release(self):
        self.clear()
        self.scroll.removeFromSuperview()
