"""Lifecycle handler props in the AppKit catalog, checked without AppKit."""

from inspect import Parameter
from pathlib import Path

import pytest

from pyrolyze.api import MISSING
from pyrolyze.backends.model import UiLifecycleSpec

from pyrolyze_appkit._proof_manifest import proof_signatures, proof_specs

_GENERATED = Path(__file__).resolve().parents[1] / 'src' / 'pyrolyze_appkit' / '_generated'
_LIFECYCLE = UiLifecycleSpec()


def test_every_role_spec_accepts_the_lifecycle_handler_props() -> None:
    for kind, spec in proof_specs().items():
        assert spec.lifecycle == _LIFECYCLE, kind
        assert _LIFECYCLE.mount_prop not in spec.props
        assert _LIFECYCLE.mount_prop not in spec.events


def test_every_role_signature_exposes_lifecycle_handlers_after_events() -> None:
    specs = proof_specs()
    for kind, signature in proof_signatures().items():
        if kind not in specs:
            continue
        names = list(signature.parameters)
        assert names[-2:] == [_LIFECYCLE.mount_prop, _LIFECYCLE.unmount_prop], kind
        for name in names[-2:]:
            parameter = signature.parameters[name]
            assert parameter.kind is Parameter.KEYWORD_ONLY
            assert parameter.default is MISSING
            assert parameter.annotation == 'PyrolyzeHandler[[Any], None] | None | MissingType'


def test_host_window_signature_takes_no_lifecycle_handlers() -> None:
    assert _LIFECYCLE.mount_prop not in proof_signatures()['window'].parameters


def test_committed_generation_matches_the_curated_generator() -> None:
    curated = pytest.importorskip(
        'pyrolyze_tools.generated_library_publication',
        reason='offline generation requires the core pyrolyze_tools package on PYTHONPATH',
    )
    from pyrolyze_appkit._curated_generation import generate_curated_sources

    sources = generate_curated_sources(maximum_kinds=2)
    committed = {
        path.name for path in _GENERATED.iterdir() if path.is_file()
    }
    assert committed == set(sources)
    for name, source in sources.items():
        assert (_GENERATED / name).read_bytes() == source.encode('utf-8'), name
    curated.validate_generation(_GENERATED)
