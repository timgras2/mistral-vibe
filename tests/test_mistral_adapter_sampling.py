"""The Mistral adapter omits top_p under greedy sampling (API error 3054)."""

from __future__ import annotations

import pytest

pytest.importorskip("mistralai_vibe_local_harness.vibe")

from mistralai_vibe_local_harness.vibe._runtime_config import LocalModelRoute
from mistralai_vibe_local_harness.vibe.adapters.mistral import _top_p_for


def test_top_p_is_sent_for_sampled_routes() -> None:
    route = LocalModelRoute(model="mistral-large-4", temperature=1.0, top_p=0.9)
    assert _top_p_for(route) == 0.9


def test_top_p_is_omitted_for_greedy_routes() -> None:
    # Mistral rejects top_p with temperature=0: "top_p must be 1 when using
    # greedy sampling" (error 3054), seen in vibe.log from title completions.
    route = LocalModelRoute(model="mistral-large-4", temperature=0.0, top_p=0.9)
    assert _top_p_for(route) is None


def test_top_p_none_stays_none() -> None:
    route = LocalModelRoute(model="mistral-large-4", temperature=0.0, top_p=None)
    assert _top_p_for(route) is None
    route = LocalModelRoute(model="mistral-large-4", temperature=1.0, top_p=None)
    assert _top_p_for(route) is None
