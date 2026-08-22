"""Wire-level checks for the opt-in v2 agent-side connection."""

import asyncio
from typing import Any

import pytest

from acp.connection import Connection
from acp.v2.connection import AgentSideConnection
from acp.v2.meta import CLIENT_METHODS
from acp.v2.schema import (
    AcceptElicitationResponse,
    CreateFormSessionElicitationRequest,
    ElicitationSchema,
    PermissionOption,
    TextContentBlock,
    UserMessageChunk,
)


class _RecordingConnection:
    def __init__(self) -> None:
        self.requests: list[tuple[str, Any]] = []
        self.notifications: list[tuple[str, Any]] = []
        self.responses: dict[str, Any] = {}

    async def send_request(self, method: str, params: Any) -> Any:
        self.requests.append((method, params))
        return self.responses[method]

    async def send_notification(self, method: str, params: Any) -> None:
        self.notifications.append((method, params))

    async def close(self) -> None:
        pass


class _RecordingTransport:
    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def send(self, message: dict[str, Any]) -> None:
        self.sent.append(message)

    async def receive(self) -> None:
        return None

    async def close(self) -> None:
        pass


class _BlockingTransport(_RecordingTransport):
    def __init__(self) -> None:
        super().__init__()
        self.send_started = asyncio.Event()
        self.release_send = asyncio.Event()

    async def send(self, message: dict[str, Any]) -> None:
        self.sent.append(dict(message))
        self.send_started.set()
        await self.release_send.wait()


def _connection() -> tuple[AgentSideConnection, _RecordingConnection]:
    connection = object.__new__(AgentSideConnection)
    recording = _RecordingConnection()
    connection._conn = recording  # type: ignore[assignment]
    return connection, recording


@pytest.mark.asyncio
async def test_session_update_uses_v2_envelope_and_discriminator():
    connection, recording = _connection()
    await connection.session_update(
        "session-1",
        UserMessageChunk(
            message_id="message-1",
            content=TextContentBlock(text="hello"),
        ),
    )

    assert recording.notifications == [
        (
            CLIENT_METHODS["session_update"],
            {
                "sessionId": "session-1",
                "update": {
                    "messageId": "message-1",
                    "content": {"type": "text", "text": "hello"},
                    "sessionUpdate": "user_message_chunk",
                },
            },
        )
    ]


@pytest.mark.asyncio
async def test_mcp_message_has_intentional_request_and_notification_forms():
    connection, recording = _connection()
    recording.responses[CLIENT_METHODS["mcp_message"]] = {"tools": []}

    response = await connection.mcp_message("mcp-1", "tools/list")
    await connection.mcp_notification("mcp-1", "notifications/initialized")

    assert response == {"tools": []}
    assert recording.requests == [(CLIENT_METHODS["mcp_message"], {"connectionId": "mcp-1", "method": "tools/list"})]
    assert recording.notifications == [
        (
            CLIENT_METHODS["mcp_message"],
            {"connectionId": "mcp-1", "method": "notifications/initialized"},
        )
    ]


@pytest.mark.asyncio
async def test_permission_and_elicitation_responses_are_validated():
    connection, recording = _connection()
    recording.responses[CLIENT_METHODS["session_request_permission"]] = {"outcome": {"outcome": "cancelled"}}
    recording.responses[CLIENT_METHODS["elicitation_create"]] = {
        "action": "accept",
        "content": {"answer": "yes"},
    }

    permission = await connection.request_permission(
        "session-1",
        "Run command?",
        [PermissionOption(option_id="allow", name="Allow", kind="allow_once")],
    )
    elicitation = await connection.create_elicitation(
        CreateFormSessionElicitationRequest(
            session_id="session-1",
            message="Choose",
            requested_schema=ElicitationSchema(properties={}),
        )
    )

    assert permission.outcome.outcome == "cancelled"
    assert isinstance(elicitation, AcceptElicitationResponse)
    assert elicitation.content == {"answer": "yes"}


def test_every_declared_client_method_has_an_outbound_operation():
    operations = {
        "session_request_permission": ("request_permission",),
        "session_update": ("session_update",),
        "mcp_connect": ("connect_mcp",),
        "mcp_message": ("mcp_message", "mcp_notification"),
        "mcp_disconnect": ("disconnect_mcp",),
        "elicitation_create": ("create_elicitation",),
        "elicitation_complete": ("complete_elicitation",),
    }
    assert set(operations) == set(CLIENT_METHODS)
    for operation_names in operations.values():
        assert all(hasattr(AgentSideConnection, name) for name in operation_names)


@pytest.mark.asyncio
async def test_protocol_cancel_request_cancels_matching_inbound_work():
    started = asyncio.Event()

    async def handler(method: str, params: Any, notification: bool) -> Any:
        started.set()
        await asyncio.Event().wait()

    transport = _RecordingTransport()
    connection = Connection(handler, transport, listening=False)
    await connection._process_message({"jsonrpc": "2.0", "id": "request-1", "method": "session/prompt", "params": {}})
    await started.wait()
    await connection._process_message({
        "jsonrpc": "2.0",
        "method": "$/cancel_request",
        "params": {"requestId": "request-1"},
    })

    for _ in range(20):
        if transport.sent:
            break
        await asyncio.sleep(0)

    assert transport.sent == [
        {
            "jsonrpc": "2.0",
            "id": "request-1",
            "error": {"code": -32800, "message": "Cancelled", "data": None},
        }
    ]
    await connection.close()


@pytest.mark.asyncio
async def test_protocol_cancel_request_ignores_unknown_ids():
    async def handler(method: str, params: Any, notification: bool) -> Any:
        raise AssertionError("cancel notification must not be routed")

    transport = _RecordingTransport()
    connection = Connection(handler, transport, listening=False)
    await connection._process_message({
        "jsonrpc": "2.0",
        "method": "$/cancel_request",
        "params": {"requestId": "missing"},
    })

    assert transport.sent == []
    await connection.close()


@pytest.mark.asyncio
async def test_protocol_cancel_request_before_dispatch_skips_handler():
    called = False

    async def handler(method: str, params: Any, notification: bool) -> Any:
        nonlocal called
        called = True

    transport = _RecordingTransport()
    connection = Connection(handler, transport, listening=False)
    message = {"jsonrpc": "2.0", "id": "queued", "method": "session/prompt", "params": {}}
    connection._queued_request_ids.add("queued")
    connection._cancel_request({"requestId": "queued"})

    await connection._run_request(message)

    assert not called
    assert transport.sent[0]["error"]["code"] == -32800
    await connection.close()


@pytest.mark.asyncio
async def test_protocol_cancel_request_during_response_send_does_not_send_twice():
    async def handler(method: str, params: Any, notification: bool) -> str:
        return "done"

    transport = _BlockingTransport()
    connection = Connection(handler, transport, listening=False)
    request = asyncio.create_task(
        connection._run_request({"jsonrpc": "2.0", "id": "responding", "method": "test", "params": {}})
    )
    await transport.send_started.wait()

    connection._cancel_request({"requestId": "responding"})
    connection._cancel_request({"requestId": "responding"})
    transport.release_send.set()
    await request

    assert transport.sent == [{"jsonrpc": "2.0", "id": "responding", "result": "done"}]
    await connection.close()


@pytest.mark.asyncio
async def test_duplicate_cancel_during_cancelled_response_send_is_ignored():
    started = asyncio.Event()

    async def handler(method: str, params: Any, notification: bool) -> None:
        started.set()
        await asyncio.Event().wait()

    transport = _BlockingTransport()
    connection = Connection(handler, transport, listening=False)
    request = asyncio.create_task(
        connection._run_request({"jsonrpc": "2.0", "id": "cancelled", "method": "test", "params": {}})
    )
    await started.wait()
    connection._cancel_request({"requestId": "cancelled"})
    await transport.send_started.wait()

    connection._cancel_request({"requestId": "cancelled"})
    transport.release_send.set()
    await request

    assert len(transport.sent) == 1
    assert transport.sent[0]["error"]["code"] == -32800
    await connection.close()


@pytest.mark.asyncio
async def test_unhashable_request_id_does_not_tear_down_processing():
    async def handler(method: str, params: Any, notification: bool) -> str:
        return "done"

    transport = _RecordingTransport()
    connection = Connection(handler, transport, listening=False)

    await connection._run_request({"jsonrpc": "2.0", "id": [1], "method": "test", "params": {}})

    assert transport.sent == [{"jsonrpc": "2.0", "id": [1], "result": "done"}]
    await connection.close()
