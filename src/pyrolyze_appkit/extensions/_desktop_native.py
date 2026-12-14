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


class PyrolyzeDesktopAction(A.NSObject):
    def fire_(self, sender):
        self.surface.invoke(self.key)

    def controlTextDidChange_(self, n):
        self.surface.invoke(self.key, str(n.object().stringValue()))

    def pick_(self, sender):
        i = self.choices[sender.tag()]
        self.surface.shell.invoke_menu(i)
