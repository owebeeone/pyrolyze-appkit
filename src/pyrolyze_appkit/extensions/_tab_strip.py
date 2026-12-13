"""A pointer-transparent face over the native segmented tab control."""

from AppKit import (
    NSBezierPath, NSColor, NSCursor, NSFont, NSFontAttributeName, NSForegroundColorAttributeName,
    NSGraphicsContext, NSLineBreakByTruncatingTail, NSMutableParagraphStyle, NSParagraphStyleAttributeName,
    NSPointInRect, NSRectFill, NSSegmentedControl, NSTextAlignmentCenter, NSTrackingActiveInKeyWindow,
    NSTrackingArea, NSTrackingInVisibleRect, NSTrackingMouseEnteredAndExited, NSTrackingMouseMoved,
    NSView, NSViewHeightSizable, NSViewWidthSizable,
)
from Foundation import NSString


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


class _MagicTabsStripFace(NSView):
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
        frames = segment_frames(strip)
        if not frames:
            return
        NSColor.windowBackgroundColor().setFill()
        NSRectFill(self.bounds())
        height = self.bounds().size.height
        mouse = self.window().mouseLocationOutsideOfEventStream()
        paragraph = NSMutableParagraphStyle.alloc().init()
        paragraph.setLineBreakMode_(NSLineBreakByTruncatingTail)
        paragraph.setAlignment_(NSTextAlignmentCenter)
        order = sorted(range(len(frames)), key=lambda i: frames[i].origin.x)
        for position, index in enumerate(order):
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
            _color(0x193B60 if selected else 0xBEDBFA if hover else 0xDCE5EF).setFill()
            path.fill()
            if selected:
                NSGraphicsContext.saveGraphicsState()
                path.addClip()
                _color(0x2688F2).setFill()
                NSRectFill(((x - left, height - 3), (w + left, 3)))
                NSGraphicsContext.restoreGraphicsState()
                if self.window().firstResponder() == strip and w > 16:
                    NSColor.whiteColor().setStroke()
                    NSBezierPath.strokeRect_(((x + 7, 2), (w - 14, height - 7)))
            grip = 13 if w >= 68 else 0
            if grip:
                _color(0xADCDF0 if selected else 0x607995).setFill()
                for dx in (10, 14):
                    for dy in (-4, 0, 4):
                        NSBezierPath.bezierPathWithOvalInRect_(((x + dx, height / 2 + dy - 2), (2, 2))).fill()
            label = strip.labelForSegment_(index) or ""
            # At extreme compression even an ellipsis can fill a whole slot.
            title = NSString.stringWithString_(label if w >= 32 else label[:1])
            inset = 7 if w >= 32 else 3
            attributes = {
                NSFontAttributeName: NSFont.systemFontOfSize_(13),
                NSForegroundColorAttributeName: _color(0xFFFFFF if selected else 0x1F3853),
                NSParagraphStyleAttributeName: paragraph,
            }
            line = title.sizeWithAttributes_(attributes).height
            title.drawInRect_withAttributes_(
                ((x + grip + inset, (height - line) / 2 - 1), (max(0, w - grip - 2 * inset), line)), attributes,
            )


def mount_face(strip: NSSegmentedControl) -> NSView:
    face = _MagicTabsStripFace.alloc().initWithFrame_(strip.bounds())
    face.setIdentifier_("magic-tabs-strip-face")
    face.setAccessibilityElement_(False)
    face.setAutoresizingMask_(NSViewWidthSizable | NSViewHeightSizable)
    options = (NSTrackingActiveInKeyWindow | NSTrackingInVisibleRect |
               NSTrackingMouseEnteredAndExited | NSTrackingMouseMoved)
    face.addTrackingArea_(NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(face.bounds(), options, face, None))
    strip.addSubview_(face)
    return face
