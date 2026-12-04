"""Measure startup and retained AppKit changes with an installed candidate."""

import argparse
import json
from statistics import median
from time import perf_counter


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("children", type=int, choices=(10, 100, 1000))
    args = parser.parse_args()
    count = args.children
    results = {"children": count}

    started = perf_counter()
    import AppKit

    results["appkit_import_ms"] = (perf_counter() - started) * 1000
    started = perf_counter()
    from pyrolyze_appkit.generated_library import AppKitUiLibrary

    results["facade_import_ms"] = (perf_counter() - started) * 1000
    started = perf_counter()
    AppKitUiLibrary.label
    results["first_group_ms"] = (perf_counter() - started) * 1000

    from pyrolyze.api import UIElement
    from pyrolyze_appkit.native_host import NativeAppKitHost

    def tree(value: str, extra: bool = False) -> UIElement:
        labels = tuple(
            UIElement("label", {"value": value if key == 0 else f"Label {key}"}, slot_id=key)
            for key in range(count + extra)
        )
        return UIElement("column", {"spacing": 2}, children=labels)

    started = perf_counter()
    host = NativeAppKitHost(title="Pyrolyze AppKit startup probe")
    host.reconcile([tree("Initial")])
    host.show()
    assert host.window.isVisible()
    results["first_window_ms"] = (perf_counter() - started) * 1000

    update, append, layout = [], [], []
    try:
        for sample in range(5):
            changed = tree(f"Sample {sample}")
            with_extra = tree(f"Sample {sample}", extra=True)
            started = perf_counter()
            host.reconcile([changed])
            update.append((perf_counter() - started) * 1000)
            started = perf_counter()
            host.reconcile([with_extra])
            append.append((perf_counter() - started) * 1000)
            started = perf_counter()
            host.window.contentView().layoutSubtreeIfNeeded()
            layout.append((perf_counter() - started) * 1000)
            host.reconcile([changed])
    finally:
        started = perf_counter()
        host.close()
        results["teardown_ms"] = (perf_counter() - started) * 1000

    results["retained_update_ms"] = median(update)
    results["single_insert_ms"] = median(append)
    results["explicit_native_layout_ms"] = median(layout)
    print(json.dumps(results, sort_keys=True))


if __name__ == "__main__":
    main()
