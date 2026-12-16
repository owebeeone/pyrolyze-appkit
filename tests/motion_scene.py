#@pyrolyze
from time import monotonic

import AppKit as A
from pyrolyze.api import app_context_override, keyed, MISSING, pyrolyze, use_state
from pyrolyze.motion import MOTION_POLICY, Curve, Motion, MotionPolicy, LayoutMotion, ButtonMotion, BackgroundMotion, Mode
from pyrolyze_appkit.generated_library import AppKitUiLibrary as UI
from pyrolyze_appkit.native_host import mount_root


@pyrolyze
def items(order, controls):
    for item in keyed(order, key=lambda x: x):
        UI.button(title='Test', on_mount=lambda view, item=item: controls.update({item: view}),
                  on_click=lambda item=item: controls.update(clicked=item))


@pyrolyze
def scene(grid, controls):
    state, change = use_state(('ABC', '#000000'))
    controls.update(change=change)
    if grid:
        with UI.grid(columns=3, background=state[1]):
            items(state[0], controls)
    else:
        with UI.row(background=state[1]):
            items(state[0], controls)


def pump(seconds):
    A.NSRunLoop.currentRunLoop().runUntilDate_(A.NSDate.dateWithTimeIntervalSinceNow_(seconds))


def wait_for_frame(ready):
    # AppKit may defer the first timer delivery on a background CI desktop.
    deadline = monotonic() + 2
    while not ready() and monotonic() < deadline:
        pump(.005)


@pyrolyze
def scoped(controls):
    state, change = use_state(('ABC', Mode.NORMAL))
    controls.update(change=change)
    with app_context_override[MOTION_POLICY](MotionPolicy(mode=state[1], follow_system=False)):
        with app_context_override[MOTION_POLICY](MotionPolicy(layout=LayoutMotion(Curve.SPRING, 480),
                                                              button=ButtonMotion(240), follow_system=False)):
            with UI.column():
                items(state[0], controls)


def check_scope():
    controls = {}
    root = mount_root(scoped, controls)
    try:
        root.show()
        pump(.55)
        view, a = root.view, controls['A']
        state = root.host.engine.motions[id(view)]
        button = root.host.engine.motions[id(a)]
        assert state.layout.curve == Curve.SPRING
        button.highlight(.32, True)
        assert button.feedback.amount == .32
        button.highlight(0.)
        controls['change'](('CBA', Mode.NORMAL))
        wait_for_frame(lambda: button.feedback.amount < .32 and a in state.tracks.moves)
        assert 0. < button.feedback.amount < .32
        assert a in state.tracks.moves
        end = state.tracks.moves[a][1]
        controls['change'](('CBA', Mode.INSTANT))
        wait_for_frame(lambda: not state.tracks.moves and not button.pulse)
        assert not state.tracks.moves and not button.pulse
        assert (*a.frame().origin, *a.frame().size) == end
        controls['change'](('CBA', Mode.NORMAL))
        pump(.035)
        view.window().setContentSize_((680, 380))
        wait_for_frame(lambda: state.tracks.moves)
        assert state.tracks.moves
        wait_for_frame(lambda: not state.tracks.moves)
        assert not state.tracks.moves and a is controls['A']
        controls['change'](('ABC', Mode.NORMAL))
        wait_for_frame(lambda: state.timer)
        assert state.timer
    finally:
        root.close()
    assert not state.timer and not button.feedback and not root.host.engine.motions


@pyrolyze
def late(controls):
    state, change = use_state(('ABC', MISSING))
    controls.update(change=change)
    with UI.row(motion=state[1]):
        items(state[0], controls)


def check_late():
    controls = {}
    policy = MotionPolicy(follow_system=False)
    root = mount_root(late, controls, configure_store=lambda s: s.provide(MOTION_POLICY, policy))
    try:
        root.show()
        pump(.1)
        controls['change'](('ABC', Motion.DEFAULT))
        pump(.1)
        controls['change'](('CBA', Motion.DEFAULT))
        owner = root.host.engine.motions[id(root.view)]
        wait_for_frame(lambda: owner.tracks.moves)
        assert owner.tracks.moves
        controls['change'](('ABC', MISSING))
        wait_for_frame(lambda: owner.layout is None)
        assert owner.layout is None and not owner.tracks.moves
    finally:
        root.close()


def run():
    check_scope()
    check_late()
    for grid in (False, True):
        for mode in (Mode.NORMAL, Mode.REDUCED, Mode.INSTANT):
            controls = {}
            policy = MotionPolicy(mode, LayoutMotion(duration_ms=240), ButtonMotion(), BackgroundMotion(240), follow_system=False)
            root = mount_root(scene, grid, controls, configure_store=lambda s: s.provide(MOTION_POLICY, policy))
            try:
                root.show()
                pump(.3)
                view = root.view
                a = controls['A']
                x = lambda: a.frame().origin.x
                start, end = x(), controls['C'].frame().origin.x
                held = view.window().makeFirstResponder_(a) and view.window().firstResponder() == a
                controls['change'](('CBA', '#ffffff'))
                motion = root.host.engine.motions[id(view)]
                wait_for_frame(lambda: x() > start and motion.rgba[0] > 0)
                mid = x()
                if held:
                    assert view.window().firstResponder() == a
                if grid:
                    end = motion.tracks.moves[a][1][0] if mode.spatial else mid
                print('grid', grid, mode, start, mid, end, motion.rgba, flush=True)
                assert (start < mid < end) if mode.spatial else mid > start
                assert (0 < motion.rgba[0] < 1) if mode.effects else motion.rgba[0] == 1
                front = view.subviews()[-1]
                point = front.convertPoint_toView_((front.bounds().size.width / 2, 12), view)
                assert view.hitTest_(point) == front
                a.performClick_(None)
                wait_for_frame(lambda: not motion.tracks.moves and controls.get('clicked') == 'A')
                assert not motion.tracks.moves
                assert controls['clicked'] == 'A'
                if grid:
                    # NSGridView can refine column widths after the first frame.
                    # Verify native placement against its final layout pass.
                    assert view.cellAtColumnIndex_rowIndex_(2, 0).contentView() == a
                    assert x() > controls['B'].frame().origin.x
                    end = motion.tracks.values[a][0]
                assert x() == end, (x(), end)
                controls['change'](('ABC', '#ffffff'))
                pump(.04)
                controls['change'](('DCA', '#ffffff'))
                wait_for_frame(lambda: "D" in controls and not motion.tracks.moves and (x() > start if grid else x() == end))
                assert a is controls['A'] and (x() > start if grid else x() == end)
                controls['change'](('AD', '#ffffff'))
                wait_for_frame(lambda: controls['C'].window() is None and (not mode.spatial or a in motion.tracks.moves))
                assert controls['C'].window() is None
                if mode.spatial:
                    assert a in motion.tracks.moves
                pump(.32)
                assert controls['C'].window() is None
            finally:
                root.close()
            assert not root.host.engine.motions
