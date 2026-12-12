"""Exercise Magic Tabs through the mounted AppKit workbench and native actions."""

import os
import subprocess
import sys

import pytest


@pytest.mark.parametrize(
    "case",
    [
        "lifetime", "queued-selection", "rejected-selection", "selection-during-placement",
        "nested-unmount", "host-dispatch", "shutdown-selection",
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
from AppKit import NSButton, NSSegmentedControl
from Foundation import NSDate, NSRunLoop

from pyrolyze.compiler import load_transformed_namespace
from pyrolyze.magic_tabs import Applied, Rejected, TabBinding, Workbench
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
    return TabBinding(label, namespace["inspector"], (label, mount_button, unmount_button), release=release)


def descendants(view):
    yield view
    for child in view.subviews():
        yield from descendants(child)


def visible_buttons(window):
    return {
        str(view.title()): view for view in descendants(window.contentView())
        if isinstance(view, NSButton) and not view.isHiddenOrHasHiddenAncestor()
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
}
