#@pyrolyze
"""The file compare layout from the design's Author View.

Two editors share the row's width equally; a 46-point gutter between them
keeps its width. ``app`` is a test driver around ``compare``: it holds the
editor texts in state so a test can rerender with new text.
"""
from pyrolyze.api import mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as AK


GUTTER_WIDTH = 46


@pyrolyze
def editor(value) -> None:
    AK.text(value=value)


@pyrolyze
def gutter() -> None:
    AK.view(min_width=GUTTER_WIDTH, max_width=GUTTER_WIDTH)


@pyrolyze
def compare(left, right) -> None:
    with AK.row(spacing=0):
        with mount(AK.mounts.views(stretch=1)):
            editor(left)
        gutter()
        with mount(AK.mounts.views(stretch=1)):
            editor(right)


@pyrolyze
def app(ctrl) -> None:
    texts, set_texts = use_state(ctrl["initial"])
    ctrl["set"] = set_texts
    left, right = texts
    compare(left, right)
