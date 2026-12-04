#@pyrolyze
"""Authored native Grip demo; the host supplies an ingress-safe store reader.

Entry point: form(runtime, read, on_exit). The bound host reader accepts (grip, ctx)
and returns ExternalStoreRef; authored reads use slotted(read, grip, ctx).
"""

from __future__ import annotations

from datetime import datetime
from functools import partial

from grip_pyrolyze_demo.demo_runtime import DemoRuntime
from pyrolyze.api import keyed, pyrolyze, slotted
from pyrolyze_appkit._generated.facade import AppKitA1UiLibrary as Native


CALCULATOR_ROWS = (
    ("7", "8", "9", "/"),
    ("4", "5", "6", "*"),
    ("1", "2", "3", "-"),
    ("0", "C", "=", "+"),
)


def _metric(value: object, unit: str = "") -> str:
    if value is None or value == "":
        return "-"
    if isinstance(value, float):
        return f"{value:.1f}{unit}"
    return f"{value}{unit}"


def _calculator_callback(runtime: DemoRuntime, key: str):
    # Bind each key now, rather than capturing a shared loop variable.
    if key.isdigit():
        return partial(runtime.press_digit, int(key))
    if key == "C":
        return runtime.press_clear
    if key == "=":
        return runtime.press_equals
    return partial(runtime.press_operator, key)


@pyrolyze
def counter_panel(runtime: DemoRuntime, read) -> None:
    count_value = slotted(read, runtime.grips.COUNT, runtime.main_context)
    current_time = slotted(read, runtime.grips.CURRENT_TIME, runtime.main_context)
    count = int(count_value or 0)

    with Native.column(frame=((0, 0), (220, 712))):
        Native.label(frame=((0, 0), (220, 24)), value="Counter")
        Native.label(frame=((0, 0), (220, 32)), value=f"Count: {count}")
        with Native.row(frame=((0, 0), (220, 36))):
            Native.button(
                frame=((0, 0), (104, 36)),
                title="-",
                on_click=runtime.decrement_count,
            )
            Native.button(
                frame=((0, 0), (104, 36)),
                title="+",
                on_click=runtime.increment_count,
            )
        if isinstance(current_time, datetime) and count % 2 == 0:
            Native.label(
                frame=((0, 0), (220, 24)),
                value=f"Time: {current_time:%H:%M:%S}",
            )
        else:
            Native.label(frame=((0, 0), (220, 24)), value="Count is odd - no time")


@pyrolyze
def calculator_panel(runtime: DemoRuntime, read) -> None:
    display = slotted(read, runtime.grips.CALC_DISPLAY, runtime.main_context)

    with Native.column(frame=((0, 0), (280, 712))):
        Native.label(frame=((0, 0), (280, 24)), value="Calculator")
        Native.label(frame=((0, 0), (280, 32)), value=str(display or "0"))
        for row_index, keys in keyed(enumerate(CALCULATOR_ROWS), key=lambda item: item[0]):
            with Native.row(frame=((0, 0), (280, 32))):
                for key in keyed(keys, key=lambda item: item):
                    Native.button(
                        frame=((0, 0), (60, 32)),
                        title=key,
                        on_click=_calculator_callback(runtime, key),
                    )


@pyrolyze
def weather_column(runtime: DemoRuntime, read, column: str) -> None:
    ctx = runtime.column_contexts[column]
    grips = runtime.weather_grips
    location = slotted(read, grips.WEATHER_LOCATION, ctx)
    geo_label = slotted(read, grips.GEO_LABEL, ctx)
    temp = slotted(read, grips.WEATHER_TEMP_C, ctx)
    humidity = slotted(read, grips.WEATHER_HUMIDITY, ctx)
    wind = slotted(read, grips.WEATHER_WIND_SPEED, ctx)
    wind_dir = slotted(read, grips.WEATHER_WIND_DIR, ctx)
    rain = slotted(read, grips.WEATHER_RAIN_PCT, ctx)
    sunny = slotted(read, grips.WEATHER_SUNNY_PCT, ctx)
    uv = slotted(read, grips.WEATHER_UV_INDEX, ctx)

    with Native.column(frame=((0, 0), (292, 628))):
        Native.label(frame=((0, 0), (292, 24)), value=f"Location {column}")
        Native.text(
            frame=((0, 0), (292, 28)),
            value=str(location or ""),
            on_edit=lambda value: runtime.set_weather_location(column, value),
        )
        Native.label(frame=((0, 0), (292, 24)), value=str(geo_label or location or "-"))
        Native.label(frame=((0, 0), (292, 24)), value=f"Temperature: {_metric(temp, ' C')}")
        Native.label(frame=((0, 0), (292, 24)), value=f"Humidity: {_metric(humidity, '%')}")
        Native.label(frame=((0, 0), (292, 24)), value=f"Wind speed: {_metric(wind, ' kph')}")
        Native.label(frame=((0, 0), (292, 24)), value=f"Wind direction: {_metric(wind_dir)}")
        Native.label(frame=((0, 0), (292, 24)), value=f"Rain chance: {_metric(rain, '%')}")
        Native.label(frame=((0, 0), (292, 24)), value=f"Sunny: {_metric(sunny, '%')}")
        Native.label(frame=((0, 0), (292, 24)), value=f"UV index: {_metric(uv)}")


@pyrolyze
def weather_panel(runtime: DemoRuntime, read) -> None:
    provider_value = slotted(read, runtime.grips.WEATHER_PROVIDER_NAME, runtime.main_context)
    provider = provider_value or "meteo"

    with Native.column(frame=((0, 0), (600, 712))):
        Native.label(frame=((0, 0), (600, 24)), value="Weather")
        with Native.row(frame=((0, 0), (600, 36))):
            Native.button(
                frame=((0, 0), (148, 36)),
                title="Meteo (selected)" if provider == "meteo" else "Meteo",
                on_click=lambda: runtime.set_weather_provider("meteo"),
            )
            Native.button(
                frame=((0, 0), (148, 36)),
                title="Mock (selected)" if provider == "mock" else "Mock",
                on_click=lambda: runtime.set_weather_provider("mock"),
            )
        with Native.row(frame=((0, 0), (600, 628))):
            weather_column(runtime, read, "A")
            weather_column(runtime, read, "B")


@pyrolyze
def form(runtime: DemoRuntime, read, on_exit) -> None:
    current_tab = slotted(read, runtime.grips.CURRENT_TAB, runtime.main_context)
    # Keep shared models subscribed while their panels are not mounted.
    count = slotted(read, runtime.grips.COUNT, runtime.main_context)
    display = slotted(read, runtime.grips.CALC_DISPLAY, runtime.main_context)
    with Native.view(frame=((0, 0), (1240, 760))):
        with Native.column(frame=((24, 24), (1192, 712))):
            with Native.row(frame=((0, 0), (600, 36))):
                Native.button(frame=((0, 0), (160, 36)), title="Counter", on_click=lambda: runtime.set_tab("clock"))
                Native.button(frame=((0, 0), (160, 36)), title="Calculator", on_click=lambda: runtime.set_tab("calc"))
                Native.button(frame=((0, 0), (160, 36)), title="Weather", on_click=lambda: runtime.set_tab("weather"))
                Native.button(frame=((0, 0), (96, 36)), title="Exit", on_click=on_exit)
            if current_tab == "calc":
                calculator_panel(runtime, read)
            elif current_tab == "weather":
                weather_panel(runtime, read)
            else:
                counter_panel(runtime, read)
