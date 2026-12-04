"""Small compiler-authored AppKit form used by the standalone host example."""

from pyrolyze.api import pyrolyze
from pyrolyze_appkit.generated_library import AppKitUiLibrary


@pyrolyze
def form(value, click):
    with AppKitUiLibrary.column(spacing=8):
        AppKitUiLibrary.button(title="Click", on_click=lambda: click(value))
        AppKitUiLibrary.label(value=value)
