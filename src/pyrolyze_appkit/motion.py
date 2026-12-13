"""Main-run-loop presentation. AppKit owns layout, selection and event delivery."""
from time import monotonic
import warnings
from weakref import WeakValueDictionary

import AppKit as A
import objc
from PyObjCTools import AppHelper
from pyrolyze.api import MISSING
from pyrolyze.motion import BackgroundMotion, ButtonMotion, LayoutMotion, Mode, Motion, _Binding

from .native_kinds import parse_color


# Plain PyObjC proxies cannot hold Python attributes. Strip faces find their
# owner's policy here, without extending the lifetime of a mounted host.
presentations = WeakValueDictionary()


def frame(rect):
    return (*rect.origin, *rect.size)


def rect(values):
    x, y, w, h = values
    return A.NSMakeRect(x, y, max(0., w), max(0., h))


class Tracks:
    """Keyed tuples of points or dimensions, also used by painted tab faces."""

    def __init__(self):
        self.values = {}
        self.moves = {}
        self.recipe = None

    def retarget(self, targets, recipe):
        now = monotonic()
        initial = not self.values
        for key in self.values.keys() - targets.keys():
            del self.values[key]
            self.moves.pop(key, None)
        for key, end in targets.items():
            old = self.moves.get(key)
            if recipe is None or initial:
                self.values[key] = end
                self.moves.pop(key, None)
                continue
            if old and old[1] == end and recipe == self.recipe:
                continue
            if key not in self.values:
                x, y, w, h = end
                self.values[key] = (x + w / 2, y, 0., h)
            if self.values[key] == end:
                self.moves.pop(key, None)
                continue
            speed = self.sample(old, now)[1] if old else (0.,) * len(end)
            self.moves[key] = self.values[key], end, speed, now
        self.recipe = recipe

    def sample(self, move, now):
        start, end, velocity, when = move
        return tuple(zip(*(self.recipe.curve.sample(a, b, v, now - when, self.recipe.seconds)
                           for a, b, v in zip(start, end, velocity, strict=True))))

    def tick(self, now):
        for key, move in tuple(self.moves.items()):
            self.values[key] = self.sample(move, now)[0]
            if now - move[3] >= self.recipe.seconds:
                del self.moves[key]


class PyrolyzeStack(A.NSStackView):
    def layout(self):
        objc.super(PyrolyzeStack, self).layout()
        state = presentations.get(id(self))
        if state:
            state.arranged(self.arrangedSubviews())


class PyrolyzeGrid(A.NSGridView):
    columns = 2
    children = ()

    @objc.python_method
    def configure(self, props):
        gap = props.get('spacing', MISSING)
        if gap is not MISSING:
            self.setRowSpacing_(gap)
            self.setColumnSpacing_(gap)
        columns = props.get('columns', MISSING)
        if columns is not MISSING and columns != self.columns:
            self.columns = columns
            self.arrange(self.children, force=True)

    @objc.python_method
    def arrange(self, children, force=False):
        children = tuple(children)
        if not force and self.children == children:
            return
        window = self.window()
        focus = window.firstResponder() if window else None
        self.children = children
        while self.numberOfRows():
            self.removeRowAtIndex_(0)
        while self.numberOfColumns():
            self.removeColumnAtIndex_(0)
        self.setXPlacement_(A.NSGridCellPlacementFill)
        self.setYPlacement_(A.NSGridCellPlacementFill)
        for offset in range(0, len(children), self.columns):
            row = list(children[offset:offset + self.columns])
            row.extend([A.NSGridCell.emptyContentView()] * (self.columns - len(row)))
            self.addRowWithViews_(row)
        if focus in children and window.firstResponder() != focus:
            window.makeFirstResponder_(focus)
        self.setNeedsLayout_(True)

    def layout(self):
        objc.super(PyrolyzeGrid, self).layout()
        state = presentations.get(id(self))
        if state:
            state.arranged(self.children)


class PyrolyzeButtonFeedback(A.NSView):
    amount = 0.

    def hitTest_(self, point):
        return None

    def mouseEntered_(self, event):
        self.owner.highlight(.14)

    def mouseExited_(self, event):
        self.owner.highlight(0.)

    def drawRect_(self, dirty):
        A.NSColor.controlAccentColor().colorWithAlphaComponent_(self.amount).setFill()
        A.NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(self.bounds(), 6, 6).fill()


class Presentation:
    timer = binding = feedback = monitor = layout = background = button = strip = None
    rgba = fade = pulse = None
    writing = closed = False

    def __init__(self, view, kind, baseline):
        self.view, self.kind, self.baseline = view, kind, baseline
        self.tracks = Tracks()
        if view.window() and kind in ('row', 'column', 'grid'):
            children = view.children if kind == 'grid' else view.arrangedSubviews()
            self.tracks.values = {child: frame(child.frame()) for child in children}
        self.unsubscribe = []
        presentations[id(view)] = self
        self.workspace = A.NSWorkspace.sharedWorkspace()
        self.observer = self.workspace.notificationCenter().addObserverForName_object_queue_usingBlock_(
            A.NSWorkspaceAccessibilityDisplayOptionsDidChangeNotification, None, A.NSOperationQueue.mainQueue(),
            self.changed)

    def apply(self, props):
        value = props.get('motion', MISSING)
        if self.binding is None or value is not MISSING:
            for cancel in self.unsubscribe:
                cancel()
            self.binding = value if isinstance(value, _Binding) else _Binding(value)
            self.unsubscribe = [source.subscribe_priority(self.changed) for source in self.binding.sources]
            self.changed(None)
        color = props.get('background', MISSING)
        if self.feedback and not self.view.isEnabled():
            self.highlight(0., True)
        if color is not MISSING:
            target = ((0.,) * 4 if color is None else
                      tuple(parse_color(color).getRed_green_blue_alpha_(None, None, None, None)))
            self.view.setWantsLayer_(True)
            if self.rgba is not None and self.background and self.mode.effects:
                self.fade = self.rgba, target, monotonic(), self.background.duration_ms / 1000
                self.start()
            else:
                self.fade = None
                self.paint(target)

    def changed(self, _):
        if self.closed:
            return
        if not A.NSThread.isMainThread():
            AppHelper.callAfter(self.changed, None)
            return
        policy = self.binding.policy(self.baseline)
        reduced = self.workspace.accessibilityDisplayShouldReduceMotion()
        self.mode = policy.mode.restrict(Mode.REDUCED) if reduced else policy.mode

        def resolve(family):
            local = self.binding.local
            return policy.resolve(family, local if isinstance(local, (family, Motion)) else MISSING)

        self.background = resolve(BackgroundMotion)
        if self.fade and not (self.background and self.mode.effects):
            self.paint(self.fade[1])
            self.fade = None
        if self.kind in ('row', 'column', 'grid', 'segmented'):
            self.layout = resolve(LayoutMotion) if self.mode.spatial else None
            targets = dict(self.tracks.values)
            targets.update((key, move[1]) for key, move in self.tracks.moves.items())
            self.tracks.retarget(targets, self.layout)
            self.place()
            if self.strip:
                self.strip.refresh()
        if self.kind in ('button', 'toggle', 'switch'):
            self.button = resolve(ButtonMotion)
            if self.button and not self.feedback:
                self.install_feedback()
            elif not self.button:
                self.remove_feedback()
            if self.pulse and not self.mode.effects:
                self.highlight(self.pulse[1], True)

    def paint(self, rgba):
        self.rgba = rgba
        color = A.NSColor.colorWithSRGBRed_green_blue_alpha_(*rgba)
        # Cocoa-only installations expose CGColor as an opaque bridge pointer.
        transaction = objc.lookUpClass('CATransaction')
        transaction.begin()
        try:
            transaction.setDisableActions_(True)
            with warnings.catch_warnings():
                warnings.simplefilter('ignore', objc.ObjCPointerWarning)
                self.view.layer().setBackgroundColor_(color.CGColor())
        finally:
            transaction.commit()

    def install_feedback(self):
        view = self.view
        overlay = self.feedback = PyrolyzeButtonFeedback.alloc().initWithFrame_(view.bounds())
        overlay.owner = self
        overlay.setAutoresizingMask_(A.NSViewWidthSizable | A.NSViewHeightSizable)
        overlay.setAccessibilityElement_(False)
        options = A.NSTrackingActiveInKeyWindow | A.NSTrackingInVisibleRect | A.NSTrackingMouseEnteredAndExited
        overlay.addTrackingArea_(A.NSTrackingArea.alloc().initWithRect_options_owner_userInfo_(
            overlay.bounds(), options, overlay, None))
        view.addSubview_(overlay)
        mask = A.NSEventMaskLeftMouseDown | A.NSEventMaskLeftMouseUp | A.NSEventMaskKeyDown | A.NSEventMaskKeyUp
        self.monitor = A.NSEvent.addLocalMonitorForEventsMatchingMask_handler_(mask, self.event)

    def remove_feedback(self):
        if self.feedback:
            A.NSEvent.removeMonitor_(self.monitor)
            self.feedback.removeFromSuperview()
            self.feedback.owner = self.monitor = self.feedback = self.pulse = None

    def event(self, event):
        view = self.view
        if view.window() and view.window() == event.window() and view.isEnabled():
            if event.type() in (A.NSEventTypeKeyDown, A.NSEventTypeKeyUp):
                if view.window().firstResponder() == view and event.charactersIgnoringModifiers() == ' ':
                    self.highlight(.32 if event.type() == A.NSEventTypeKeyDown else 0., event.type() == A.NSEventTypeKeyDown)
            elif event.type() == A.NSEventTypeLeftMouseDown:
                root = view.window().contentView()
                point = root.superview().convertPoint_fromView_(event.locationInWindow(), None)
                hit = root.hitTest_(point)
                if hit == view or (hit and hit.isDescendantOf_(view)):
                    self.highlight(.32, True)
                    # NSButton can consume mouse-up inside its own tracking loop.
                    AppHelper.callAfter(self.release)
            else:
                self.release()
        return event

    def release(self):
        if self.feedback and self.view.window():
            point = self.view.convertPoint_fromView_(self.view.window().mouseLocationOutsideOfEventStream(), None)
            self.highlight(.14 if A.NSPointInRect(point, self.view.bounds()) else 0.)

    def highlight(self, amount, immediate=False):
        if self.closed or not self.feedback:
            return
        if not self.view.isEnabled():
            amount = 0.
        if immediate or not self.mode.effects:
            self.pulse = None
            self.feedback.amount = amount
            self.feedback.setNeedsDisplay_(True)
        else:
            self.pulse = self.feedback.amount, amount, monotonic(), self.button.duration_ms / 1000
            self.start()

    def arranged(self, children):
        if self.writing or self.closed:
            return
        targets = {child: frame(child.frame()) for child in children}
        self.tracks.retarget(targets, self.layout if self.view.window() else None)
        self.place()
        if self.tracks.moves:
            self.start()

    def place(self):
        self.writing = True
        try:
            for child, bounds in self.tracks.values.items():
                if child.superview() == self.view and frame(child.frame()) != bounds:
                    child.setFrame_(rect(bounds))
        finally:
            self.writing = False

    def start(self):
        if not self.timer and not self.closed:
            self.timer = A.NSTimer.timerWithTimeInterval_repeats_block_(1 / 60, True, self.tick)
            A.NSRunLoop.mainRunLoop().addTimer_forMode_(self.timer, A.NSRunLoopCommonModes)

    def tick(self, timer):
        if self.closed:
            return
        now = monotonic()
        if self.tracks.moves:
            self.tracks.tick(now)
            self.place()
        for attr in ('fade', 'pulse'):
            effect = getattr(self, attr)
            if effect:
                start, end, when, duration = effect
                t = min(1., (now - when) / duration)
                if attr == 'fade':
                    self.paint(tuple(a + (b - a) * t for a, b in zip(start, end)))
                else:
                    self.feedback.amount = start + (end - start) * t
                    self.feedback.setNeedsDisplay_(True)
                if t == 1:
                    setattr(self, attr, None)
        if self.strip:
            self.strip.tick(now)
        if not (self.tracks.moves or self.fade or self.pulse or (self.strip and self.strip.tracks.moves)):
            self.timer.invalidate()
            self.timer = None

    def close(self):
        self.closed = True
        presentations.pop(id(self.view), None)
        if self.timer:
            self.timer.invalidate()
            self.timer = None
        for cancel in self.unsubscribe:
            cancel()
        self.workspace.notificationCenter().removeObserver_(self.observer)
        self.remove_feedback()
        self.strip = None
        self.tracks = Tracks()
