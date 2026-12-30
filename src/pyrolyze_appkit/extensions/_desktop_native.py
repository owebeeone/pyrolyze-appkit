"""Objective-C class registrations live for the life of the interpreter."""

import AppKit as A


class PyrolyzeDesktopBody(A.NSView):
    def isFlipped(self):
        return True


class PyrolyzeDesktopGrip(A.NSView):
    def resetCursorRects(self):
        self.addCursorRect_cursor_(self.bounds(), A.NSCursor.resizeLeftRightCursor())

    def acceptsFirstMouse_(self, event):
        return True

    def mouseDown_(self, event):
        self.delta = event.locationInWindow().x - self.shell.sidebar_width

    def mouseDragged_(self, event):
        self.shell.resize(event.locationInWindow().x - self.delta)

    def acceptsFirstResponder(self):
        return True

    def keyDown_(self, event):
        if event.keyCode() in (123, 124):
            self.shell.resize(
                self.shell.sidebar_width + (10 if event.keyCode() == 124 else -10)
            )


class PyrolyzeDesktopSlider(A.NSSlider):
    def scrollWheel_(self, event):
        self.nextResponder().scrollWheel_(event)


class PyrolyzeDesktopAction(A.NSObject):
    def accessory_(self, sender):
        self.surface.accessory(self.key)

    def choose_(self, sender):
        self.surface.choose(self.key, sender.representedObject())

    def slide_(self, sender):
        item = self.surface.items.get(self.key)
        if item:
            tick = round(sender.doubleValue())
            sender.setIntegerValue_(tick)
            self.surface.invoke(self.key, item.minimum + tick * item.step)

    def step_(self, sender):
        slider = self.surface.controls[self.key]
        slider.setIntegerValue_(slider.integerValue() + sender.tag())
        self.slide_(slider)

    def fire_(self, sender):
        self.surface.invoke(self.key)

    def controlTextDidChange_(self, n):
        self.surface.invoke(self.key, str(n.object().stringValue()))

    def pick_(self, sender):
        i = self.choices[sender.tag()]
        self.surface.shell.invoke_menu(i)


class PyrolyzeInspectionView(A.NSView):
    def isFlipped(self):
        return True

    def drawRect_(self, rect):
        if self.owner:
            self.owner.paint()
            if self.owner.photo:
                self.owner.photo.drawInRect_fromRect_operation_fraction_respectFlipped_hints_(
                    self.bounds(), A.NSZeroRect, A.NSCompositingOperationSourceOver, 1, True, None)

    def mouseDown_(self, event):
        self.owner.down(1, *self.convertPoint_fromView_(event.locationInWindow(), None))

    def rightMouseDown_(self, event):
        self.owner.down(3, *self.convertPoint_fromView_(event.locationInWindow(), None))

    def otherMouseDown_(self, event):
        self.owner.down(2, *self.convertPoint_fromView_(event.locationInWindow(), None))

    def mouseDragged_(self, event):
        self.owner.move(*self.convertPoint_fromView_(event.locationInWindow(), None))

    def rightMouseDragged_(self, event):
        self.mouseDragged_(event)

    def otherMouseDragged_(self, event):
        self.mouseDragged_(event)

    def mouseUp_(self, event):
        self.owner.up(1, *self.convertPoint_fromView_(event.locationInWindow(), None))

    def otherMouseUp_(self, event):
        self.owner.up(2, *self.convertPoint_fromView_(event.locationInWindow(), None))

    def rightMouseUp_(self, event):
        self.owner.up(3, *self.convertPoint_fromView_(event.locationInWindow(), None))

    def scrollWheel_(self, event):
        self.owner.wheel(event.deltaY(), *self.convertPoint_fromView_(event.locationInWindow(), None))


class PyrolyzeInspectionAction(A.NSObject):
    def fire_(self, sender):
        self.callback()


class PyrolyzeInspectionHandle(A.NSTextField):
    def mouseDragged_(self, event):
        point = self.superview().convertPoint_fromView_(event.locationInWindow(), None)
        self.owner.spec.on_position((max(0, round(point.x)), max(0, round(point.y)),
                                     self.owner.spec.position[2]))
