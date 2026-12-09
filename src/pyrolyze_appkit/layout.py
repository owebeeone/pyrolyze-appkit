"""Named AppKit priorities for stack layout parameters.

AppKit has two separate priority domains. Layout priorities rank Auto Layout
constraints. Visibility priorities decide which stack children stay attached
when space runs out. Each domain gets its own class so a value from one is not
passed where the other belongs by accident of a shared name.

The values are plain floats, not enums. The parameters accept any number in
range, and the native setters take floats. This module imports nothing from
AppKit, so ordinary package imports stay AppKit-free.
"""

__all__ = ('LayoutPriority', 'VisibilityPriority')


class LayoutPriority:
    """Auto Layout priorities (``NSLayoutPriority``).

    Use with the ``hugging`` and ``compression`` parameters of the ``views``
    mount.
    """

    required = 1000.0
    high = 750.0
    drag_cannot_resize_window = 490.0
    low = 250.0


class VisibilityPriority:
    """Stack view visibility priorities (``NSStackViewVisibilityPriority``).

    Use with the ``visibility`` parameter of the ``views`` mount.
    """

    must_hold = 1000.0
    detach_only_if_necessary = 900.0
    not_visible = 0.0
