"""The v2 agent router covers the complete vendored method inventory."""

import pytest

from acp.exceptions import RequestError
from acp.v2.meta import AGENT_METHODS
from acp.v2.router import build_agent_router_v2


class _Agent:
    def __init__(self):
        self.calls = []

    def __getattr__(self, name):
        async def handler(**kwargs):
            self.calls.append((name, kwargs))
            return {"handled": name}

        return handler


def test_every_declared_agent_method_is_registered_for_its_message_kind():
    router = build_agent_router_v2(_Agent(), use_unstable_protocol=True)
    registered = set(router._requests) | set(router._notifications)
    assert registered == set(AGENT_METHODS.values())


def test_mcp_message_supports_both_request_and_notification_envelopes():
    router = build_agent_router_v2(_Agent(), use_unstable_protocol=True)
    assert AGENT_METHODS["mcp_message"] in router._requests
    assert AGENT_METHODS["mcp_message"] in router._notifications


@pytest.mark.asyncio
async def test_initialize_dispatches_v2_fields():
    agent = _Agent()
    router = build_agent_router_v2(agent)
    result = await router(
        "initialize",
        {
            "protocolVersion": 2,
            "info": {"name": "test-client", "version": "1.0"},
        },
        False,
    )
    name, kwargs = agent.calls[0]
    assert name == "initialize"
    assert kwargs["protocol_version"] == 2
    assert kwargs["info"].name == "test-client"
    assert kwargs["capabilities"].model_dump(exclude_none=True) == {}
    assert result == {"handled": "initialize"}


@pytest.mark.asyncio
async def test_session_fork_exists_but_keeps_its_unstable_gate():
    router = build_agent_router_v2(_Agent())
    with pytest.raises(RequestError, match="Method not found"):
        await router("session/fork", {"sessionId": "s1"}, False)
