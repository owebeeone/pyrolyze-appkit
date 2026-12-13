from __future__ import annotations

from typing import Any
from pyrolyze import motion as _motion

from pyrolyze.api import MISSING, MissingType, UIElement, PyrolyzeHandler, call_native, pyrolyze


@pyrolyze
def view(*, frame: tuple | MissingType = MISSING,
         min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
         min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
         motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
         background: str | None | MissingType = MISSING,
         on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
         on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='view', props={'frame': frame, 'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def grid(*, frame: tuple | MissingType = MISSING, columns: int | MissingType = MISSING, spacing: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
        motion: _motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='grid', props={'frame': frame, 'columns': columns, 'spacing': spacing,
                                               'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def row(*, frame: tuple | MissingType = MISSING, spacing: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
        motion: _motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
        background: str | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='row', props={'frame': frame, 'spacing': spacing,
                                               'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def column(*, frame: tuple | MissingType = MISSING, spacing: float | MissingType = MISSING,
           min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
           min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
           motion: _motion.LayoutMotion | _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
           background: str | None | MissingType = MISSING,
           on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
           on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='column', props={'frame': frame, 'spacing': spacing,
                                               'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def button(*, frame: tuple | MissingType = MISSING, title: str | MissingType = MISSING,
           enabled: bool | MissingType = MISSING,
           min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
           min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
           motion: _motion.ButtonMotion | _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
           background: str | None | MissingType = MISSING,
           on_click: PyrolyzeHandler[[], None] | None | MissingType = MISSING,
           on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
           on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='button', props={'frame': frame, 'title': title, 'enabled': enabled,
                                               'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_click': on_click,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def toggle(*, frame: tuple | MissingType = MISSING, title: str | MissingType = MISSING,
           checked: bool | MissingType = MISSING,
           min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
           min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
           motion: _motion.ButtonMotion | _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
           background: str | None | MissingType = MISSING,
           on_toggle: PyrolyzeHandler[[bool], None] | None | MissingType = MISSING,
           on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
           on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='toggle', props={'frame': frame, 'title': title,
                                               'checked': checked, 'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_toggle': on_toggle,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def label(*, frame: tuple | MissingType = MISSING, value: str | MissingType = MISSING,
          min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
          min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
          motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
          background: str | None | MissingType = MISSING,
          on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
          on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='label', props={'frame': frame, 'value': value,
                                               'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


@pyrolyze
def text(*, frame: tuple | MissingType = MISSING, value: str | MissingType = MISSING,
         min_width: float | None | MissingType = MISSING, max_width: float | None | MissingType = MISSING,
         min_height: float | None | MissingType = MISSING, max_height: float | None | MissingType = MISSING,
         motion: _motion.BackgroundMotion | _motion.Motion | MissingType = MISSING,
         background: str | None | MissingType = MISSING,
         on_edit: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
         on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
         on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING):
    call_native(UIElement)(kind='text', props={'frame': frame, 'value': value,
                                               'min_width': min_width, 'max_width': max_width,
                                               'min_height': min_height, 'max_height': max_height,
                                               'motion': motion, 'background': background,
                                               'on_edit': on_edit,
                                               'on_mount': on_mount, 'on_unmount': on_unmount})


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
