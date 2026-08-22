"""Agent-side request routing for the draft ACP v2 surface."""

from __future__ import annotations

from typing import Any

from pydantic import TypeAdapter

from ..exceptions import RequestError
from ..router import MessageRouter, Route, _resolve_handler, _warn_legacy_handler
from ..utils import model_to_kwargs, normalize_result
from .meta import AGENT_METHODS
from .schema import (
    AcceptNesNotification,
    CancelSessionNotification,
    CloseNesRequest,
    CloseSessionRequest,
    DeleteSessionRequest,
    DidChangeDocumentNotification,
    DidCloseDocumentNotification,
    DidFocusDocumentNotification,
    DidOpenDocumentNotification,
    DidSaveDocumentNotification,
    DisableProviderRequest,
    ForkSessionRequest,
    InitializeRequest,
    ListProvidersRequest,
    ListSessionsRequest,
    LoginAuthRequest,
    LogoutAuthRequest,
    MessageMcpNotification,
    MessageMcpRequest,
    NewSessionRequest,
    OtherSetSessionConfigOptionRequest,
    PromptRequest,
    RejectNesNotification,
    ResumeSessionRequest,
    SetProviderRequest,
    SetSessionConfigOptionBooleanRequest,
    SetSessionConfigOptionIdRequest,
    StartNesRequest,
    SuggestNesRequest,
)

__all__ = ["build_agent_router_v2"]

_SET_CONFIG_MODELS = (
    SetSessionConfigOptionIdRequest,
    SetSessionConfigOptionBooleanRequest,
    OtherSetSessionConfigOptionRequest,
)
_SET_CONFIG_ADAPTER = TypeAdapter(
    SetSessionConfigOptionIdRequest | SetSessionConfigOptionBooleanRequest | OtherSetSessionConfigOptionRequest
)


def _make_set_config_option_handler(agent: Any) -> Any:
    func, attr, legacy_api = _resolve_handler(agent, "set_config_option")
    if func is None:
        return None

    async def wrapper(params: Any) -> Any:
        if legacy_api:
            _warn_legacy_handler(agent, attr)
        request = _SET_CONFIG_ADAPTER.validate_python(params)
        if legacy_api:
            return await func(request)
        return await func(**model_to_kwargs(request, _SET_CONFIG_MODELS))

    return wrapper


def build_agent_router_v2(agent: Any, use_unstable_protocol: bool = False) -> MessageRouter:
    """Bind every agent-side method declared by the vendored v2 metadata."""
    router = MessageRouter(use_unstable_protocol=use_unstable_protocol)

    request_routes = (
        ("initialize", InitializeRequest, "initialize", False),
        ("auth_login", LoginAuthRequest, "login", False),
        ("providers_list", ListProvidersRequest, "list_providers", True),
        ("providers_set", SetProviderRequest, "set_provider", True),
        ("providers_disable", DisableProviderRequest, "disable_provider", True),
        ("session_new", NewSessionRequest, "new_session", False),
        ("session_prompt", PromptRequest, "prompt", False),
        ("mcp_message", MessageMcpRequest, "mcp_message", True),
        ("session_list", ListSessionsRequest, "list_sessions", False),
        ("session_delete", DeleteSessionRequest, "delete_session", False),
        ("session_fork", ForkSessionRequest, "fork_session", True),
        ("session_resume", ResumeSessionRequest, "resume_session", False),
        ("session_close", CloseSessionRequest, "close_session", False),
        ("auth_logout", LogoutAuthRequest, "logout", False),
        ("nes_start", StartNesRequest, "start_nes", False),
        ("nes_suggest", SuggestNesRequest, "suggest_nes", False),
        ("nes_close", CloseNesRequest, "close_nes", False),
    )
    for method_key, model, handler_name, unstable in request_routes:
        router.route_request(
            AGENT_METHODS[method_key],
            model,
            agent,
            handler_name,
            adapt_result=normalize_result,
            unstable=unstable,
        )

    router.add_route(
        Route(
            method=AGENT_METHODS["session_set_config_option"],
            func=_make_set_config_option_handler(agent),
            kind="request",
            adapt_result=normalize_result,
        )
    )

    notification_routes = (
        ("session_cancel", CancelSessionNotification, "cancel", False),
        ("mcp_message", MessageMcpNotification, "mcp_notification", True),
        ("nes_accept", AcceptNesNotification, "accept_nes", False),
        ("nes_reject", RejectNesNotification, "reject_nes", False),
        ("document_did_open", DidOpenDocumentNotification, "did_open_document", False),
        ("document_did_change", DidChangeDocumentNotification, "did_change_document", False),
        ("document_did_close", DidCloseDocumentNotification, "did_close_document", False),
        ("document_did_save", DidSaveDocumentNotification, "did_save_document", False),
        ("document_did_focus", DidFocusDocumentNotification, "did_focus_document", False),
    )
    for method_key, model, handler_name, unstable in notification_routes:
        router.route_notification(AGENT_METHODS[method_key], model, agent, handler_name, unstable=unstable)

    @router.handle_extension_request
    async def _handle_extension_request(name: str, payload: dict[str, Any]) -> Any:
        ext = getattr(agent, "ext_method", None)
        if ext is None:
            raise RequestError.method_not_found(f"_{name}")
        return await ext(name, payload)

    @router.handle_extension_notification
    async def _handle_extension_notification(name: str, payload: dict[str, Any]) -> None:
        ext = getattr(agent, "ext_notification", None)
        if ext is not None:
            await ext(name, payload)

    return router
