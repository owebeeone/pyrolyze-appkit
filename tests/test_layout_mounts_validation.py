"""L2.1: stack parameter validation at every selector resolution path.

The AppKit engine validates the ``views`` mount parameters of a ``row`` or
``column`` child when core resolves the child's selector. Each test drives a
real compiled component through one resolution path and checks the outcome
from the design's mode table. Transactional scenarios run in this process;
Direct ones run the same scenario in a subprocess with
``PYROLYZE_RUNTIME_MODE=direct``.
"""

from __future__ import annotations

import os
from pathlib import Path
import subprocess
import sys
import textwrap

import pytest

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="native AppKit")


SOURCE = '''
#@pyrolyze
from pyrolyze.api import mount, pyrolyze, use_state
from pyrolyze_appkit.generated_library import AppKitUiLibrary as Ak

@pyrolyze
def app(ctrl):
    state, set_state = use_state(ctrl["initial"])
    ctrl["set"] = set_state
    stack_kind, text, first, extra_kind, extra = state
    if stack_kind == "row":
        with Ak.row():
            with mount(Ak.mounts.views(**first)):
                Ak.label(value=text)
            if extra is not None:
                with mount(Ak.mounts.views(**extra)):
                    if extra_kind == "label":
                        Ak.label(value="extra")
                    else:
                        Ak.text(value="extra")
    else:
        with Ak.column():
            with mount(Ak.mounts.views(**first)):
                Ak.label(value=text)
            if extra is not None:
                with mount(Ak.mounts.views(**extra)):
                    if extra_kind == "label":
                        Ak.label(value="extra")
                    else:
                        Ak.text(value="extra")
'''

# Path -> (initial extra values, the core caller that must raise).
_PATHS = {
    # A child is added, so the incremental reconcile declines and core
    # resolves every selector in _flatten_native_mount_attachments.
    "tx_full": (None, {"_flatten_native_mount_attachments"}),
    # Same keyed children, a changed selector value: the prepared list.
    "tx_incremental": ({}, {"_try_incremental_mount_children"}),
    # A new child in a Direct flush. Under ``with mount(...)`` the selectors
    # live on the group fiber, so core's create-time resolution sees none and
    # uses the default mount point; the parent sync raises the error.
    "direct_create": (None, {"direct_sync_children"}),
    # A changed selector value on an existing Direct child.
    "direct_selector": ({}, {"direct_sync_children"}),
}

_VALID_VALUES = {
    "stretch": 2,
    "hugging": 750,
    "compression": 1000.0,
    "spacing_after": 6.5,
    "visibility": 900,
}


def run_scenario(path: str, kind: str, stack_kind: str = "row", bad: bool = True) -> None:
    """Drive ``path`` once and assert its outcome; shared by both modes."""
    from pyrolyze.compiler import load_transformed_namespace
    from pyrolyze.runtime import DirectRenderContext, RenderContext
    from pyrolyze_appkit.native_host import mount_root

    direct = path.startswith("direct_")
    initial_extra, expected_callers = _PATHS[path]
    namespace = load_transformed_namespace(
        SOURCE,
        module_name=f"tests.layout_mounts_validation_{path}_{kind}_{stack_kind}",
        filename=f"layout_mounts_validation_{path}.py",
    )
    errors = []
    ctrl = {"initial": (stack_kind, "a", {}, kind, initial_extra)}
    root = mount_root(namespace["app"], ctrl, post=lambda callback: callback(), report_error=errors.append)
    try:
        assert isinstance(root.context, DirectRenderContext if direct else RenderContext)
        engine = root.host.engine
        stack = root.view
        first = stack.arrangedSubviews()[0]
        before = list(stack.arrangedSubviews())
        objects_before = len(engine.objects)

        resolve = engine._resolve_child_mount
        failures = []

        def spy(parent_spec, child, selectors):
            try:
                return resolve(parent_spec, child, selectors)
            except ValueError as error:
                failures.append((
                    sys._getframe(1).f_code.co_name,
                    str(error),
                    list(stack.arrangedSubviews()),
                    first.stringValue(),
                    len(engine.objects),
                ))
                raise

        engine._resolve_child_mount = spy
        values = {"hugging": 0} if bad else dict(_VALID_VALUES)
        raised = []
        try:
            ctrl["set"]((stack_kind, "b", {}, kind, values))
        except Exception as error:
            raised.append(error)

        if not bad:
            assert raised == errors == failures == []
            assert root.view is stack
            arranged = list(stack.arrangedSubviews())
            assert arranged[0] is first and len(arranged) == 2
            assert first.stringValue() == "b"
            assert arranged[1].stringValue() == "extra"
            return

        message = f"views mount parameter 'hugging' must be between 1 and 1000, got 0 (child kind '{kind}')"
        reported = [error for error in [*raised, *errors] if isinstance(error, ValueError)]
        assert reported and all(str(error) == message for error in reported), (raised, errors)
        assert {caller for caller, *_ in failures} == expected_callers, failures
        for _caller, text, arranged, _value, _count in failures:
            assert text == message
            # The stack's arrangement is untouched when the error is raised.
            assert arranged == before
        if direct:
            # The stack's children were created or patched before its sync.
            created = 1 if path == "direct_create" else 0
            for _caller, _text, _arranged, value, count in failures:
                assert value == "b"
                assert count == objects_before + created
            assert root.context.retired_on_fault
        else:
            # No child of the stack was updated or created before the error.
            for _caller, _text, _arranged, value, count in failures:
                assert value == "a"
                assert count == objects_before
            # NativeAppKitHost._publish clears the native tree.
            assert root.host.node is None and root.host.accepted is None
            assert engine.objects == {}
            assert root.host.window.contentView() is not stack
            assert tuple(root.host.window.contentView().subviews()) == ()
    finally:
        root.close()


def _run_direct(path: str, kind: str, stack_kind: str = "row", bad: bool = True) -> None:
    env = dict(os.environ)
    env["PYROLYZE_RUNTIME_MODE"] = "direct"
    script = f"""
        import sys
        sys.path.insert(0, {str(Path(__file__).parent)!r})
        from test_layout_mounts_validation import run_scenario
        run_scenario({path!r}, {kind!r}, {stack_kind!r}, {bad!r})
    """
    proc = subprocess.run(
        [sys.executable, "-c", textwrap.dedent(script)],
        env=env,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if proc.returncode != 0:
        raise AssertionError(
            f"Direct Mode subprocess failed (rc={proc.returncode})\n"
            f"--- STDOUT ---\n{proc.stdout}\n--- STDERR ---\n{proc.stderr}"
        )


@pytest.mark.parametrize("kind", ["label", "text"])
@pytest.mark.parametrize("path", ["tx_full", "tx_incremental"])
def test_transactional_invalid_value_fails_before_the_stack_changes_and_clears_the_tree(path, kind):
    run_scenario(path, kind)


@pytest.mark.parametrize("kind", ["label", "text"])
@pytest.mark.parametrize("path", ["direct_create", "direct_selector"])
def test_direct_invalid_value_leaves_the_arrangement_and_retires_the_root(path, kind):
    _run_direct(path, kind)


def test_transactional_invalid_value_in_a_column_is_rejected():
    run_scenario("tx_full", "label", stack_kind="column")


def test_direct_invalid_value_in_a_column_is_rejected():
    _run_direct("direct_selector", "text", stack_kind="column")


@pytest.mark.parametrize("path", ["tx_full", "tx_incremental"])
def test_transactional_valid_values_mount_normally(path):
    run_scenario(path, "label", bad=False)


@pytest.mark.parametrize("path", ["direct_create", "direct_selector"])
def test_direct_valid_values_mount_normally(path):
    _run_direct(path, "text", bad=False)
