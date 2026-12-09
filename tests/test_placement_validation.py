import math
import os
from pathlib import Path
import subprocess
import sys

import pytest

from pyrolyze_appkit.placement import (
    SIZE_PROPS,
    VIEWS_PARAMS,
    merge_size_props,
    validate_views_params,
)


def _reject(values, child_kind="label"):
    with pytest.raises(ValueError) as info:
        validate_views_params(values, child_kind=child_kind)
    return str(info.value)


def test_names():
    assert VIEWS_PARAMS == ("stretch", "hugging", "compression", "spacing_after", "visibility")
    assert SIZE_PROPS == ("min_width", "max_width", "min_height", "max_height")


def test_empty_and_none_values_are_valid():
    validate_views_params({}, child_kind="label")
    validate_views_params({name: None for name in VIEWS_PARAMS}, child_kind="label")


def test_unknown_names_are_ignored():
    validate_views_params({"weight": "anything"}, child_kind="label")


@pytest.mark.parametrize(
    "name, value",
    [
        ("stretch", 0),
        ("stretch", 1),
        ("stretch", 7),
        ("hugging", 1),
        ("hugging", 1.0),
        ("hugging", 1000),
        ("hugging", 999.5),
        ("compression", 1),
        ("compression", 1000.0),
        ("spacing_after", 0),
        ("spacing_after", 0.0),
        ("spacing_after", 12.5),
        ("visibility", 0),
        ("visibility", 0.0),
        ("visibility", 1000),
        ("visibility", 1000.0),
    ],
)
def test_values_inside_bounds_are_accepted(name, value):
    validate_views_params({name: value}, child_kind="label")


@pytest.mark.parametrize(
    "name, value, message",
    [
        ("stretch", -1, "views mount parameter 'stretch' must be an integer of 0 or more, got -1 (child kind 'label')"),
        ("hugging", 0, "views mount parameter 'hugging' must be between 1 and 1000, got 0 (child kind 'label')"),
        ("hugging", 0.999, "views mount parameter 'hugging' must be between 1 and 1000, got 0.999 (child kind 'label')"),
        ("hugging", 1000.001, "views mount parameter 'hugging' must be between 1 and 1000, got 1000.001 (child kind 'label')"),
        ("hugging", 1001, "views mount parameter 'hugging' must be between 1 and 1000, got 1001 (child kind 'label')"),
        ("compression", 0, "views mount parameter 'compression' must be between 1 and 1000, got 0 (child kind 'label')"),
        ("compression", 1001, "views mount parameter 'compression' must be between 1 and 1000, got 1001 (child kind 'label')"),
        ("spacing_after", -1, "views mount parameter 'spacing_after' must be a finite number of 0 or more, got -1 (child kind 'label')"),
        ("spacing_after", -0.001, "views mount parameter 'spacing_after' must be a finite number of 0 or more, got -0.001 (child kind 'label')"),
        ("visibility", -1, "views mount parameter 'visibility' must be between 0 and 1000, got -1 (child kind 'label')"),
        ("visibility", -0.001, "views mount parameter 'visibility' must be between 0 and 1000, got -0.001 (child kind 'label')"),
        ("visibility", 1000.001, "views mount parameter 'visibility' must be between 0 and 1000, got 1000.001 (child kind 'label')"),
    ],
)
def test_values_outside_bounds_are_rejected_with_exact_message(name, value, message):
    assert _reject({name: value}) == message


def test_message_names_text_child_kind():
    assert _reject({"hugging": 0}, child_kind="text") == (
        "views mount parameter 'hugging' must be between 1 and 1000, got 0 (child kind 'text')"
    )
    assert _reject({"stretch": 1.5}, child_kind="text") == (
        "views mount parameter 'stretch' must be an integer of 0 or more, got 1.5 (child kind 'text')"
    )


@pytest.mark.parametrize("name", ["stretch", "hugging", "compression", "spacing_after", "visibility"])
@pytest.mark.parametrize("value", [True, False])
def test_bool_is_rejected_for_every_parameter(name, value):
    message = _reject({name: value})
    assert message == (
        f"views mount parameter {name!r} must not be a bool, got {value!r} (child kind 'label')"
    )


@pytest.mark.parametrize("value", [1.0, 0.0, 2.5])
def test_float_stretch_is_rejected(value):
    assert _reject({"stretch": value}) == (
        f"views mount parameter 'stretch' must be an integer of 0 or more, got {value!r} (child kind 'label')"
    )


@pytest.mark.parametrize("name", ["hugging", "compression", "spacing_after", "visibility"])
@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_numbers_are_rejected(name, value):
    assert _reject({name: value}) == (
        f"views mount parameter {name!r} must be a finite number, got {value!r} (child kind 'label')"
    )


@pytest.mark.parametrize("value", [math.nan, math.inf])
def test_non_finite_stretch_is_rejected(value):
    assert _reject({"stretch": value}) == (
        f"views mount parameter 'stretch' must be an integer of 0 or more, got {value!r} (child kind 'label')"
    )


@pytest.mark.parametrize("name", ["stretch", "hugging", "compression", "spacing_after", "visibility"])
@pytest.mark.parametrize("value", ["5", object(), [1]])
def test_non_numbers_are_rejected(name, value):
    message = _reject({name: value})
    assert message.startswith(f"views mount parameter {name!r} must be ")
    assert f"got {value!r} (child kind 'label')" in message


def test_first_bad_value_in_parameter_order_is_reported():
    message = _reject({"visibility": -1, "hugging": 0})
    assert "'hugging'" in message


# --- size props -------------------------------------------------------------


def _reject_size(current, changes):
    with pytest.raises(ValueError) as info:
        merge_size_props(current, changes)
    return str(info.value)


def test_merge_sets_and_returns_new_dict():
    current = {"min_width": 10.0}
    merged = merge_size_props(current, {"max_width": 20})
    assert merged == {"min_width": 10.0, "max_width": 20.0}
    assert current == {"min_width": 10.0}
    assert merged is not current


def test_merge_values_are_floats():
    merged = merge_size_props({}, {"min_height": 5})
    assert type(merged["min_height"]) is float


def test_none_removes_a_prop():
    current = {"min_width": 10.0, "max_width": 20.0}
    assert merge_size_props(current, {"max_width": None}) == {"min_width": 10.0}
    assert current == {"min_width": 10.0, "max_width": 20.0}


def test_none_for_an_unset_prop_is_harmless():
    assert merge_size_props({}, {"min_height": None}) == {}


def test_equal_min_and_max_are_allowed():
    assert merge_size_props({}, {"min_width": 46, "max_width": 46}) == {
        "min_width": 46.0,
        "max_width": 46.0,
    }
    assert merge_size_props({}, {"min_height": 0, "max_height": 0}) == {
        "min_height": 0.0,
        "max_height": 0.0,
    }


@pytest.mark.parametrize("name", ["min_width", "max_width", "min_height", "max_height"])
def test_negative_size_is_rejected(name):
    assert _reject_size({}, {name: -1}) == (
        f"size prop {name!r} must be a finite number of 0 or more, got -1"
    )


@pytest.mark.parametrize("name", ["min_width", "max_height"])
@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_non_finite_size_is_rejected(name, value):
    assert _reject_size({}, {name: value}) == (
        f"size prop {name!r} must be a finite number of 0 or more, got {value!r}"
    )


@pytest.mark.parametrize("name", ["min_width", "max_height"])
@pytest.mark.parametrize("value", [True, False])
def test_bool_size_is_rejected(name, value):
    assert _reject_size({}, {name: value}) == (
        f"size prop {name!r} must not be a bool, got {value!r}"
    )


def test_non_number_size_is_rejected():
    assert _reject_size({}, {"min_width": "10"}) == (
        "size prop 'min_width' must be a finite number of 0 or more, got '10'"
    )


def test_unknown_size_key_is_rejected():
    assert _reject_size({}, {"width": 10}) == (
        "'width' is not a size prop; expected one of min_width, max_width, min_height, max_height"
    )


def test_min_greater_than_max_width_is_rejected():
    assert _reject_size({}, {"min_width": 101, "max_width": 100}) == (
        "size prop 'min_width' (101.0) must not be greater than 'max_width' (100.0)"
    )


def test_min_greater_than_max_height_is_rejected():
    assert _reject_size({}, {"min_height": 30, "max_height": 29.5}) == (
        "size prop 'min_height' (30.0) must not be greater than 'max_height' (29.5)"
    )


def test_sparse_update_validates_the_merged_set():
    current = {"min_width": 50.0, "max_width": 100.0}
    assert _reject_size(current, {"min_width": 150}) == (
        "size prop 'min_width' (150.0) must not be greater than 'max_width' (100.0)"
    )
    assert current == {"min_width": 50.0, "max_width": 100.0}


def test_sparse_update_lowering_max_below_current_min_is_rejected():
    current = {"min_height": 50.0}
    assert _reject_size(current, {"max_height": 10}) == (
        "size prop 'min_height' (50.0) must not be greater than 'max_height' (10.0)"
    )
    assert current == {"min_height": 50.0}


def test_axes_are_independent():
    merged = merge_size_props({}, {"min_width": 200, "max_height": 10})
    assert merged == {"min_width": 200.0, "max_height": 10.0}


def test_removing_the_conflicting_bound_makes_the_set_valid():
    current = {"min_width": 50.0, "max_width": 100.0}
    assert merge_size_props(current, {"min_width": 150, "max_width": None}) == {
        "min_width": 150.0
    }


# --- import boundary --------------------------------------------------------


def test_fresh_process_import_of_placement_stays_native_cold():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import pyrolyze_appkit.placement; "
            "assert not ({'AppKit', 'Cocoa', 'objc'} & set(sys.modules)), "
            "sorted({'AppKit', 'Cocoa', 'objc'} & set(sys.modules))",
        ],
        env={**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


@pytest.mark.parametrize("name", ["hugging", "compression", "spacing_after", "visibility"])
def test_int_too_large_for_float_is_rejected_as_value_error(name):
    assert "must be" in _reject({name: 10**400})


def test_size_prop_int_too_large_for_float_is_value_error():
    with pytest.raises(ValueError):
        merge_size_props({}, {"min_width": 10**400})
