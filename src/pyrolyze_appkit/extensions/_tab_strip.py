"""A pointer-transparent face over the native segmented tab control."""

from AppKit import (
    NSBezierPath, NSColor, NSCursor, NSFont, NSFontAttributeName, NSForegroundColorAttributeName,
    NSGraphicsContext, NSLineBreakByTruncatingTail, NSMutableParagraphStyle, NSParagraphStyleAttributeName,
    NSPointInRect, NSRectFill, NSSegmentedControl, NSTextAlignmentCenter, NSTrackingActiveInKeyWindow,
    NSTrackingArea, NSTrackingInVisibleRect, NSTrackingMouseEnteredAndExited, NSTrackingMouseMoved,
    NSView, NSViewHeightSizable, NSViewWidthSizable,
)
from Foundation import NSString
from objc import python_method
from ..motion import presentations, rect


def segment_frames(strip: NSSegmentedControl) -> tuple:
    """Use the same native window coordinates for drawing and docking."""
    window = strip.window()
    if window is None:
        return ()
    elements = strip.accessibilityChildren() or ()
    if len(elements) == 1 and elements[0].accessibilityRole() == "AXRadioGroup":
        elements = elements[0].accessibilityChildren() or ()
    if len(elements) != strip.segmentCount():
        return ()
    return tuple(window.convertRectFromScreen_(item.accessibilityFrame()) for item in elements)


def _color(rgb: int) -> NSColor:
    return NSColor.colorWithSRGBRed_green_blue_alpha_(
        (rgb >> 16) / 255, ((rgb >> 8) & 255) / 255, (rgb & 255) / 255, 1.0,
    )


def set_strip_colors(face: NSView, colors: dict[str, str]) -> None:
    """Update only this face. The native segmented control still owns events."""
    face._magic_tabs_colors = dict(colors)
    face.setNeedsDisplay_(True)


def on_close(bounds, point, scale=1.0) -> bool:
    x, y, width, height = bounds
    return (width >= 46 * scale and abs(point[0] - x - width + 16 * scale) <= 8 * scale
            and abs(point[1] - y - height / 2) <= 8 * scale)


class _MagicTabsStripFace(NSView):
    closable = False
    paused = False

    @python_method
    def frames(self):
        strip = self.superview()
        if not strip:
            return ()
        native = segment_frames(strip)
        owner = presentations.get(id(strip))
        if owner is None or len(native) != len(self.ids) or not native:
            return native
        # Relative coordinates keep window and pane translations instantaneous.
        origin = strip.convertPoint_toView_((0, 0), None).x
        targets = {key: (r.origin.x - origin, 0., r.size.width, 0.)
                   for key, r in zip(self.ids, native)}
        self.tracks.retarget(targets, owner.layout)
        if not self.tracks.moves:
            return native
        owner.start()
        result = []
        for key, r in zip(self.ids, native):
            x, _, width, _ = self.tracks.values[key]
            result.append(rect((x + origin, r.origin.y, width, r.size.height)))
        return tuple(result)

    @python_method
    def refresh(self):
        self.frames()
        self.setNeedsDisplay_(True)

    @python_method
    def tick(self, now):
        if self.tracks.moves and not self.paused:
            self.tracks.tick(now)
            self.setNeedsDisplay_(True)

    @python_method
    def order(self, frames):
        active = self.superview().selectedSegment()
        return sorted(range(len(frames)), key=lambda i: (i == active, frames[i].origin.x))

    def isFlipped(self):
        return True

    def hitTest_(self, _point):
        return None

    def resetCursorRects(self):
        self.addCursorRect_cursor_(self.bounds(), NSCursor.openHandCursor())

    def mouseEntered_(self, event):
        self.setNeedsDisplay_(True)

    def mouseMoved_(self, event):
        self.setNeedsDisplay_(True)

    def mouseExited_(self, event):
        self.setNeedsDisplay_(True)

    def drawRect_(self, dirty):
        strip = self.superview()
        frames = self.frames()
        if not frames:
            return
        colors = getattr(self, "_magic_tabs_colors", {})

        def ink(name, fallback):
            value = colors.get(name)
            return _color(int(value.removeprefix("#"), 16) if value else fallback)

        background = ink("canvas", 0) if "canvas" in colors else NSColor.windowBackgroundColor()
        background.setFill()
        NSRectFill(self.bounds())
        height = self.bounds().size.height
        scale = getattr(self, "scale", 1.0)
        mouse = self.window().mouseLocationOutsideOfEventStream()
        paragraph = NSMutableParagraphStyle.alloc().init()
        paragraph.setLineBreakMode_(NSLineBreakByTruncatingTail)
        paragraph.setAlignment_(NSTextAlignmentCenter)
        order = sorted(range(len(frames)), key=lambda i: frames[i].origin.x)
        for index in self.order(frames):
            position = order.index(index)
            frame = frames[index]
            rect = self.convertRect_fromView_(frame, None)
            x, w = rect.origin.x, rect.size.width
            selected = index == strip.selectedSegment()
            hover = NSPointInRect(mouse, frame) and self.window().isKeyWindow()
            left = 3 if position else 0
            right = 3 if position + 1 < len(order) else 0
            path = NSBezierPath.bezierPath()
            path.moveToPoint_((x + 6 - left, 0))
            path.lineToPoint_((x + w + right - 1, 0))
            path.lineToPoint_((x + w + right - 7, height))
            path.lineToPoint_((x - left, height))
            path.closePath()
            fill = ink("selected", 0x193B60) if selected else (
                ink("hover", 0xBEDBFA) if hover else ink("idle", 0xDCE5EF)
            )
            fill.setFill()
            path.fill()
            if selected:
                NSGraphicsContext.saveGraphicsState()
                path.addClip()
                ink("underline", 0x2688F2).setFill()
                NSRectFill(((x - left, height - 3), (w + left, 3)))
                NSGraphicsContext.restoreGraphicsState()
                if self.window().firstResponder() == strip and w > 16:
                    ink("selected_text", 0xFFFFFF).setStroke()
                    NSBezierPath.strokeRect_(((x + 7, 2), (w - 14, height - 7)))
            close = self.closable and w >= 46 * scale and (selected or hover)
            if close:
                (ink("selected_text", 0xFFFFFF) if selected else ink("text", 0x1F3853)).setStroke()
                cx, cy = x + w - 16 * scale, height / 2 - 1
                cross = NSBezierPath.bezierPath()
                cross.setLineWidth_(1.4 * scale)
                for dy in (-4 * scale, 4 * scale):
                    cross.moveToPoint_((cx - 4 * scale, cy - dy))
                    cross.lineToPoint_((cx + 4 * scale, cy + dy))
                cross.stroke()
            grip = 13 * scale if w >= (78 if close else 68) * scale else 0
            if grip:
                (ink("selected_grip", 0xADCDF0) if selected else ink("grip", 0x607995)).setFill()
                for dx in (10, 14):
                    for dy in (-4, 0, 4):
                        NSBezierPath.bezierPathWithOvalInRect_(((x + dx * scale, height / 2 + (dy - 2) * scale), (2 * scale, 2 * scale))).fill()
            label = strip.labelForSegment_(index) or ""
            # At extreme compression even an ellipsis can fill a whole slot.
            title = NSString.stringWithString_(label if w >= 32 * scale else label[:1])
            inset = 7 * scale if w >= 32 * scale else 3
            attributes = {
                NSFontAttributeName: strip.font() if hasattr(self, "scale") else NSFont.systemFontOfSize_(13),
                NSForegroundColorAttributeName: ink("selected_text", 0xFFFFFF) if selected else ink("text", 0x1F3853),
                NSParagraphStyleAttributeName: paragraph,
            }
            line = title.sizeWithAttributes_(attributes).height
            title.drawInRect_withAttributes_(
                ((x + grip + inset, (height - line) / 2 - 1), (max(0, w - grip - 2 * inset - (17 * scale if close else 0)), line)), attributes,
            )


def mount_face(strip: NSSegmentedControl, ids, tracks) -> NSView:
    face = _MagicTabsStripFace.alloc().initWithFrame_(strip.bounds())
    face.ids = ids
    face.tracks = tracks
    owner = presentations.get(id(strip))
    if owner:
        owner.strip = face
    face.setIdentifier_("magic-tabs-strip-face")
    face.setAccessibilityElement_(False)
    face.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
    options = (NSTrackingActiveInKeyWindow | NSTrackingInVisibleRect |
               NSTrackingMouseEnteredAndExited | NSTrackingMouseMoved)
    face.addTrackingArea_(NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(face.bounds(), options, face, None))
    strip.addSubview_(face)
    return face
