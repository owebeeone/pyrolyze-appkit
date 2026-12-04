# AppKit split candidate

The standalone repository starts from the committed AppKit A1 implementation
at `cba5af6`. The original class inventory and
[A1 contract checks](AppKitA1ContractChecks.md) are preserved as baseline
evidence. The inventory scan reproduced all 316 public classes and their classifications
on macOS 26.6.2 arm64, SDK 26.4, and PyObjC 13.1. The candidate consumes the
matching core wheel,
`pyrolyze==0.0.0+backends.split`.

- The public `AppKitUiLibrary` alias exposes the existing single authored
  callable surface and its generated signatures. The host and compiler resolve
  the same demand-loaded descriptor groups.
- `NativeAppKitHost` owns one window and applies one committed view root on
  the main thread. The native app loop remains with its caller. Root layout
  uses the native window content view and a width/height autoresizing mask.
- The engine tracks native placement for replacements and uses one arranged
  subview snapshot for a stack update. Removed views leave arrangement and
  hierarchy. The engine holds connection records, and targets dispatch
  through a weak engine reference and a per-connection token. Native failure
  fences events, cleans up the native tree, and allows a guarded rebuild.
- Controlled text assignments are deferred while the native field editor has
  marked text. A newer native text edit clears a pending assignment. The
  current regression run covers native editing notifications and callback
  ownership. Interactive IME composition still needs manual verification.

## Candidate measurements

Run `python tools/profile_appkit.py 10`, then repeat for 100 and 1,000 children
in fresh processes. The probe uses the installed candidate and a macOS desktop.
It times updates and explicit native layout separately and reports the median
of five updates in each process. Window timing ends when the window is ordered
visible. Values are milliseconds.

| Children | AppKit import | Core facade | First group | First window | Retained update | Single insert | Explicit native layout | Teardown |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 | 67.7 | 25.3 | 117.4 | 122.8 | 0.09 | 0.23 | 0.34 | 2.26 |
| 100 | 62.3 | 19.0 | 101.6 | 128.2 | 0.56 | 1.47 | 2.65 | 9.38 |
| 1,000 | 63.7 | 20.5 | 118.7 | 1,835.0 | 5.64 | 14.06 | 49.25 | 586.82 |

The CPython 3.12 arm64 wheel was built from the source archive and tested in
an AppKit-only environment with the Cocoa dependency installed. The installed wheel
showed a native window with the compiled form, delivered a button click,
updated the label while retaining both controls, and closed the window. The
full source suite exercises retained nested placement, callback replacement,
and error paths. It passed 52 checks with one skip. The
source archive includes examples and generation tools. The wheel contains
the inventory, groups, and generated signature stub.
