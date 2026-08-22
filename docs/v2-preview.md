# Experimental ACP v2 preview

The SDK includes an opt-in preview of ACP v2 under `acp.v2`. The protocol and Python API may change
incompatibly while ACP v2 remains a draft. Stable imports from `acp` continue to use ACP v1.

The checked-in models were generated from ACP schema tag `schema-v2.0.0-alpha.3`. Import v2 types and
the agent-side connection explicitly:

```python
from acp.v2 import AgentSideConnection
from acp.v2.schema import InitializeResponse, PromptResponse
```

See [`examples/dual_version_agent.py`](https://github.com/agentclientprotocol/python-sdk/blob/main/examples/dual_version_agent.py)
for a single entry point that can run either protocol version.

## Included surface

- Generated v2 schema models and method metadata.
- An agent-side router covering all 26 agent method names in the vendored schema.
- An agent-side connection covering all 7 client method names.
- Request and notification forms of `mcp/message`.
- Incoming protocol-level `$/cancel_request` support.
- Catch-all models for extensible v2 unions so future variants can be preserved.

Methods marked unstable by the schema require `use_unstable_protocol=True` when constructing the
connection. This includes providers, MCP, session fork, NES, and document synchronization methods.

## Differences from v1

ACP v2 changes the session lifecycle and moves completion information into `session/update` state
transitions. A prompt response is empty; an agent sends `IdleSessionStateUpdate(stop_reason="end_turn")`
to signal completion. V2 also adds provider management, session listing/deletion/fork/resume/close,
MCP-over-ACP, next-edit suggestions, and document notifications.

The v1 client-side filesystem and terminal method families are not part of the v2 client method
inventory. Code should use the models and method metadata from the same protocol namespace rather
than mixing `acp.schema` and `acp.v2.schema` objects.

## Current limits

This preview currently provides the agent-side runtime only. It does not yet include a v2
client-side connection, process-spawning convenience, or an outbound helper for cancelling a
request that this side previously sent. Construct `acp.v2.AgentSideConnection` directly, as shown
in the dual-version example.
