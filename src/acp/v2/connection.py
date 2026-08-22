"""Agent-side connection for the experimental ACP v2 draft surface."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from typing import Any, TypeAlias, final

from pydantic import TypeAdapter

from .._transport import Transport
from ..connection import Connection
from ..utils import notify_model, request_model, serialize_params
from .meta import CLIENT_METHODS
from .router import build_agent_router_v2
from .schema import (
    AcceptElicitationResponse,
    AgentMessageChunk,
    AgentMessageUpdate,
    AgentPlanRemovedUpdate,
    AgentPlanUpdate,
    AgentThoughtChunk,
    AgentThoughtUpdate,
    AvailableCommandsUpdate,
    CancelElicitationResponse,
    CommandPermissionSubjectVariant,
    CompactionSummaryChunkUpdate,
    CompactionUpdate,
    CompleteElicitationNotification,
    ConfigOptionUpdate,
    ConnectMcpRequest,
    ConnectMcpResponse,
    CreateFormRequestElicitationRequest,
    CreateFormSessionElicitationRequest,
    CreateOtherElicitationRequest,
    CreateUrlRequestElicitationRequest,
    CreateUrlSessionElicitationRequest,
    DeclineElicitationResponse,
    DisconnectMcpRequest,
    DisconnectMcpResponse,
    IdleSessionStateUpdate,
    MessageMcpNotification,
    MessageMcpRequest,
    OtherElicitationResponse,
    OtherPermissionSubject,
    OtherSessionStateUpdate,
    OtherSessionUpdate,
    PermissionOption,
    RequestPermissionRequest,
    RequestPermissionResponse,
    RequiresActionSessionStateUpdate,
    RunningSessionStateUpdate,
    SessionInfoUpdate,
    TerminalOutputChunkUpdate,
    TerminalStatusUpdate,
    ToolCallContentChunkUpdate,
    ToolCallPermissionSubjectVariant,
    ToolCallProgress,
    UpdateSessionNotification,
    UsageUpdate,
    UserMessageChunk,
    UserMessageUpdate,
)

__all__ = ["AgentSideConnection"]

_AGENT_CONNECTION_ERROR = "AgentSideConnection requires asyncio StreamWriter/StreamReader"

SessionUpdate: TypeAlias = (
    UserMessageChunk
    | UserMessageUpdate
    | AgentMessageChunk
    | AgentMessageUpdate
    | AgentThoughtChunk
    | AgentThoughtUpdate
    | RunningSessionStateUpdate
    | IdleSessionStateUpdate
    | RequiresActionSessionStateUpdate
    | OtherSessionStateUpdate
    | ToolCallContentChunkUpdate
    | ToolCallProgress
    | TerminalStatusUpdate
    | TerminalOutputChunkUpdate
    | AgentPlanUpdate
    | AgentPlanRemovedUpdate
    | AvailableCommandsUpdate
    | ConfigOptionUpdate
    | SessionInfoUpdate
    | UsageUpdate
    | CompactionUpdate
    | CompactionSummaryChunkUpdate
    | OtherSessionUpdate
)
PermissionSubject: TypeAlias = (
    ToolCallPermissionSubjectVariant | CommandPermissionSubjectVariant | OtherPermissionSubject
)
CreateElicitationRequest: TypeAlias = (
    CreateFormSessionElicitationRequest
    | CreateFormRequestElicitationRequest
    | CreateUrlSessionElicitationRequest
    | CreateUrlRequestElicitationRequest
    | CreateOtherElicitationRequest
)
CreateElicitationResponse: TypeAlias = (
    AcceptElicitationResponse | DeclineElicitationResponse | CancelElicitationResponse | OtherElicitationResponse
)
_ELICITATION_RESPONSE_ADAPTER = TypeAdapter(CreateElicitationResponse)


@final
class AgentSideConnection:
    """Opt-in agent-side connection for the unstable ACP v2 draft."""

    def __init__(
        self,
        to_agent: Callable[[AgentSideConnection], Any] | Any,
        input_stream: Any,
        output_stream: Any = None,
        listening: bool = True,
        *,
        use_unstable_protocol: bool = False,
        **connection_kwargs: Any,
    ) -> None:
        agent = to_agent(self) if callable(to_agent) else to_agent
        handler = build_agent_router_v2(agent, use_unstable_protocol=use_unstable_protocol)
        if isinstance(input_stream, Transport):
            if output_stream is not None:
                raise TypeError(_AGENT_CONNECTION_ERROR)
            self._conn = Connection(handler, input_stream, listening=listening, **connection_kwargs)
        else:
            if not isinstance(input_stream, asyncio.StreamWriter) or not isinstance(
                output_stream, asyncio.StreamReader
            ):
                raise TypeError(_AGENT_CONNECTION_ERROR)
            self._conn = Connection(handler, input_stream, output_stream, listening=listening, **connection_kwargs)
        if on_connect := getattr(agent, "on_connect", None):
            on_connect(self)

    async def listen(self) -> None:
        await self._conn.main_loop()

    async def session_update(self, session_id: str, update: SessionUpdate, **kwargs: Any) -> None:
        await notify_model(
            self._conn,
            CLIENT_METHODS["session_update"],
            UpdateSessionNotification(session_id=session_id, update=update, field_meta=kwargs or None),
        )

    async def request_permission(
        self,
        session_id: str,
        title: str,
        options: list[PermissionOption],
        description: str | None = None,
        subject: PermissionSubject | None = None,
        **kwargs: Any,
    ) -> RequestPermissionResponse:
        return await request_model(
            self._conn,
            CLIENT_METHODS["session_request_permission"],
            RequestPermissionRequest(
                session_id=session_id,
                title=title,
                options=options,
                description=description,
                subject=subject,
                field_meta=kwargs or None,
            ),
            RequestPermissionResponse,
        )

    async def connect_mcp(self, server_id: str, **kwargs: Any) -> ConnectMcpResponse:
        return await request_model(
            self._conn,
            CLIENT_METHODS["mcp_connect"],
            ConnectMcpRequest(server_id=server_id, field_meta=kwargs or None),
            ConnectMcpResponse,
        )

    async def mcp_message(
        self, connection_id: str, method: str, params: dict[str, Any] | None = None, **kwargs: Any
    ) -> Any:
        request = MessageMcpRequest(
            connection_id=connection_id, method=method, params=params, field_meta=kwargs or None
        )
        return await self._conn.send_request(CLIENT_METHODS["mcp_message"], serialize_params(request))

    async def mcp_notification(
        self, connection_id: str, method: str, params: dict[str, Any] | None = None, **kwargs: Any
    ) -> None:
        await notify_model(
            self._conn,
            CLIENT_METHODS["mcp_message"],
            MessageMcpNotification(
                connection_id=connection_id, method=method, params=params, field_meta=kwargs or None
            ),
        )

    async def disconnect_mcp(self, connection_id: str, **kwargs: Any) -> DisconnectMcpResponse:
        return await request_model(
            self._conn,
            CLIENT_METHODS["mcp_disconnect"],
            DisconnectMcpRequest(connection_id=connection_id, field_meta=kwargs or None),
            DisconnectMcpResponse,
        )

    async def create_elicitation(self, request: CreateElicitationRequest) -> CreateElicitationResponse:
        response = await self._conn.send_request(CLIENT_METHODS["elicitation_create"], serialize_params(request))
        return _ELICITATION_RESPONSE_ADAPTER.validate_python(response)

    async def complete_elicitation(self, elicitation_id: str, **kwargs: Any) -> None:
        await notify_model(
            self._conn,
            CLIENT_METHODS["elicitation_complete"],
            CompleteElicitationNotification(elicitation_id=elicitation_id, field_meta=kwargs or None),
        )

    async def ext_method(self, method: str, params: dict[str, Any]) -> Any:
        return await self._conn.send_request(f"_{method}", params)

    async def ext_notification(self, method: str, params: dict[str, Any]) -> None:
        await self._conn.send_notification(f"_{method}", params)

    async def close(self) -> None:
        await self._conn.close()

    async def __aenter__(self) -> AgentSideConnection:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.close()
