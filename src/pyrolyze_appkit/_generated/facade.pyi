from __future__ import annotations
from typing import Any, ClassVar
from frozendict import frozendict
from pyrolyze.api import MISSING, MissingType, MountSelector, PyrolyzeHandler, UIElement, call_native, pyrolyze, ui_interface
from pyrolyze.backends.model import (
    AccessorKind, ChildPolicy, EventPayloadPolicy, MountMutationPolicy, MountParamSpec,
    MountPointSpec, MountReplayKind, PropMode, TypeRef, UiEventSpec,
    UiInterface, UiInterfaceEntry, UiLifecycleSpec, UiParamSpec, UiPropSpec, UiWidgetSpec,
)
from collections.abc import Mapping

class AppKitA1UiLibrary:
    ROOT_MODULE: ClassVar[str]
    UI_INTERFACE: ClassVar[UiInterface]
    WIDGET_SPECS: ClassVar[Mapping[str, UiWidgetSpec]]
    class mounts:
        views = MountSelector.named('views')
    @classmethod
    def button(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        title: str | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_click: PyrolyzeHandler[[], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for button.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
        """
        ...

    @classmethod
    def column(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        spacing: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for column.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.

        Child parameters, AK.mounts.views(...):
            stretch: Weight of the free space along the stack axis, shared among
                siblings with a positive weight; 0 or None means not weighted.
            hugging: 1 to 1000: how strongly the child resists growing beyond its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            compression: 1 to 1000: how strongly the child resists shrinking below its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            spacing_after: Points of space between this child and the next. None leaves
                it unmanaged.
            visibility: 0 to 1000: how readily the stack detaches the child when space
                runs out; 1000 never detaches and 0 is always detached; see
                VisibilityPriority. None leaves it unmanaged.
        """
        ...

    @classmethod
    def label(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: str | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for label.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
        """
        ...

    @classmethod
    def row(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        spacing: float | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for row.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.

        Child parameters, AK.mounts.views(...):
            stretch: Weight of the free space along the stack axis, shared among
                siblings with a positive weight; 0 or None means not weighted.
            hugging: 1 to 1000: how strongly the child resists growing beyond its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            compression: 1 to 1000: how strongly the child resists shrinking below its
                natural size along the stack axis; see LayoutPriority. None leaves it
                unmanaged.
            spacing_after: Points of space between this child and the next. None leaves
                it unmanaged.
            visibility: 0 to 1000: how readily the stack detaches the child when space
                runs out; 1000 never detaches and 0 is always detached; see
                VisibilityPriority. None leaves it unmanaged.
        """
        ...

    @classmethod
    def text(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        value: str | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_edit: PyrolyzeHandler[[str], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for text.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
        """
        ...

    @classmethod
    def toggle(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        title: str | MissingType = MISSING,
        checked: bool | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_toggle: PyrolyzeHandler[[bool], None] | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for toggle.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
        """
        ...

    @classmethod
    def view(
        cls,
        *,
        frame: tuple | MissingType = MISSING,
        min_width: float | None | MissingType = MISSING,
        max_width: float | None | MissingType = MISSING,
        min_height: float | None | MissingType = MISSING,
        max_height: float | None | MissingType = MISSING,
        on_mount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
        on_unmount: PyrolyzeHandler[[Any], None] | None | MissingType = MISSING,
    ):
        """Argument notes for view.

        Props:
            min_width: Minimum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_width: Maximum width in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            min_height: Minimum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
            max_height: Maximum height in points. Takes effect only while the view is
                arranged in a row or column; elsewhere it is recorded but has no effect.
                None removes the constraint.
        """
        ...
