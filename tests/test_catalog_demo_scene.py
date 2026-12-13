"""Native tests of the code view and box kinds, and a compiled demo-kind scene."""

import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

from test_catalog_demo_kinds import Harness, assert_disposed, fire

pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='native AppKit')

TEXT = '\n'.join(f'line {number}' for number in range(60))


@pytest.fixture
def harness():
    harness = Harness()
    try:
        yield harness
    finally:
        harness.proof.close()


def code_view(harness, **props):
    node = harness.mount('code_view', frame=((0, 0), (320, 120)), **props)
    return node, node.mountable, harness.engine.controllers[id(node.mountable)]


def test_code_view_text_font_highlights_and_scroll_props(harness):
    node, native, controller = code_view(harness, value=TEXT, font_size=14.0,
                                         highlights=((2, 4, '#36A07140'), (7, 7, '#BB5757')))
    text = native.documentView()
    assert str(text.string()) == TEXT
    assert text.font().pointSize() == 14 and text.font().isFixedPitch()
    assert text.isEditable() and not text.isRichText()
    first, marker = controller.bands()
    line_height = first[1] - first[0]
    assert line_height > 0
    assert marker[1] - marker[0] == 2
    harness.update(node, 'code_view', value=TEXT, top_line=30)
    assert node.mountable is native
    assert controller.first_visible_line() == 30
    harness.update(node, 'code_view', value=TEXT, editable=False, highlights=())
    assert not text.isEditable() and controller.bands() == []
    assert_disposed(harness, node, native)
    assert text.delegate() is None


def test_code_view_user_edit_selection_and_scroll_events(harness):
    edits, lines, scrolls = [], [], []
    node, native, controller = code_view(harness, value=TEXT, on_edit=edits.append,
                                         on_select_line=lines.append, on_scroll=scrolls.append)
    text = native.documentView()
    text.setSelectedRange_((len('line 0\nline 1\nline 2\n'), 0))
    assert lines == [3]
    end = text.string().length()
    text.insertText_replacementRange_('!', (end, 0))
    assert edits == [TEXT + '!']
    clip = native.contentView()
    controller.scroll_to_line(20)
    assert scrolls == [20]
    # Prop writes are silent: a model value and a programmatic top line fire nothing.
    edits.clear(), lines.clear(), scrolls.clear()
    harness.update(node, 'code_view', value='changed\n' + TEXT, top_line=10,
                   on_edit=edits.append, on_select_line=lines.append, on_scroll=scrolls.append)
    assert str(text.string()) == 'changed\n' + TEXT
    assert controller.first_visible_line() == 10
    assert (edits, lines, scrolls) == ([], [], [])
    assert clip.bounds().origin.y > 0
    harness.update(node, 'code_view', on_edit=None)
    text.insertText_replacementRange_('?', (0, 0))
    assert edits == []
    edits.clear(), lines.clear(), scrolls.clear()
    harness.unmount(node)
    controller.scroll_to_line(0)
    text.setSelectedRange_((0, 0))
    assert (edits, lines, scrolls) == ([], [], [])


def test_code_view_keeps_native_draft_when_only_highlights_change(harness):
    node, native, _ = code_view(harness, value='abc')
    text = native.documentView()
    text.insertText_replacementRange_('!', (3, 0))

    harness.update(node, 'code_view', value='abc', highlights=((0, 1, '#FFFFFF'),))

    assert str(text.string()) == 'abc!'
    harness.update(node, 'code_view', value='replacement')
    assert str(text.string()) == 'replacement'


def test_code_view_model_value_replaces_only_the_differing_middle(harness):
    node, native, _ = code_view(harness, value='alpha\nbeta\ngamma\n')
    text = native.documentView()
    text.setSelectedRange_((len('alpha\nbeta\ngam'), 0))
    harness.update(node, 'code_view', value='alpha\nBETA\ngamma\n')
    assert str(text.string()) == 'alpha\nBETA\ngamma\n'
    assert text.selectedRange().location == len('alpha\nBETA\ngam')
    harness.update(node, 'code_view', value='x', editable=False)
    assert str(text.string()) == 'x' and text.selectedRange().location <= 1


def test_code_view_rejects_malformed_highlights(harness):
    with pytest.raises(TypeError, match='highlights'):
        harness.mount('code_view', highlights=((3, 1, '#FFFFFF'),))
    with pytest.raises(ValueError, match='color'):
        harness.mount('code_view', highlights=((1, 3, 'red'),))


def test_box_title_child_placement_and_disposal(harness):
    from pyrolyze.api import UIElement
    import AppKit

    node = harness.mount('box', (UIElement('label', {'value': 'inside'}),), title='Weather')
    box = node.mountable
    label = node.child_nodes[0].mountable
    assert box.title() == 'Weather' and box.titlePosition() == AppKit.NSAtTop
    assert list(box.contentView().subviews()) == [label]
    assert not label.translatesAutoresizingMaskIntoConstraints()
    harness.update(node, 'box', (UIElement('button', {'title': 'swap'}),), title='')
    assert node.mountable is box
    button, = node.child_nodes
    assert box.titlePosition() == AppKit.NSNoTitle
    assert list(box.contentView().subviews()) == [button.mountable]
    assert label.superview() is None
    harness.unmount(node)
    assert button.mountable.superview() is None
    assert not harness.engine.controllers and not harness.engine.objects


def test_box_holds_at_most_one_child(harness):
    from pyrolyze.api import UIElement

    with pytest.raises(ValueError, match='accepts one root only'):
        harness.mount('box', (UIElement('label', {'value': 'a'}), UIElement('label', {'value': 'b'})))


BOX_MOUNTS = {
    'inside': (
        'with AK.box(title="b"):\n'
        '        with mount(AK.mounts.views(stretch=1)):\n'
        '            AK.label(value="x")\n'
    ),
    'around': (
        'with AK.row():\n'
        '        with mount(AK.mounts.views(stretch=1)):\n'
        '            with AK.box(title="b"):\n'
        '                AK.label(value="x")\n'
    ),
}


@pytest.mark.parametrize('case', sorted(BOX_MOUNTS))
def test_box_mount_takes_no_child_parameters(case):
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    source = ('#@pyrolyze\nfrom pyrolyze.api import mount, pyrolyze\n'
              'from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK\n\n'
              '@pyrolyze\ndef app(ctrl):\n    ' + BOX_MOUNTS[case])
    namespace = load_transformed_namespace(source, module_name=f'appkit_box_mount_{case}')
    errors = []

    def mount():
        return mount_root(namespace['app'], {}, post=lambda callback: callback(), report_error=errors.append,
                          content_rect=((0, 0), (300, 200)), title='box mount')

    if case == 'inside':
        with pytest.raises(ValueError, match="Cannot attach child kind 'label' to parent 'box'"):
            mount()
        return
    root = mount()
    try:
        box, = root.view.arrangedSubviews()
        assert box.title() == 'b' and errors == []
    finally:
        root.close()


SCENE = '''
#@pyrolyze
from pyrolyze.api import keyed, mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK

@pyrolyze
def app(ctrl):
    azimuth, set_azimuth = use_state(90.0)
    targets, set_targets = use_state(("M31", "M42"))
    page, set_page = use_state(0)
    ctrl.update(set_azimuth=set_azimuth, set_targets=set_targets, set_page=set_page)
    with AK.column(spacing=8):
        AK.segmented(labels=("Sky", "Notes"), selected=page, on_select=set_page)
        if page == 0:
            with AK.row():
                AK.slider(circular=True, max_value=360.0, value=azimuth, on_change=set_azimuth)
                with mount(AK.mounts.views(stretch=1)):
                    AK.level(style="relevancy", max_value=360.0, value=azimuth)
            AK.token_field(tokens=targets, on_change=set_targets)
            for name in keyed(targets, key=lambda item: item):
                with AK.box(title=name):
                    AK.paragraph(value=f"{name} at azimuth {azimuth:.0f}")
        else:
            with mount(AK.mounts.views(stretch=1)):
                AK.code_view(value="notes", min_height=80.0)
'''


def run_scene():
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze_appkit.native_host import mount_root

    namespace = load_transformed_namespace(SCENE, module_name='appkit_demo_scene')
    ctrl, errors = {}, []
    root = mount_root(namespace['app'], ctrl, post=lambda callback: callback(), report_error=errors.append,
                      content_rect=((0, 0), (480, 400)), title='scene')
    try:
        column = root.view
        segmented, row, tokens, first_box, second_box = column.arrangedSubviews()
        slider, level = row.arrangedSubviews()
        assert level.doubleValue() == slider.doubleValue() == 90.0
        slider.setDoubleValue_(200.0)
        fire(slider)
        # Derived state flows to the retained level and paragraphs in place.
        assert list(column.arrangedSubviews()) == [segmented, row, tokens, first_box, second_box]
        assert level.doubleValue() == 200.0
        paragraph = first_box.contentView().subviews()[0]
        assert paragraph.stringValue() == 'M31 at azimuth 200'
        tokens.setObjectValue_(['M42', 'Saturn'])
        fire(tokens)
        boxes = column.arrangedSubviews()[3:]
        assert [box.title() for box in boxes] == ['M42', 'Saturn']
        assert boxes[0] is second_box
        segmented.setSelectedSegment_(1)
        fire(segmented)
        segmented_now, notes = column.arrangedSubviews()
        assert segmented_now is segmented
        assert str(notes.documentView().string()) == 'notes'
        assert errors == []
    finally:
        root.close()
    assert not root.host.engine.controllers


def test_compiled_scene_flows_derived_state_through_retained_controls():
    run_scene()


def test_compiled_scene_in_direct_mode():
    code = textwrap.dedent('''
        import sys
        sys.path.insert(0, "tests")
        from test_catalog_demo_scene import run_scene
        run_scene()
    ''')
    env = {**os.environ, 'PYROLYZE_RUNTIME_MODE': 'direct',
           'PYTHONPATH': os.pathsep.join((str(Path('src').resolve()), os.environ.get('PYTHONPATH', '')))}
    result = subprocess.run([sys.executable, '-c', code], env=env, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stderr
