import importlib.util
from functools import lru_cache
from pathlib import Path
import sys
from threading import Thread

import pytest


pytestmark = pytest.mark.skipif(sys.platform != 'darwin', reason='native Grip AppKit demo')


@lru_cache(maxsize=1)
def _module():
    path = Path('examples/grip_appkit_demo.py')
    spec = importlib.util.spec_from_file_location('grip_appkit_demo_runner', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _nodes(node):
    yield node
    for child in node.child_nodes:
        yield from _nodes(child)


def test_compiled_grip_appkit_demo_interactions_and_worker_updates():
    module = _module()
    posted = []
    host = module.GripAppKitDemo(post=posted.append, mock=True)

    def drain():
        while posted:
            posted.pop(0)()

    def click(title):
        button = next(node.mountable for node in _nodes(host.node)
                      if node.spec.kind == 'button' and node.mountable.title() == title)
        button.target().activate_(button)
        drain()

    def labels():
        return [str(node.mountable.stringValue()) for node in _nodes(host.node)
                if node.spec.kind == 'label']

    try:
        for kind in (module.AppKit.NSWindowCloseButton, module.AppKit.NSWindowMiniaturizeButton):
            assert host.window.standardWindowButton_(kind).isEnabled()
        tabs = host.node.child_nodes[0].child_nodes[0]
        assert tabs.mountable.orientation() == module.AppKit.NSUserInterfaceLayoutOrientationHorizontal
        positions = [node.mountable.frame().origin.x for node in tabs.child_nodes]
        assert positions == sorted(set(positions))
        click('+')
        assert host.runtime.get_count() == 2
        assert any('2' in value for value in labels())
        click('Calculator')
        click('7')
        click('8')
        assert host.runtime.get_calc_display() == '78'
        assert '78' in labels()
        click('C')
        assert host.runtime.get_calc_display() == '0'
        click('Counter')
        previous_count = host.runtime.get_count()
        worker = Thread(target=host.runtime.increment_count)
        worker.start()
        worker.join()
        drain()
        assert host.runtime.get_count() == previous_count + 1
        assert f'Count: {previous_count + 1}' in labels()
        click('Weather')
        host.boundary.run(lambda: host.runtime.set_weather_location('A', 'Paris'))
        drain()
        assert host.runtime.get_weather_location('A') == 'Paris'
        assert 'Paris' in host.context.committed_ui()[0].__repr__()
        assert not host.boundary.errors
    finally:
        host.close()
        drain()
    assert host.node is None
    assert host.engine.connections == {}
    assert host.engine.objects == {}


def test_exit_button_retires_host_with_worker_notification_pending():
    module = _module()
    posted = []
    host = module.GripAppKitDemo(post=posted.append, mock=True)
    button = next(node.mountable for node in _nodes(host.node)
                  if node.spec.kind == 'button' and node.mountable.title() == 'Exit')
    worker = Thread(target=host.runtime.increment_count)
    worker.start()
    worker.join()
    assert posted
    try:
        button.target().activate_(button)
        while posted:
            posted.pop(0)()
        assert host._stopped
        assert host.node is None
        assert host.engine.connections == {}
        assert host.engine.objects == {}
        assert not host.boundary.errors
    finally:
        host.close()
