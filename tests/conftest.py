from __future__ import annotations

import pytest


@pytest.fixture
def grip_store():
    """Return ``make(initial) -> (drip, ref)`` backed by a real GRIP context.

    ``ref`` is the ``use_grip`` store for a grip whose default is ``initial``;
    ``drip`` is the consumer drip that store subscribes to, so tests can publish
    with ``drip.next(value)`` (from any thread). Every Grok made here is closed
    at teardown.
    """
    groks = []

    def make(initial):
        import pyrolyze  # noqa: F401  - grip_pyrolyze.core is a #@pyrolyze module
        from grip_core import Grok, GripRegistry
        from grip_pyrolyze import use_grip

        registry = GripRegistry()
        grip = registry.add("weather", initial)
        grok = Grok(registry)
        groks.append(grok)
        context = grok.main_presentation_context
        drip = grok.query(grip, context)
        return drip, use_grip(grip, context)

    yield make
    for grok in groks:
        grok.close()
