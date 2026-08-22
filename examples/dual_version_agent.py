"""Experimental example for the draft ACP v2 API.

Consumers opt in through ``acp.v2``. The protocol and API may change
incompatibly while ACP v2 remains a draft.

Run with ``--protocol-version 1`` (the default) or ``--protocol-version 2``.
"""

import argparse
import asyncio
from typing import Any
from uuid import uuid4

from acp import Agent, InitializeResponse, NewSessionResponse, PromptResponse, run_agent
from acp.interfaces import Client
from acp.schema import ClientCapabilities, Implementation
from acp.stdio import stdio_streams
from acp.v2 import AgentSideConnection as V2AgentSideConnection
from acp.v2.schema import (
    AgentMessageChunk,
    IdleSessionStateUpdate,
)
from acp.v2.schema import (
    Implementation as V2Implementation,
)
from acp.v2.schema import (
    InitializeResponse as V2InitializeResponse,
)
from acp.v2.schema import (
    NewSessionResponse as V2NewSessionResponse,
)
from acp.v2.schema import (
    PromptResponse as V2PromptResponse,
)
from acp.v2.schema import (
    TextContentBlock as V2TextContentBlock,
)


class V1EchoAgent(Agent):
    def on_connect(self, conn: Client) -> None:
        self._conn = conn

    async def initialize(
        self,
        protocol_version: int,
        client_capabilities: ClientCapabilities | None = None,
        client_info: Implementation | None = None,
        **kwargs: Any,
    ) -> InitializeResponse:
        return InitializeResponse(protocol_version=protocol_version)

    async def new_session(self, cwd: str, **kwargs: Any) -> NewSessionResponse:
        return NewSessionResponse(session_id=uuid4().hex)

    async def prompt(self, session_id: str, prompt: list[Any], **kwargs: Any) -> PromptResponse:
        return PromptResponse(stop_reason="end_turn")


class V2EchoAgent:
    def on_connect(self, conn: V2AgentSideConnection) -> None:
        self._conn = conn

    async def initialize(self, protocol_version: int, **kwargs: Any) -> V2InitializeResponse:
        return V2InitializeResponse(
            protocol_version=protocol_version,
            info=V2Implementation(name="dual-version-echo", version="0.1.0"),
        )

    async def new_session(self, cwd: str, **kwargs: Any) -> V2NewSessionResponse:
        return V2NewSessionResponse(session_id=uuid4().hex)

    async def prompt(self, session_id: str, prompt: list[Any], **kwargs: Any) -> V2PromptResponse:
        for block in prompt:
            text = block.text if isinstance(block, V2TextContentBlock) else ""
            if text:
                await self._conn.session_update(
                    session_id,
                    AgentMessageChunk(
                        message_id=uuid4().hex,
                        content=V2TextContentBlock(text=text),
                    ),
                )
        await self._conn.session_update(session_id, IdleSessionStateUpdate(stop_reason="end_turn"))
        return V2PromptResponse()


def build_v1_agent() -> V1EchoAgent:
    return V1EchoAgent()


def build_v2_agent() -> V2EchoAgent:
    return V2EchoAgent()


async def _run_v2_agent() -> None:
    output_stream, input_stream = await stdio_streams()
    connection = V2AgentSideConnection(build_v2_agent(), input_stream, output_stream, listening=False)
    try:
        await connection.listen()
    finally:
        await asyncio.shield(connection.close())


async def main(protocol_version: int) -> None:
    if protocol_version == 1:
        await run_agent(build_v1_agent())
    else:
        await _run_v2_agent()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--protocol-version", type=int, choices=(1, 2), default=1)
    args = parser.parse_args()
    asyncio.run(main(args.protocol_version))
