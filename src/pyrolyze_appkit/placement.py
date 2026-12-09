"""Pure validation for AppKit stack parameters and size props.

This module imports nothing from AppKit or PyObjC. Later native code works
only through objects passed in, so ordinary imports stay native-cold.
"""

from collections.abc import Mapping
import math


VIEWS_PARAMS = ("stretch", "hugging", "compression", "spacing_after", "visibility")
SIZE_PROPS = ("min_width", "max_width", "min_height", "max_height")

# Parameter name -> (low, high) inclusive range for the number parameters.
_RANGES = {
    "hugging": (1, 1000),
    "compression": (1, 1000),
    "visibility": (0, 1000),
}

_AXES = (("min_width", "max_width"), ("min_height", "max_height"))


def _is_finite_number(value):
    """True for a non-bool int, or a finite float."""
    if isinstance(value, bool):
        return False
    if isinstance(value, int):
        try:
            return math.isfinite(float(value))
        except OverflowError:
            return False
    return isinstance(value, float) and math.isfinite(value)


def _views_error(name, rule, value, child_kind):
    return ValueError(
        f"views mount parameter {name!r} {rule}, got {value!r} (child kind {child_kind!r})"
    )


def _check_views_param(name, value, child_kind):
    if isinstance(value, bool):
        raise _views_error(name, "must not be a bool", value, child_kind)
    if name == "stretch":
        if not isinstance(value, int) or value < 0:
            raise _views_error(name, "must be an integer of 0 or more", value, child_kind)
        return
    if isinstance(value, float) and not math.isfinite(value):
        raise _views_error(name, "must be a finite number", value, child_kind)
    if name == "spacing_after":
        if not _is_finite_number(value) or value < 0:
            raise _views_error(name, "must be a finite number of 0 or more", value, child_kind)
        return
    low, high = _RANGES[name]
    if not _is_finite_number(value) or not low <= value <= high:
        raise _views_error(name, f"must be between {low} and {high}", value, child_kind)


def validate_views_params(values: Mapping[str, object], *, child_kind: str) -> None:
    """Check the `views` mount parameters of one stack child.

    `None`, or a missing name, is always valid. Every parameter rejects `bool`.
    Names that are not in `VIEWS_PARAMS` are ignored here: core's selector
    check already rejects names the mount point does not declare. Parameters
    are checked in `VIEWS_PARAMS` order, and the first bad one raises
    `ValueError` naming the parameter, the value and `child_kind`.
    """
    for name in VIEWS_PARAMS:
        value = values.get(name)
        if value is None:
            continue
        _check_views_param(name, value, child_kind)


def _check_size_value(name, value):
    if isinstance(value, bool):
        raise ValueError(f"size prop {name!r} must not be a bool, got {value!r}")
    if not _is_finite_number(value) or value < 0:
        raise ValueError(
            f"size prop {name!r} must be a finite number of 0 or more, got {value!r}"
        )
    return float(value)


def merge_size_props(
    current: Mapping[str, float], changes: Mapping[str, object]
) -> dict[str, float]:
    """Merge sparse size prop changes into `current` and validate the result.

    A change of `None` removes that prop. Any other value must be a non-bool
    finite number of 0 or more, stored as a float. A key that is not in
    `SIZE_PROPS` raises `ValueError`; callers pass only size props. The merged
    set is checked so that a minimum is never greater than the maximum on the
    same axis. Neither input is mutated; the merged set is a new dict.
    """
    merged = dict(current)
    for name, value in changes.items():
        if name not in SIZE_PROPS:
            raise ValueError(
                f"{name!r} is not a size prop; expected one of {', '.join(SIZE_PROPS)}"
            )
        if value is None:
            merged.pop(name, None)
            continue
        merged[name] = _check_size_value(name, value)
    for low_name, high_name in _AXES:
        low = merged.get(low_name)
        high = merged.get(high_name)
        if low is not None and high is not None and low > high:
            raise ValueError(
                f"size prop {low_name!r} ({low!r}) must not be greater than "
                f"{high_name!r} ({high!r})"
            )
    return merged
