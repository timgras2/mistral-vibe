"""Retryable connector gateway failures are retried before reaching the model."""

from __future__ import annotations

import asyncio
from types import MappingProxyType

import pytest

pytest.importorskip("mistralai_vibe_local_harness.vibe")

from mistralai_vibe_local_harness.vibe import _connector_runtime as runtime_mod
from mistralai_vibe_local_harness.vibe._connector_models import (
    ConnectorNormalizedResult,
    ConnectorRouteSnapshot,
    ConnectorRuntimeFailure,
    ConnectorToolRoute,
)


class FakeGateway:
    def __init__(self, outcomes: list[Exception | ConnectorNormalizedResult]) -> None:
        self._outcomes = list(outcomes)
        self.calls = 0

    async def call(self, **_kwargs: object) -> ConnectorNormalizedResult:
        self.calls += 1
        outcome = self._outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    async def aclose(self) -> None:
        pass


def _runtime(gateway: FakeGateway):
    runtime = runtime_mod.ConnectorRuntime(gateway)
    route = ConnectorToolRoute(
        group_name="github",
        tool_name="issue_read",
        raw_connector_id="github",
        remote_tool_name="issue_read",
        catalog_revision="r1",
        route_revision="r1",
    )
    runtime._snapshot = ConnectorRouteSnapshot(
        catalog_revision="r1",
        selection_revision="s1",
        route_revision="r1",
        groups=(),
        routes=MappingProxyType({("github", "issue_read"): route}),
        sources=(),
    )
    return runtime


def _run(coro):
    return asyncio.run(coro)


@pytest.fixture(autouse=True)
def _no_backoff(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runtime_mod, "_GATEWAY_BACKOFF_S", 0.0)


def test_retryable_gateway_failure_is_retried_until_success() -> None:
    ok = ConnectorNormalizedResult(content=({"text": "ok"},))
    gateway = FakeGateway([
        ConnectorRuntimeFailure(
            "connector_rate_limited", "rate limited", retryable=True, retry_after_s=0
        ),
        ConnectorRuntimeFailure(
            "connector_transport_failed", "disconnected", retryable=True
        ),
        ok,
    ])
    result = _run(
        _runtime(gateway).execute(
            group_name="github", tool_name="issue_read", arguments={}
        )
    )
    assert result is ok
    assert gateway.calls == 3


def test_non_retryable_failure_is_not_retried() -> None:
    gateway = FakeGateway([
        ConnectorRuntimeFailure("connector_gateway_failed", "boom", retryable=False)
    ])
    with pytest.raises(ConnectorRuntimeFailure, match="boom"):
        _run(
            _runtime(gateway).execute(
                group_name="github", tool_name="issue_read", arguments={}
            )
        )
    assert gateway.calls == 1


def test_retryable_failure_gives_up_after_the_attempt_budget() -> None:
    gateway = FakeGateway([
        ConnectorRuntimeFailure("connector_timeout", "slow", retryable=True),
        ConnectorRuntimeFailure("connector_timeout", "slow", retryable=True),
        ConnectorRuntimeFailure("connector_timeout", "slow", retryable=True),
        ConnectorNormalizedResult(),
    ])
    with pytest.raises(ConnectorRuntimeFailure, match="slow"):
        _run(
            _runtime(gateway).execute(
                group_name="github", tool_name="issue_read", arguments={}
            )
        )
    assert gateway.calls == runtime_mod._GATEWAY_MAX_ATTEMPTS
