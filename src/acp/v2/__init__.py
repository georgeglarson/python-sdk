"""Experimental support for the draft ACP v2 protocol.

Consumers must opt in through :mod:`acp.v2`; nothing here is re-exported from
the stable :mod:`acp` surface. The protocol and API may change incompatibly
while ACP v2 remains a draft.

Generated from ACP schema-v2.0.0-alpha.3.
"""

from . import schema
from .connection import AgentSideConnection
from .meta import AGENT_METHODS, CLIENT_METHODS, PROTOCOL_METHODS, PROTOCOL_VERSION
from .router import build_agent_router_v2

__all__ = [
    "AGENT_METHODS",
    "CLIENT_METHODS",
    "PROTOCOL_METHODS",
    "PROTOCOL_VERSION",
    "AgentSideConnection",
    "build_agent_router_v2",
    "schema",
]
