"""Native tests of the demo catalog control kinds.

Each kind is created through the real engine, updated in place, fires its
event through the native target and action, and is disposed. The code view,
the box and a compiled end-to-end scene are in test_catalog_demo_scene.py.
"""

from datetime import datetime
from pathlib import Path
import sys

import pytest

from pyrolyze.api import UIElement

pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='native AppKit')

DEMO_KINDS = {'box', 'code_view', 'color_well', 'date_picker', 'level', 'paragraph', 'path_control',
              'popup', 'progress', 'segmented', 'slider', 'stepper', 'switch', 'token_field'}


class Harness:
    def __init__(self):
        from pyrolyze_appkit._native_proof import NativeProof

        self.proof = NativeProof(source=Path('tests/fixtures/native_form.py').read_text(),
                                 post=lambda callback: callback())
        self.engine = self.proof.engine

    def mount(self, kind, children=(), **props):
        with self.proof.boundary.operation():
            return self.engine.mount(UIElement(kind, props, tuple(children)))

    def update(self, node, kind, children=(), **props):
        with self.proof.boundary.operation():
            return self.engine.update(node, UIElement(kind, props, tuple(children)))

    def unmount(self, node):
        with self.proof.boundary.operation():
            self.engine.unmount(node)


@pytest.fixture
def harness():
    harness = Harness()
    try:
        yield harness
    finally:
        harness.proof.close()


def fire(native):
    """Send the control's action as a user interaction would."""
    native.sendAction_to_(native.action(), native.target())


def assert_disposed(harness, node, native):
    harness.unmount(node)
    assert id(native) not in harness.engine.controllers
    assert id(native) not in harness.engine.objects
    assert not any(key[0] == id(native) for key in harness.engine.connections)
    if native.respondsToSelector_('target'):
        assert native.target() is None


def test_demo_kinds_are_cataloged_with_documented_setterless_props():
    from pyrolyze_appkit._proof_manifest import DEMO_KIND_NAMES, proof_signatures, proof_specs
    from pyrolyze_appkit.generated_library import AppKitUiLibrary
    from pyrolyze_appkit.native_host import _VALUE_PROPS
    from pyrolyze_appkit.native_kinds import KIND_CONTROLLERS

    assert DEMO_KIND_NAMES == DEMO_KINDS == set(KIND_CONTROLLERS)
    specs = proof_specs()
    for kind in DEMO_KINDS:
        spec = specs[kind]
        controller = KIND_CONTROLLERS[kind]
        role_props = set(spec.props) - {'motion', 'background', 'frame', 'min_width', 'max_width', 'min_height', 'max_height'}
        assert role_props == set(controller.defaults), kind
        assert all(spec.props[name].setter_kind is None and spec.props[name].doc for name in role_props)
        assert _VALUE_PROPS.get(kind) == controller.value_prop, kind
        assert AppKitUiLibrary.WIDGET_SPECS[kind] == spec
        assert tuple(proof_signatures()[kind].parameters)[-2:] == ('on_mount', 'on_unmount')
    assert specs['box'].mount_points['views'].max_children == 1


def test_button_enabled_updates_in_place(harness):
    node = harness.mount('button', title='Save', enabled=False)
    native = node.mountable
    assert not native.isEnabled()
    harness.update(node, 'button', title='Save', enabled=True)
    assert node.mountable is native and native.isEnabled()


def test_paragraph_wraps_styles_and_updates_in_place(harness):
    import AppKit

    node = harness.mount('paragraph', value='A long note', style='display', alignment='right',
                         color='#FF000080', wrap_width=120.0)
    native = node.mountable
    assert native.stringValue() == 'A long note'
    assert not native.isEditable() and not native.isBezeled() and native.cell().wraps()
    assert native.alignment() == AppKit.NSTextAlignmentRight
    assert native.preferredMaxLayoutWidth() == 120.0
    assert native.font().pointSize() == 26
    assert round(native.textColor().alphaComponent(), 2) == 0.5
    harness.update(node, 'paragraph', value='Changed', style='body', alignment='center', color=None)
    assert node.mountable is native
    assert native.stringValue() == 'Changed'
    assert native.alignment() == AppKit.NSTextAlignmentCenter
    assert native.textColor() == AppKit.NSColor.labelColor()
    assert_disposed(harness, node, native)


def test_progress_switches_between_indeterminate_and_value(harness):
    import AppKit

    node = harness.mount('progress', style='spinner')
    native = node.mountable
    assert native.isIndeterminate()
    assert native.style() == AppKit.NSProgressIndicatorStyleSpinning
    harness.update(node, 'progress', style='bar', value=40.0, max_value=80.0)
    assert node.mountable is native
    assert not native.isIndeterminate()
    assert (native.doubleValue(), native.maxValue()) == (40.0, 80.0)
    assert_disposed(harness, node, native)


def test_popup_items_selection_event_and_reassert(harness):
    picked = []
    node = harness.mount('popup', items=('Sydney', 'Paris', 'Tokyo'), selected='Paris', on_select=picked.append)
    native = node.mountable
    assert list(native.itemTitles()) == ['Sydney', 'Paris', 'Tokyo']
    assert native.titleOfSelectedItem() == 'Paris'
    native.selectItemAtIndex_(2)
    fire(native)
    assert picked == ['Tokyo']
    # The handler changed no state: the declared selection is written back.
    harness.update(node, 'popup', items=('Sydney', 'Paris', 'Tokyo'), selected='Paris', on_select=picked.append)
    assert native.titleOfSelectedItem() == 'Paris'
    harness.update(node, 'popup', items=('Tokyo', 'Paris'), selected='Paris', on_select=picked.append)
    assert node.mountable is native
    assert list(native.itemTitles()) == ['Tokyo', 'Paris']
    assert native.titleOfSelectedItem() == 'Paris'
    harness.update(node, 'popup', items=('Tokyo', 'Paris'), selected=None, enabled=False)
    assert native.titleOfSelectedItem() is None and not native.isEnabled()
    with pytest.raises(ValueError, match='unique'):
        harness.update(node, 'popup', items=('A', 'A'))
    assert_disposed(harness, node, native)


def test_popup_rejects_bad_values_before_any_change(harness):
    with pytest.raises(TypeError, match='popup items'):
        harness.mount('popup', items='Sydney')
    with pytest.raises(ValueError, match='level style'):
        harness.mount('level', style='stars')


def test_segmented_labels_selection_and_event(harness):
    chosen = []
    node = harness.mount('segmented', labels=('Clock', 'Calc'), selected=1, on_select=chosen.append)
    native = node.mountable
    assert native.segmentCount() == 2 and native.labelForSegment_(0) == 'Clock'
    assert native.selectedSegment() == 1
    native.setSelectedSegment_(0)
    fire(native)
    assert chosen == [0]
    harness.update(node, 'segmented', labels=('Clock', 'Calc', 'Weather'), selected=2, on_select=chosen.append)
    assert node.mountable is native
    assert native.segmentCount() == 3 and native.selectedSegment() == 2
    harness.update(node, 'segmented', selected=None)
    assert native.selectedSegment() == -1
    assert_disposed(harness, node, native)


def test_switch_checked_event_and_reassert(harness):
    import AppKit

    toggled = []
    node = harness.mount('switch', checked=True, on_toggle=toggled.append)
    native = node.mountable
    assert native.state() == AppKit.NSControlStateValueOn
    native.setState_(AppKit.NSControlStateValueOff)
    fire(native)
    assert toggled == [False] and type(toggled[0]) is bool
    harness.update(node, 'switch', checked=True, on_toggle=toggled.append)
    assert native.state() == AppKit.NSControlStateValueOn
    assert_disposed(harness, node, native)


@pytest.mark.parametrize('kind, extra, read', (
    ('slider', {'circular': True, 'tick_marks': 8}, lambda n: n.sliderType()),
    ('stepper', {'increment': 5.0, 'wraps': True}, lambda n: (n.increment(), n.valueWraps())),
    ('level', {'style': 'rating', 'editable': True, 'warning': 2.0, 'critical': 4.0},
     lambda n: (n.levelIndicatorStyle(), n.isEditable(), n.warningValue(), n.criticalValue())),
))
def test_range_kinds_bounds_value_and_event(harness, kind, extra, read):
    import AppKit

    changes = []
    node = harness.mount(kind, min_value=0.0, max_value=360.0 if kind != 'level' else 5.0, value=3.0,
                         on_change=changes.append, **extra)
    native = node.mountable
    assert native.doubleValue() == 3.0
    expected = {
        'slider': AppKit.NSSliderTypeCircular,
        'stepper': (5.0, True),
        'level': (AppKit.NSLevelIndicatorStyleRating, True, 2.0, 4.0),
    }[kind]
    assert read(native) == expected
    native.setDoubleValue_(4.0)
    fire(native)
    assert changes == [4.0]
    harness.update(node, kind, value=2.0, max_value=4.0, on_change=changes.append)
    assert node.mountable is native
    assert (native.doubleValue(), native.maxValue()) == (2.0, 4.0)
    assert_disposed(harness, node, native)


def test_slider_vertical_snap_and_linear(harness):
    import AppKit

    node = harness.mount('slider', vertical=True, snap=True, tick_marks=5)
    native = node.mountable
    assert native.isVertical() and native.allowsTickMarkValuesOnly() and native.numberOfTickMarks() == 5
    assert native.sliderType() == AppKit.NSSliderTypeLinear
    harness.update(node, 'slider', vertical=False, snap=False)
    assert not native.isVertical() and not native.allowsTickMarkValuesOnly()


def test_date_picker_style_value_and_event(harness):
    import AppKit
    from Foundation import NSDate

    changes = []
    first = datetime(2026, 12, 24, 21, 30)
    node = harness.mount('date_picker', style='graphical', elements='datetime', value=first,
                         on_change=changes.append)
    native = node.mountable
    assert native.datePickerStyle() == AppKit.NSDatePickerStyleClockAndCalendar
    assert native.dateValue().timeIntervalSince1970() == first.timestamp()
    later = datetime(2027, 1, 1, 0, 15)
    native.setDateValue_(NSDate.dateWithTimeIntervalSince1970_(later.timestamp()))
    fire(native)
    assert changes == [later]
    harness.update(node, 'date_picker', style='textual', elements='date', value=first, on_change=changes.append)
    assert node.mountable is native
    assert native.datePickerStyle() == AppKit.NSDatePickerStyleTextField
    assert native.datePickerElements() == AppKit.NSDatePickerElementFlagYearMonthDay
    assert native.dateValue().timeIntervalSince1970() == first.timestamp()
    assert_disposed(harness, node, native)


def test_color_well_color_event_and_deactivation(harness):
    from pyrolyze_appkit.native_kinds import color_hex, parse_color

    changes = []
    node = harness.mount('color_well', color='#FF3300', on_change=changes.append)
    native = node.mountable
    assert color_hex(native.color()) == '#FF3300'
    native.setColor_(parse_color('#0080FF'))
    fire(native)
    assert changes == ['#0080FF']
    harness.update(node, 'color_well', color='#112233', on_change=changes.append)
    assert node.mountable is native and color_hex(native.color()) == '#112233'
    assert_disposed(harness, node, native)
    assert not native.isActive()


def test_path_control_path_style_and_event(harness):
    import AppKit

    selected = []
    node = harness.mount('path_control', path='/Library/Fonts', on_select=selected.append)
    native = node.mountable
    assert native.URL().path() == '/Library/Fonts'
    fire(native)
    assert selected == ['/Library/Fonts']
    harness.update(node, 'path_control', path='/Library', style='popup', on_select=selected.append)
    assert node.mountable is native
    assert native.URL().path() == '/Library' and native.pathStyle() == AppKit.NSPathStylePopUp
    harness.update(node, 'path_control', path='')
    assert native.URL() is None
    assert_disposed(harness, node, native)


def test_token_field_tokens_event_and_reassert(harness):
    changes = []
    node = harness.mount('token_field', tokens=('M31', 'M42'), placeholder='Targets', on_change=changes.append)
    native = node.mountable
    assert list(native.objectValue()) == ['M31', 'M42']
    assert native.placeholderString() == 'Targets'
    native.setObjectValue_(['M31', 'M42', 'Saturn'])
    fire(native)
    assert changes == [('M31', 'M42', 'Saturn')]
    harness.update(node, 'token_field', tokens=('M31', 'M42'), on_change=changes.append)
    assert list(native.objectValue()) == ['M31', 'M42']
    assert_disposed(harness, node, native)


def test_removed_handler_stops_delivery_and_writes_stay_silent(harness):
    import AppKit

    changes = []
    node = harness.mount('slider', value=1.0, on_change=changes.append)
    native = node.mountable
    harness.update(node, 'slider', value=50.0, on_change=changes.append)
    assert changes == []
    harness.update(node, 'slider', on_change=None)
    native.setDoubleValue_(9.0)
    fire(native)
    assert changes == []
    assert native.target() is not None and native.action() == 'activate:'
    assert isinstance(native, AppKit.NSSlider)
