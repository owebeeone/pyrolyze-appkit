from __future__ import annotations

from pyrolyze.api import MISSING, MissingType, UIElement, PyrolyzeHandler, call_native, pyrolyze


@pyrolyze
def view(*, frame: tuple | MissingType = MISSING):
    call_native(UIElement)(kind='view', props={'frame': frame})


@pyrolyze
def row(*, frame: tuple | MissingType = MISSING, spacing: float | MissingType = MISSING):
    call_native(UIElement)(kind='row', props={'frame': frame, 'spacing': spacing})


@pyrolyze
def column(*, frame: tuple | MissingType = MISSING, spacing: float | MissingType = MISSING):
    call_native(UIElement)(kind='column', props={'frame': frame, 'spacing': spacing})


@pyrolyze
def button(*, frame: tuple | MissingType = MISSING, title: str | MissingType = MISSING,
           on_click: PyrolyzeHandler[[], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='button', props={'frame': frame, 'title': title, 'on_click': on_click})


@pyrolyze
def toggle(*, frame: tuple | MissingType = MISSING, title: str | MissingType = MISSING,
           checked: bool | MissingType = MISSING,
           on_toggle: PyrolyzeHandler[[bool], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='toggle', props={'frame': frame, 'title': title,
                                               'checked': checked, 'on_toggle': on_toggle})


@pyrolyze
def label(*, frame: tuple | MissingType = MISSING, value: str | MissingType = MISSING):
    call_native(UIElement)(kind='label', props={'frame': frame, 'value': value})


@pyrolyze
def text(*, frame: tuple | MissingType = MISSING, value: str | MissingType = MISSING,
         on_edit: PyrolyzeHandler[[str], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='text', props={'frame': frame, 'value': value, 'on_edit': on_edit})


@pyrolyze
def form(value, reverse, click, edit, checked, change, spacing):
    with view():
        with column(spacing=spacing):
            with row(spacing=spacing):
                if reverse:
                    text(value=value, on_edit=edit)
                button(title=value, on_click=lambda: click(value))
                if not reverse:
                    text(value=value, on_edit=edit)
                toggle(title=value, checked=checked, on_toggle=change)
            label(value=value)
