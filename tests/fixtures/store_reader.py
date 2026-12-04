from pyrolyze.api import UIElement, call_native, pyrolyze, slotted


@pyrolyze
def reader(show, read, pause):
    if show:
        value = slotted(read)
        call_native(UIElement)(kind='text', props={'value': value})
    pause()
