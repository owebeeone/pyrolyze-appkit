"""Exercise Magic Tabs through the mounted AppKit workbench and native actions."""

import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "case",
    [
        "motion", "splitter", "crowded", "scroll",
        "lifetime", "queued-selection", "rejected-selection", "selection-during-placement",
        "nested-unmount", "host-dispatch", "shutdown-selection", "native-docking", "cross-workbench-release",
    ],
)
def test_appkit_magic_tabs_native_flow(case: str) -> None:
    pytest.importorskip("AppKit")
    result = subprocess.run(
        [sys.executable, "-c", _HARNESS + _CASES[case]],
        env={**os.environ, "PYROLYZE_RUNTIME_MODE": "transactional"},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr


_HARNESS = r'''
from AppKit import NSButton, NSPopUpButton, NSSegmentedControl
from Foundation import NSDate, NSRunLoop

from pyrolyze.compiler import load_transformed_namespace
from pyrolyze.magic_tabs import Applied, LayoutVariant, PaneGroup, Rejected, TabBinding, Workbench
from pyrolyze_appkit.native_host import mount_root

namespace = load_transformed_namespace("""
from pyrolyze.api import advertise_mount, keyed, mount, mount_key, pyrolyze, use_state
from pyrolyze.magic_tabs import Arrangement, FloatingOutlet, Workbench, WorkbenchView
from pyrolyze.windows import Window, WindowRoot, child_windows
from pyrolyze_appkit.extensions.magic_tabs import DockedTabs, FloatingTab
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK

@pyrolyze
def inspector(context):
    changes, set_changes = use_state(0)
    AK.button(title=f"{context[0]} {changes}", on_click=lambda: set_changes(changes + 1),
              on_mount=context[1], on_unmount=context[2])

@pyrolyze
def surface(workbench: Workbench, arrangement: Arrangement) -> None:
    with Window("Workbench", width=480, height=300):
        with DockedTabs(workbench, arrangement):
            for region in keyed(arrangement.regions, key=lambda item: item.id):
                for tab in keyed(region.tabs, key=lambda item: item.id):
                    advertise_mount(tab.mount_name, target=mount_key(tab.mount_name), expose=True)
        with mount(child_windows):
            FloatingOutlet(workbench)
            for host in keyed(arrangement.floating, key=lambda item: item):
                with FloatingTab(workbench, host):
                    advertise_mount(host.tab.mount_name, target=mount_key(host.tab.mount_name), expose=True)

@pyrolyze
def app(workbench: Workbench) -> None:
    with WindowRoot():
        WorkbenchView(workbench, surface)

@pyrolyze
def pair(first: Workbench, second: Workbench) -> None:
    with WindowRoot():
        WorkbenchView(first, surface)
        WorkbenchView(second, surface)
""", module_name="appkit_magic_tabs_fixture")


def bind(request):
    label = request.descriptor

    def release():
        events.append(("release", label))

    def mount_button(_view):
        events.append(("mount", label))

    def unmount_button(_view):
        events.append(("unmount", label))

    events.append(("bind", label))
    return TabBinding(label, namespace["inspector"], (label, mount_button, unmount_button), context_label=label,
                      release=release)


def descendants(view):
    yield view
    for child in view.subviews():
        yield from descendants(child)


def visible_buttons(window):
    return {
        str(view.title()): view for view in descendants(window.contentView())
        if isinstance(view, NSButton) and not isinstance(view, NSPopUpButton) and not view.isHiddenOrHasHiddenAncestor()
    }


def drain():
    NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.025))
    assert not root.host.boundary.errors, root.host.boundary.errors


def open_tab(label, region="left"):
    result = workbench.open(label, region=region)
    assert isinstance(result, Applied), result
    return result.tab_id




def activate_segment(strip, index):
    strip.setSelectedSegment_(index)
    strip.sendAction_to_(strip.action(), strip.target())


def strips(window):
    return [view for view in descendants(window.contentView()) if isinstance(view, NSSegmentedControl)]
'''


_CASES = {
    "motion": '''
from AppKit import NSApplication, NSEvent, NSEventTypeLeftMouseDown, NSEventTypeLeftMouseUp
from pyrolyze.motion import LayoutMotion, MOTION_POLICY, MotionPolicy
from pyrolyze_appkit.extensions._tab_strip import segment_frames
events = []
workbench = Workbench(("left",), bind)
policy = MotionPolicy(layout=LayoutMotion(duration_ms=400), follow_system=False)
root = mount_root(namespace["app"], workbench, configure_store=lambda s: s.provide(MOTION_POLICY, policy))
try:
    root.show()
    main, = root.windows
    ids = [open_tab(label) for label in ("First", "Second", "Third")]
    for _ in range(20):
        drain()
    strip, = strips(main)
    main.makeFirstResponder_(strip)
    assert main.firstResponder() == strip
    start = segment_frames(strip)[2].origin.x
    assert isinstance(workbench.move(ids[2], region="left", before=ids[0]), Applied)
    drain()
    drain()
    strip, = strips(main)
    face, = (v for v in strip.subviews() if v.identifier() == "magic-tabs-strip-face")
    assert main.firstResponder() == strip, main.firstResponder()
    shown = face.frames()[0]
    end = segment_frames(strip)[0].origin.x
    for _ in range(30):
        if shown.origin.x != start:
            break
        drain()
        shown = face.frames()[0]
    assert end < shown.origin.x < start, (end, shown, start)
    point = (shown.origin.x + shown.size.width / 2, shown.origin.y + shown.size.height / 2)
    # The logical destination beneath this point is a different tab.
    assert point[0] > end + segment_frames(strip)[0].size.width
    for kind in (NSEventTypeLeftMouseDown, NSEventTypeLeftMouseUp):
        event = NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
            kind, point, 0, 0., main.windowNumber(), None, 1, 1, 1.)
        NSApplication.sharedApplication().sendEvent_(event)
    for _ in range(60):
        drain()
        if workbench.presentation.active == ids[2] and face.frames() == segment_frames(strip):
            break
    assert workbench.presentation.active == ids[2]
    assert face.frames() == segment_frames(strip)
finally:
    root.close()
''',
    "scroll": '''
from types import SimpleNamespace
from unittest.mock import patch
from AppKit import NSEvent, NSEventMaskScrollWheel, NSEventTypeScrollWheel
from pyrolyze_appkit.extensions import _tab_docking

events = []
workbench = Workbench(("left",), bind)
# Feed wheel deltas into the registered monitor with real window coordinates.
with patch.object(_tab_docking, "NSEvent", wraps=NSEvent) as native:
    root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    ids = [open_tab("Project " + str(i)) for i in range(12)]
    drain()
    strip, = strips(main)
    assert not any(isinstance(v, NSPopUpButton) for v in descendants(main.contentView()))
    mask, monitor = native.addLocalMonitorForEventsMatchingMask_handler_.call_args.args
    assert mask & NSEventMaskScrollWheel
    from AppKit import NSEventTypeKeyDown
    def arrow(code, flags=0):
        return monitor(SimpleNamespace(type=lambda: NSEventTypeKeyDown, window=lambda: main,
            keyCode=lambda: code, modifierFlags=lambda: flags, charactersIgnoringModifiers=lambda: ""))

    assert main.makeFirstResponder_(strip)
    assert arrow(124) is None
    drain()
    assert workbench.presentation.active == ids[0]
    assert arrow(123) is None
    drain()
    assert workbench.presentation.active == ids[-1]
    main.makeFirstResponder_(None)
    assert arrow(123) is not None
    from AppKit import NSEventModifierFlagControl, NSEventModifierFlagShift, NSTextField
    editor = NSTextField.alloc().initWithFrame_(((0, 0), (120, 25)))
    visible_buttons(main)["Project 11 0"].superview().addSubview_(editor)
    assert main.makeFirstResponder_(editor)
    assert arrow(123) is not None
    assert arrow(48, NSEventModifierFlagControl) is None
    drain()
    assert workbench.presentation.active == ids[0]
    assert arrow(48, NSEventModifierFlagControl | NSEventModifierFlagShift) is None
    drain()
    assert workbench.presentation.active == ids[-1]
    editor.removeFromSuperview()
    main.makeFirstResponder_(None)
    assert arrow(48, NSEventModifierFlagControl) is None
    drain()
    assert workbench.presentation.active == ids[0]
    assert arrow(48, NSEventModifierFlagControl | NSEventModifierFlagShift) is None
    drain()
    assert workbench.presentation.active == ids[-1]

    def scroll(view, dx, dy, precise=False, momentum=0):
        w, h = view.bounds().size
        point = view.convertPoint_toView_((w / 2, h / 2), None)
        event = SimpleNamespace(type=lambda: NSEventTypeScrollWheel, window=lambda: main,
            locationInWindow=lambda: point, scrollingDeltaX=lambda: dx, scrollingDeltaY=lambda: dy,
            hasPreciseScrollingDeltas=lambda: precise, phase=lambda: 0, momentumPhase=lambda: momentum,
            timestamp=lambda: 1.0)
        return monitor(event) is None

    before = workbench.snapshot
    assert not scroll(visible_buttons(main)["Project 11 0"], 0, 1)
    scroll(strip, -1, 0)
    drain()
    assert workbench.snapshot is before
    assert scroll(strip, 0, 1)
    drain()
    assert workbench.presentation.active == ids[10] and strip.selectedSegment() == 10
    assert scroll(strip, 18, 1, precise=True)
    drain()
    assert workbench.presentation.active == ids[10]
    assert scroll(strip, 18, 1, precise=True)
    drain()
    assert workbench.presentation.active == ids[9]
    scroll(strip, 0, 100, precise=True, momentum=1)
    drain()
    assert workbench.presentation.active == ids[9]
    scroll(strip, 0, -36, precise=True)
    drain()
    assert workbench.presentation.active == ids[10]
    scroll(strip, -1, 0)
    drain()
    assert workbench.presentation.active == ids[11] and strip.selectedSegment() == 11
finally:
    root.close()
''',
    "crowded": '''
events = []
workbench = Workbench(("left",), bind, show_tab_chooser=True)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    main.setContentSize_((400, 360))
    ids = [open_tab("Same" if i < 2 else "Project " + str(i)) for i in range(14)]
    drain()
    button, = (view for view in descendants(main.contentView()) if isinstance(view, NSPopUpButton))
    strip, = strips(main)
    assert button.numberOfItems() == 15 and "14" in button.itemAtIndex_(0).title()
    assert "Project 13" in button.itemAtIndex_(0).title()
    assert button.itemAtIndex_(1).title() != button.itemAtIndex_(2).title()
    segments = strip.accessibilityChildren()[0].accessibilityChildren()
    widths = [item.accessibilityFrame().size.width for item in segments]
    assert len(widths) == len(ids) and min(widths) >= 16
    face, = (v for v in strip.subviews() if v.identifier() == "magic-tabs-strip-face")
    assert face.bounds().size == strip.bounds().size and not face.isAccessibilityElement()
    assert face.hitTest_((20, 10)) is None
    assert sum(widths) <= strip.bounds().size.width + 2
    assert "Project 13" in strip.toolTipForSegment_(13)
    assert strip.toolTipForSegment_(0) != strip.toolTipForSegment_(1)
    assert button.itemAtIndex_(14).state() == 1
    before = workbench.snapshot
    action = button.itemAtIndex_(3)
    delegate = button.menu().delegate()
    delegate.menu_willHighlightItem_(button.menu(), action)
    assert workbench.snapshot is before and "Project 2 0" in visible_buttons(main)
    delegate.menuDidClose_(button.menu())
    assert "Project 13 0" in visible_buttons(main)
    button.selectItem_(action)
    button.sendAction_to_(button.action(), button.target())
    drain()
    assert workbench.presentation.active == ids[2]
    assert "Project 2" in button.itemAtIndex_(0).title()
finally:
    root.close()
''',
    "splitter": '''
from AppKit import NSApplication, NSEvent, NSEventTypeLeftMouseDown, NSEventTypeLeftMouseDragged, NSEventTypeLeftMouseUp
events = []
workbench = Workbench(("left", "right"), bind)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    open_tab("Inspector")
    open_tab("Resident", region="right")
    drain()
    grip, = (view for view in descendants(main.contentView()) if view.identifier() == "magic-tabs-splitter")
    left = next(view for view in strips(main) if view.labelForSegment_(0) == "Inspector").superview()
    old = left.frame().size.width
    before = workbench.snapshot
    start = grip.convertPoint_toView_((2, 25), None)
    def send(kind, delta):
        event = NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
            kind, (start.x + delta, start.y), 0, 0.0, main.windowNumber(), None, 1, 1, 1.0,
        )
        NSApplication.sharedApplication().sendEvent_(event)
        drain()
    send(NSEventTypeLeftMouseDown, 0)
    send(NSEventTypeLeftMouseDragged, 72)
    assert left.frame().size.width == old + 72 and workbench.snapshot is before
    send(NSEventTypeLeftMouseUp, 72)
    assert left.frame().size.width == old + 72 and workbench.snapshot.tabs == before.tabs
    assert workbench.snapshot.revision == before.revision + 1
finally:
    root.close()
''',
    "cross-workbench-release": '''
from AppKit import NSApplication, NSEvent, NSEventTypeKeyDown, NSEventTypeLeftMouseDown, NSEventTypeLeftMouseDragged, NSEventTypeLeftMouseUp

events = []
first = Workbench(("left", "right"), bind)
second = Workbench(("left", "right"), bind)
root = mount_root(namespace["pair"], first, second)
try:
    root.show()
    windows = tuple(root.windows)
    assert len(windows) == 2
    for x, window, desk in zip((40, 550), windows, (first, second), strict=True):
        window.setContentSize_((420, 300))
        window.setFrameOrigin_((x, 200))
        assert isinstance(desk.open("Left", region="left"), Applied)
        assert isinstance(desk.open("Right", region="right"), Applied)
    drain()

    def points(window):
        controls = sorted(strips(window), key=lambda strip: strip.convertPoint_toView_((0, 0), None).x)
        result = []
        for strip in controls:
            group, = strip.accessibilityChildren()
            rect = group.accessibilityChildren()[0].accessibilityFrame()
            result.append(window.convertPointFromScreen_((rect.origin.x + 4, rect.origin.y + rect.size.height / 2)))
        return result

    def marker(window):
        return next(view for view in descendants(window.contentView()) if view.identifier() == "magic-tabs-drop-marker")

    def send(window, kind, point):
        event = NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
            kind, point, 0, 0.0, window.windowNumber(), None, 1, 1, 1.0,
        )
        NSApplication.sharedApplication().sendEvent_(event)

    directions = (((windows[0], first), (windows[1], second)), ((windows[1], second), (windows[0], first)))
    for index, ((old_window, old), (new_window, new)) in enumerate(directions):
        start, target = points(old_window)
        new_start, new_target = points(new_window)
        before, new_before = old.snapshot, new.snapshot
        send(old_window, NSEventTypeLeftMouseDown, start)
        send(old_window, NSEventTypeLeftMouseDragged, target)
        old_window.displayIfNeeded()
        drain()
        assert marker(old_window).painted is not None
        send(old_window, NSEventTypeLeftMouseUp, target)
        assert old.snapshot is before
        send(new_window, NSEventTypeLeftMouseDown, new_start)
        send(new_window, NSEventTypeLeftMouseDragged, new_target)
        newer_cue = marker(new_window).cue
        assert newer_cue is not None
        drain()
        assert old.snapshot is before and new.snapshot is new_before, "another workbench's press supersedes the posted release"
        assert marker(new_window).cue is newer_cue
        if index == 0:
            escape = NSEvent.keyEventWithType_location_modifierFlags_timestamp_windowNumber_context_characters_charactersIgnoringModifiers_isARepeat_keyCode_(
                NSEventTypeKeyDown, (0, 0), 0, 0.0, new_window.windowNumber(), None, "\x1b", "\x1b", False, 53,
            )
            NSApplication.sharedApplication().sendEvent_(escape)
        else:
            new_window.displayIfNeeded()
            drain()
            assert marker(new_window).painted is newer_cue
            send(new_window, NSEventTypeLeftMouseUp, new_target)
            drain()
            assert old.snapshot is before and new.snapshot.revision == new_before.revision + 1
finally:
    root.close()
''',
    "lifetime": '''
events = []
workbench = Workbench(("left", "right"), bind, allow_detach=True)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    (main,) = root.windows
    never_rendered = open_tab("Abandoned")
    workbench.close(never_rendered)
    drain()
    assert events == [("bind", "Abandoned"), ("release", "Abandoned")], events

    inspector = open_tab("Inspector")
    drain()
    visible_buttons(main)["Inspector 0"].performClick_(None)
    drain()
    assert "Inspector 1" in visible_buttons(main)
    other = open_tab("Other")
    drain()
    assert set(visible_buttons(main)) == {"Other 0"}
    (strip,) = [view for view in descendants(main.contentView()) if isinstance(view, NSSegmentedControl)]
    assert [strip.labelForSegment_(i) for i in range(strip.segmentCount())] == ["Inspector", "Other"]
    strip.setSelectedSegment_(0)
    strip.sendAction_to_(strip.action(), strip.target())
    drain()
    assert workbench.snapshot.active == inspector
    assert set(visible_buttons(main)) == {"Inspector 1"}

    workbench.move(inspector, region="right")
    # This old control still displays the departed tab until reconciliation.
    strip.setSelectedSegment_(0)
    strip.sendAction_to_(strip.action(), strip.target())
    drain()
    assert workbench.snapshot.regions[1].tabs[0].id == inspector
    assert workbench.snapshot.regions[0].selected == other
    assert workbench.snapshot.active == inspector
    assert "Inspector 1" in visible_buttons(main)
    left_strip = next(
        view for view in descendants(main.contentView())
        if isinstance(view, NSSegmentedControl) and view.labelForSegment_(0) == "Other"
    )
    assert left_strip is not strip and left_strip.selectedSegment() == 0
    left_strip.sendAction_to_(left_strip.action(), left_strip.target())
    drain()
    assert workbench.snapshot.active == other
    assert isinstance(workbench.detach(inspector), Applied)
    drain()
    (floating,) = main.childWindows()
    assert floating.parentWindow() is main and floating.isVisible()
    assert "Inspector 1" in visible_buttons(floating)
    visible_buttons(floating)["Inspector 1"].performClick_(None)
    drain()
    assert isinstance(workbench.move(inspector, region="left"), Applied)
    assert isinstance(workbench.detach(inspector), Applied)
    floating.performClose_(None)
    drain()
    (replacement,) = main.childWindows()
    assert replacement is not floating and not floating.isVisible()
    assert workbench.snapshot.floating[0].home == "left"
    assert "Inspector 2" in visible_buttons(replacement)
    replacement.performClose_(None)
    drain()
    assert not replacement.isVisible() and not main.childWindows()
    assert workbench.snapshot.regions[0].tabs[-1].id == inspector
    assert "Inspector 2" in visible_buttons(main)
    assert events.count(("bind", "Inspector")) == 1
    assert ("release", "Inspector") not in events

    assert isinstance(workbench.close(inspector), Applied)
    drain()
    assert isinstance(workbench.close(inspector), Rejected)
    assert [event for event in events if event[1] == "Inspector"][-2:] == [
        ("unmount", "Inspector"), ("release", "Inspector"),
    ]
    assert events.count(("release", "Inspector")) == 1
    workbench.detach(other)
    drain()
    assert len(main.childWindows()) == 1
finally:
    root.close()
assert not root.host.boundary.errors, root.host.boundary.errors
assert events.count(("release", "Inspector")) == 1
assert [event for event in events if event[1] == "Other"][-2:] == [
    ("unmount", "Other"), ("release", "Other"),
]
assert events.count(("release", "Other")) == 1
'''
,
    "queued-selection": '''
events = []
workbench = Workbench(("left", "right"), bind)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    a = open_tab("A")
    b = open_tab("B")
    open_tab("C")
    drain()
    old_strip, = strips(main)
    assert isinstance(workbench.move(a, region="left"), Applied)
    before = workbench.snapshot
    assert old_strip.labelForSegment_(1) == "B"
    activate_segment(old_strip, 1)
    drain()
    new_strip, = strips(main)
    assert old_strip is not new_strip and old_strip.target() is None
    assert workbench.snapshot.active == b
    assert workbench.snapshot.revision == before.revision + 1
    assert new_strip.selectedSegment() == 0 and set(visible_buttons(main)) == {"B 0"}
finally:
    root.close()
''',
    "rejected-selection": '''
events = []


def guarded_bind(request):
    if request.descriptor == "Invalid":
        activate_segment(strip, 0)
        drain()
        raise ValueError("open rejected")
    return bind(request)


workbench = Workbench(("left", "right"), guarded_bind)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    open_tab("A")
    b = open_tab("B")
    drain()
    strip, = strips(main)
    before = workbench.snapshot
    assert before.active == b and strip.selectedSegment() == 1
    assert isinstance(workbench.open("Invalid", region="left"), Rejected)
    drain()
    assert workbench.snapshot is before
    assert strip.selectedSegment() == 1 and set(visible_buttons(main)) == {"B 0"}
finally:
    root.close()
''',
    "selection-during-placement": '''
events = []
workbench = Workbench(("left", "right"), bind)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    a = open_tab("A")
    b = open_tab("B")
    open_tab("C")
    drain()
    old_strip, = strips(main)
    observed = []

    def place(parent):
        assert old_strip in parent.arrangedSubviews()
        assert old_strip.labelForSegment_(0) == "A"
        activate_segment(old_strip, 0)
        drain()
        observed.append(workbench.snapshot.active)

    root.host.engine.placement_probe = place
    assert isinstance(workbench.move(b, region="left", before=a), Applied)
    before = workbench.snapshot
    drain()
    new_strip, = strips(main)
    assert observed == [b]
    assert old_strip is not new_strip and old_strip.target() is None
    assert workbench.snapshot.active == a
    assert workbench.snapshot.revision == before.revision + 1
    assert new_strip.selectedSegment() == 1 and set(visible_buttons(main)) == {"A 0"}
finally:
    root.close()
''',
    "nested-unmount": '''
events = []
observed = []


def bind_with_nested_unmount(request):
    binding = bind(request)
    if request.descriptor != "C":
        return binding
    label, mount_button, unmount_button = binding.context

    def unmount_with_nested_turn(view):
        unmount_button(view)
        assert root.host.boundary._active
        drain()
        observed.append(workbench.snapshot.active)

    return TabBinding(label, binding.content, (label, mount_button, unmount_with_nested_turn), release=binding.release)


workbench = Workbench(("left", "right"), bind_with_nested_unmount)
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    a = open_tab("A")
    b = open_tab("B")
    c = open_tab("C")
    drain()
    old_strip, = strips(main)
    assert isinstance(workbench.close(c), Applied)
    before = workbench.snapshot
    activate_segment(old_strip, 0)
    root.show()
    drain()
    new_strip, = strips(main)
    assert observed == [b]
    assert workbench.snapshot.active == a
    assert workbench.snapshot.revision == before.revision + 1
    assert new_strip.selectedSegment() == 0 and set(visible_buttons(main)) == {"A 0"}
finally:
    root.close()
''',
    "host-dispatch": '''
events = []
posted = []
workbench = Workbench(("left", "right"), bind)
root = mount_root(namespace["app"], workbench, post=posted.append)
try:
    root.show()
    main, = root.windows
    a = open_tab("A")
    b = open_tab("B")
    open_tab("C")
    while posted:
        posted.pop(0)()
    old_strip, = strips(main)
    assert isinstance(workbench.move(b, region="left", before=a), Applied)
    before = workbench.snapshot
    activate_segment(old_strip, 0)
    drain()
    assert workbench.snapshot is before
    assert set(visible_buttons(main)) == {"C 0"}
    while posted:
        posted.pop(0)()
    new_strip, = strips(main)
    assert workbench.snapshot.active == a
    assert workbench.snapshot.revision == before.revision + 1
    assert new_strip.selectedSegment() == 1 and set(visible_buttons(main)) == {"A 0"}
    assert old_strip.target() is None
finally:
    root.close()
''',
    "shutdown-selection": '''
for custom_dispatch, deliver_one_tick in [(False, False), (True, False), (True, True)]:
    events = []
    posted = []
    workbench = Workbench(("left", "right"), bind)
    root = mount_root(namespace["app"], workbench, post=posted.append if custom_dispatch else None)
    try:
        root.show()
        main, = root.windows
        a = open_tab("A")
        b = open_tab("B")
        while posted:
            posted.pop(0)()
        drain()
        strip, = strips(main)
        assert workbench.snapshot.active == b
        activations = []

        def observe():
            if workbench.snapshot.active == a:
                activations.append(root.closed)

        unsubscribe = workbench._ref().subscribe(observe)
        try:
            activate_segment(strip, 0)
            if deliver_one_tick:
                posted.pop(0)()
            root.close()
            while posted:
                posted.pop(0)()
            drain()
        finally:
            unsubscribe()
        assert activations == ([False] if deliver_one_tick else []), activations
        assert strip.target() is None and strip.action() is None
        assert events.count(("release", "A")) == events.count(("release", "B")) == 1
    finally:
        root.close()
''',
    "native-docking": '''
from AppKit import NSApplication, NSEvent, NSEventTypeKeyDown, NSEventTypeLeftMouseDown, NSEventTypeLeftMouseDragged, NSEventTypeLeftMouseUp
from AppKit import NSBackingStoreBuffered, NSColor, NSRectFill, NSView, NSWindow, NSWindowAbove, NSWindowStyleMaskBorderless

class CueFringeCover(NSView):
    def isOpaque(self):
        return True

    def drawRect_(self, dirty):
        NSColor.redColor().setFill()
        NSRectFill(dirty)

class DropChildView(NSView):
    def mouseDown_(self, _event):
        self.presses += 1

events = []
workbench = Workbench(("left", "right"), bind, allow_detach=True, show_tab_chooser=True, responsive=(
    LayoutVariant("wide", PaneGroup(("left", "right")), "right", min_width=560),
    LayoutVariant("narrow", "single", "single"),
))
root = mount_root(namespace["app"], workbench)
try:
    root.show()
    main, = root.windows
    main.setContentSize_((680, 400))
    drain()
    inspector = open_tab("Inspector")
    resident = open_tab("Resident", region="right")
    drain()
    visible_buttons(main)["Inspector 0"].performClick_(None)
    drain()
    a, b = sorted(strips(main), key=lambda strip: strip.convertPoint_toView_((0, 0), None).x)
    left_native = a.superview()
    marker, = (view for view in descendants(main.contentView()) if view.identifier() == "magic-tabs-drop-marker")

    def point(strip):
        group, = strip.accessibilityChildren()
        rect = group.accessibilityChildren()[0].accessibilityFrame()
        return main.convertPointFromScreen_((rect.origin.x + 4, rect.origin.y + rect.size.height / 2))

    def send(kind, p, window=None):
        destination = main if window is None else window
        event = NSEvent.mouseEventWithType_location_modifierFlags_timestamp_windowNumber_context_eventNumber_clickCount_pressure_(
            kind, p, 0, 0.0, destination.windowNumber(), None, 1, 1, 1.0,
        )
        NSApplication.sharedApplication().sendEvent_(event)

    source, target = point(a), point(b)
    before = workbench.snapshot
    send(NSEventTypeLeftMouseDown, source)
    send(NSEventTypeLeftMouseDragged, target)
    send(NSEventTypeLeftMouseUp, target)
    drain()
    assert workbench.snapshot is before

    def cover_target(destination, local=False, fractional=False):
        content = main.contentView()
        container = b.superview() if local else content
        p = container.convertPoint_fromView_(destination, None)
        x = p.x - (0.125 if fractional else 10)
        cover = NSButton.alloc().initWithFrame_(((x, p.y - 10), (20, 20)))
        container.addSubview_(cover)
        assert content.hitTest_(destination) is cover
        return cover

    for local, fractional in ((False, False), (False, True), (True, False)):
        destination = (round(target.x) + 0.25, target.y) if fractional else target
        for when in ("hover", "painted", "queued"):
            cover = cover_target(destination, local, fractional) if when == "hover" else None
            send(NSEventTypeLeftMouseDown, source)
            send(NSEventTypeLeftMouseDragged, destination)
            main.displayIfNeeded()
            drain()
            assert (marker.cue is None) == (when == "hover"), (local, fractional, when)
            if when == "painted":
                cover = cover_target(destination, local, fractional)
            send(NSEventTypeLeftMouseUp, destination)
            if when == "queued":
                cover = cover_target(destination, local, fractional)
            drain()
            assert workbench.snapshot is before, (local, fractional, when)
            cover.removeFromSuperview()

    send(NSEventTypeLeftMouseDown, source)
    send(NSEventTypeLeftMouseDragged, target)
    main.displayIfNeeded()
    escape = NSEvent.keyEventWithType_location_modifierFlags_timestamp_windowNumber_context_characters_charactersIgnoringModifiers_isARepeat_keyCode_(
        NSEventTypeKeyDown, (0, 0), 0, 0.0, main.windowNumber(), None, "\x1b", "\x1b", False, 53,
    )
    NSApplication.sharedApplication().sendEvent_(escape)
    send(NSEventTypeLeftMouseUp, target)
    drain()
    assert workbench.snapshot is before

    def preview(start, destination):
        send(NSEventTypeLeftMouseDown, start)
        send(NSEventTypeLeftMouseDragged, destination)
        main.displayIfNeeded()
        drain()

    def queued_release(destination):
        posted = []
        boundary = root.host.boundary
        post = boundary._post
        boundary._post = posted.append
        try:
            send(NSEventTypeLeftMouseUp, destination)
        finally:
            boundary._post = post
        deliver, = posted
        return deliver

    destination = b.superview()
    width, height = destination.bounds().size
    centre = destination.convertPoint_toView_((width / 2, height / 2), None)
    preview(source, centre)
    assert "Inspector" in marker.feedback.badge.text
    assert marker.feedback.active.edge is None and "Join" in marker.feedback.active.text
    assert {"above", "below"} <= {zone.edge for zone in marker.feedback.zones}
    assert marker.painted is not None and marker.painted.incoming is not None
    outside = (main.frame().size.width + 70, 150)
    send(NSEventTypeLeftMouseDragged, outside)
    drain()
    badge = marker.badge
    assert badge.isVisible() and badge.ignoresMouseEvents() and not badge.isKeyWindow()
    pointer = main.convertPointToScreen_(outside)
    frame = badge.frame()
    assert min(abs(frame.origin.x - pointer.x), abs(frame.origin.x + frame.size.width - pointer.x)) <= 16
    assert abs(frame.origin.y + frame.size.height / 2 - pointer.y) <= 32
    assert not marker.feedback.zones
    NSApplication.sharedApplication().sendEvent_(escape)
    assert not badge.isVisible()
    assert marker.feedback is None and workbench.snapshot is before

    # A new press revokes the previously posted drop without clearing the new cue.
    preview(source, target)
    assert marker.painted is not None
    send(NSEventTypeLeftMouseUp, target)
    send(NSEventTypeLeftMouseDown, target)
    send(NSEventTypeLeftMouseDragged, source)
    newer = marker.cue
    assert newer is not None and newer.pane.region == "left"
    drain()
    assert workbench.snapshot is before and marker.cue is newer
    NSApplication.sharedApplication().sendEvent_(escape)

    # A new press in an owned non-key window also supersedes the old release.
    preview(source, target)
    deliver = queued_release(target)
    frame = main.convertRectToScreen_(((10, 160), (40, 40)))
    child = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        frame, NSWindowStyleMaskBorderless, NSBackingStoreBuffered, False,
    )
    child.setReleasedWhenClosed_(False)
    child_view = DropChildView.alloc().initWithFrame_(child.contentView().bounds())
    child_view.presses = 0
    child.setContentView_(child_view)
    try:
        main.addChildWindow_ordered_(child, NSWindowAbove)
        child.orderFrontRegardless()
        assert not child.isKeyWindow()
        send(NSEventTypeLeftMouseDown, (15, 15), child)
        assert child_view.presses == 1
        deliver()
        drain()
        assert workbench.snapshot is before
    finally:
        main.removeChildWindow_(child)
        child.close()

    # A non-key window can cover a stroke while leaving the original strip accessible.
    for when in ("before-paint", "painted", "queued"):
        send(NSEventTypeLeftMouseDown, source)
        send(NSEventTypeLeftMouseDragged, target)
        cue = marker.cue
        stroke, = marker.strokes(cue)
        frame = main.convertRectToScreen_(marker.convertRect_toView_(stroke, None))
        if when != "before-paint":
            main.displayIfNeeded()
            drain()
            assert marker.painted == cue
        if when == "queued":
            send(NSEventTypeLeftMouseUp, target)
        cover = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            frame, NSWindowStyleMaskBorderless, NSBackingStoreBuffered, False,
        )
        cover.setReleasedWhenClosed_(False)
        cover.setBackgroundColor_(NSColor.redColor())
        try:
            main.addChildWindow_ordered_(cover, NSWindowAbove)
            cover.orderFrontRegardless()
            assert not cover.isKeyWindow() and main.contentView().hitTest_(target) is b
            if when == "before-paint":
                main.displayIfNeeded()
                drain()
                assert marker.painted is None
            if when != "queued":
                send(NSEventTypeLeftMouseUp, target)
            drain()
            assert workbench.snapshot is before, when
        finally:
            main.removeChildWindow_(cover)
            cover.close()

    target_pane = b.superview()
    original = target_pane.frame()
    for when in ("painted", "queued"):
        preview(source, target)
        assert marker.painted is not None
        deliver = queued_release(target) if when == "queued" else None
        target_pane.setFrame_(((original.origin.x - 0.125, original.origin.y), original.size))
        assert target_pane.frame().origin.x != original.origin.x
        if deliver is None:
            send(NSEventTypeLeftMouseUp, target)
        else:
            # Deliver before a later layout pass restores the original frame.
            deliver()
        drain()
        assert workbench.snapshot is before, when
        target_pane.setFrame_(original)

    # A cover wholly outside the native strip must leave the clipped insertion valid.
    preview(source, target)
    assert marker.painted is not None
    strip_frame = b.convertRect_toView_(b.bounds(), marker)
    stroke, = marker.strokes(marker.painted)
    assert stroke.origin.x >= strip_frame.origin.x
    fringe = ((strip_frame.origin.x - 0.75, stroke.origin.y + 2), (0.5, 4))
    cover = CueFringeCover.alloc().initWithFrame_(marker.convertRect_toView_(fringe, marker.superview()))
    marker.superview().addSubview_(cover)
    try:
        send(NSEventTypeLeftMouseUp, target)
        drain()
    finally:
        cover.removeFromSuperview()

    assert workbench.snapshot.revision == before.revision + 1
    left, right = workbench.presentation.regions
    assert left.tabs == () and tuple(tab.id for tab in right.tabs) == (inspector, resident)
    assert right.selected == inspector and "Inspector 1" in visible_buttons(main)
    assert events.count(("bind", "Inspector")) == 1

    strip, = strips(main)
    before_empty = workbench.snapshot
    empty_frame = left_native.frame()
    for location, offset, cover_x in (("outline", 0.625, 0.0625), ("outside", 0.375, -0.25)):
        left_native.setFrame_(((empty_frame.origin.x + 10 + offset, empty_frame.origin.y), empty_frame.size))
        empty = left_native.convertPoint_toView_((empty_frame.size.width / 2, empty_frame.size.height / 2), None)
        preview(point(strip), empty)
        cue = marker.painted
        assert cue is not None and cue.incoming is not None and cue.edge is None
        exact_left = cue.pane.native_bounds[0]
        assert exact_left != cue.pane.bounds[0]
        assert min(stroke[0][0] for stroke in marker.strokes(cue)) == exact_left
        rect = left_native.convertRect_toView_(((cover_x, 50), (0.125, 4)), marker.superview())
        cover = CueFringeCover.alloc().initWithFrame_(rect)
        marker.superview().addSubview_(cover)
        try:
            if location == "outline":
                send(NSEventTypeLeftMouseUp, empty)
                drain()
                assert workbench.snapshot is before_empty
            else:
                queued_release(empty)()
                drain()
        finally:
            cover.removeFromSuperview()
        left_native.setFrame_(empty_frame)
    assert tuple(region.id for region in workbench.presentation.regions) == ("left", "right")
    assert workbench.snapshot.revision == before_empty.revision + 1
    assert workbench.presentation.regions[0].tabs[0].id == inspector
    workbench.move(inspector, region="right", before=resident)
    drain()
    strip, = strips(main)
    pane = strip.superview()
    old = pane.frame()
    pane.setFrame_(((old.origin.x - 0.625, old.origin.y), old.size))
    fractional_edge = pane.convertPoint_toView_((pane.bounds().size.width - 0.125, pane.bounds().size.height / 2), None)
    send(NSEventTypeLeftMouseDown, point(strip))
    send(NSEventTypeLeftMouseDragged, fractional_edge)
    assert marker.cue is not None and marker.cue.edge == "right"
    NSApplication.sharedApplication().sendEvent_(escape)
    pane.setFrame_(old)
    edge = pane.convertPoint_toView_((pane.bounds().size.width - 0.25, pane.bounds().size.height / 2), None)
    outside = pane.convertPoint_toView_((pane.bounds().size.width, pane.bounds().size.height / 2), None)
    send(NSEventTypeLeftMouseDown, point(strip))
    send(NSEventTypeLeftMouseDragged, outside)
    assert marker.cue is None
    send(NSEventTypeLeftMouseDragged, edge)
    main.displayIfNeeded()
    drain()
    assert marker.painted is not None and marker.painted.edge == "right"
    send(NSEventTypeLeftMouseUp, edge)
    drain()
    split = next(region.id for region in workbench.presentation.regions if region.id not in ("left", "right"))
    retained, incoming = sorted(strips(main), key=lambda item: item.superview().frame().origin.x)
    expected = (int(old.size.width) - 4) // 2
    assert retained.superview().frame().size.width == expected, (
        old, retained.superview().frame(), incoming.superview().frame(), main.contentView().frame(),
    )
    assert incoming.superview().frame().origin.x == old.origin.x + expected + 4
    assert incoming.superview().frame().size.width == old.size.width - expected - 4

    assert isinstance(workbench.detach(inspector), Applied)
    drain()
    floater, = main.childWindows()
    assert "Inspector 1" in visible_buttons(floater)
    floater.performClose_(None)
    drain()
    wide = workbench.snapshot
    main.setContentSize_((390, 400))
    drain()
    assert workbench.snapshot is wide and len(workbench.presentation.regions) == 1
    button, = (view for view in descendants(main.contentView()) if isinstance(view, NSPopUpButton))
    assert button.numberOfItems() == 3 and "Resident" in button.itemAtIndex_(1).title()
    action = button.itemAtIndex_(1)
    delegate = button.menu().delegate()
    delegate.menu_willHighlightItem_(button.menu(), action)
    assert workbench.presentation.active == inspector and "Resident 0" in visible_buttons(main)
    delegate.menuDidClose_(button.menu())
    assert "Inspector 1" in visible_buttons(main)
    button.selectItem_(action)
    button.sendAction_to_(button.action(), button.target())
    drain()
    assert workbench.presentation.active == resident
    main.setContentSize_((680, 400))
    drain()
    assert tuple(region.id for region in workbench.presentation.regions) == ("left", "right", split)
    assert "Inspector 1" in visible_buttons(main)
    workbench.close(inspector)
    drain()
    assert events.count(("release", "Inspector")) == 1
finally:
    root.close()
''',
}
