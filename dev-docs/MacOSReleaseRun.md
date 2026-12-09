# macOS run before the first AppKit release

**Status** · Passed on 2026-12-07, macOS 26.6.2 (25G83), Python 3.12.12, 3.13.12
and 3.14.3, `pyrolyze-appkit` at `8c322ce` with `pyrolyze` at `v0.1.0-rc.5`
(`7e47b46`). Each Python: 60 passed, 2 skipped, 0 failed; the four native
modules ran 31 passed, 0 skipped. Both skips are the offline-generation tests
in `test_generated_appkit_library.py` and `test_appkit_lifecycle_catalog.py`,
which need core `pyrolyze_tools` on `PYTHONPATH`. This run gates the first
`pyrolyze-appkit` release.
The core rc5 gate was waived because AppKit had never been published (see
`pyrolyze/dev-docs/NativeEventsImplementationPlan.md`, slice 7).

## Why

`_AppKitEngine` overrides private core engine methods (`_create_mountable`,
`_event_dispatcher`, `_apply_prop`, `update`, `_call_lifecycle_handler`), and
core 0.1.0rc5 changed exactly the behaviour they sit on:

| Core change | AppKit commits that depend on it |
| --- | --- |
| Lazy event connection (slice 2) | none; inherited through `_apply_mount_events` |
| `on_mount` / `on_unmount`, remount order, error collection (slice 5) | `de29579`, `b7a654b` |
| `MountableEngine.unmount` for root teardown | `ba6262f` |

The native tests that prove this skip on every platform but macOS, so they
have never run against these commits.

## What runs

Four modules skip off macOS. All of them must run and pass.

| Module | Tests | What it proves |
| --- | --- | --- |
| `tests/test_native_host.py` | 7 | Retained form and latest click handler; callback payload failures; lifecycle: `on_mount` after props and events, `on_unmount` before disposal, remount order on a frame change, host teardown unmounting parent first, `engine.unmount` keeping the core contract, a raising handler leaving the committed tree mounted |
| `tests/test_native_proof.py` | 13 (some parametrised) | Real engine and native callbacks, toggle values, two-root publication fencing, placement and close re-entry, worker dispatch, failed-apply fencing and disposal retries, contained cleanup failures |
| `tests/test_native_store_publication.py` | 4 | GRIP worker-thread flushes publishing native text, recovery after a failed flush or setter, rejected renders not publishing |
| `tests/test_grip_appkit_demo.py` | 2 | The GRIP demo's interactions, worker updates and exit path |

The remaining modules run on every platform and must keep passing.

## Setup on the Mac

Use a workspace checkout at the commits under test: every member at the
workspace lock, `pyrolyze` at or after `v0.1.3` (the layout mounts family needs the
descriptor `doc` field). If the checkout is the
same tree mounted from another machine, do not reuse a `.venv` created there.
Create the environment outside the checkout:

```sh
cd <workspace>/pyrolyze-appkit
uv venv ~/.venvs/pyrolyze-appkit-mac --python 3.12
export VIRTUAL_ENV=~/.venvs/pyrolyze-appkit-mac
uv pip install --no-sources --prerelease=if-necessary-or-explicit \
  --exclude-newer-package pyrolyze-qt6=<today> \
  --exclude-newer-package yidl-lifecycle=<today> \
  -e ../pyrolyze -e ../grip-py -e ../grip-pyrolyze \
  -e ../grip-py-demo -e . pytest pyobjc-framework-Cocoa
python -c "import pyrolyze, pyrolyze_appkit, AppKit; print(pyrolyze.__file__)"
```

The import line must print a path inside this checkout's `pyrolyze`.

The flags matter in a checkout that holds only these five repositories:
`--no-sources` ignores `pyrolyze`'s path sources for siblings that are not
there (`yidl-lifecycle`, `pyrolyze-qt6`) and takes them from PyPI; the
`--exclude-newer-package` dates lift this package's one-week cooldown for those
fresh releases; `--prerelease=if-necessary-or-explicit` admits the rc pins
without pulling unrelated pre-releases (plain `allow` installed an `httpx`
development release).

## Run

```sh
cd <workspace>/pyrolyze-appkit
python -m pytest tests -q -rs -p no:cacheprovider
```

Run it from a logged-in GUI session (Terminal on the Mac, not a headless SSH
login without a window server), because the native tests create windows.

## Pass criteria

- No failures and no errors.
- `-rs` lists no skips from the four native modules. A skip there means the
  run did not prove anything: fix the environment and run again.
- Then run the Python versions the package claims (3.12 to 3.14 at least),
  repeating the setup with `--python 3.13` and `--python 3.14`.
- The two offline-generation tests skip unless core `pyrolyze_tools` is on
  `PYTHONPATH`. That skip is expected and outside the four native modules.

## On a failure

- A lifecycle or teardown test failing points at the AppKit overrides, not at
  core: core's generic tests and the Qt and Tk suites pass on rc5. Fix it in
  `pyrolyze-appkit`, test first, and rerun the whole run.
- If the fix needs a core change, it ships as a new core release, never by
  changing the rc5 tag.

## Record the result

Update **Status** above with the date, macOS version, Python versions, the
`pyrolyze-appkit` commit and the pass counts, and commit it. That commit is the
evidence the first AppKit release cites.
