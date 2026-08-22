"""Version-specific names for inline variants in the ACP v2 draft schema.

The tuples follow schema order. They are intentionally separate from v1 because
equal member counts do not imply equal members; tests bind each name to the
member's discriminator, reference, and title identity.
"""

UNION_VARIANT_MODELS_V2: dict[str, tuple[str | None, ...]] = {
    "AgentResponse": ("AgentResponseMessage", "AgentErrorMessage"),
    "AuthMethod": ("TerminalAuthMethod", "AgentAuthMethod", "OtherAuthMethod"),
    "AvailableCommandInput": ("TextAvailableCommandInput", "OtherAvailableCommandInput"),
    "ClientResponse": ("ClientResponseMessage", "ClientErrorMessage"),
    "ContentBlock": (
        "TextContentBlock",
        "ImageContentBlock",
        "AudioContentBlock",
        "ResourceContentBlock",
        "EmbeddedResourceContentBlock",
        "OtherContentBlock",
    ),
    "CreateElicitationRequest": (
        "CreateFormSessionElicitationRequest",
        "CreateFormRequestElicitationRequest",
        "CreateUrlSessionElicitationRequest",
        "CreateUrlRequestElicitationRequest",
        "CreateOtherElicitationRequest",
    ),
    "CreateElicitationResponse": (
        "AcceptElicitationResponse",
        "DeclineElicitationResponse",
        "CancelElicitationResponse",
        "OtherElicitationResponse",
    ),
    "DiffChange": (
        "AddDiffChange",
        "DeleteDiffChange",
        "ModifyDiffChange",
        "MoveDiffChange",
        "CopyDiffChange",
        "OtherDiffChange",
    ),
    "ElicitationFormMode": ("ElicitationFormSessionMode", "ElicitationFormRequestMode"),
    "ElicitationPropertySchema": (
        "ElicitationStringPropertySchema",
        "ElicitationNumberPropertySchema",
        "ElicitationIntegerPropertySchema",
        "ElicitationBooleanPropertySchema",
        "ElicitationMultiSelectPropertySchema",
        "ElicitationOtherPropertySchema",
    ),
    "ElicitationUrlMode": ("ElicitationUrlSessionMode", "ElicitationUrlRequestMode"),
    "McpServer": ("HttpMcpServer", "AcpMcpServer", "StdioMcpServer", "OtherMcpServer"),
    "MultiSelectItems": ("StringMultiSelectItems", "OtherMultiSelectItems", None),
    "NesSuggestion": (
        "NesEditSuggestionVariant",
        "NesJumpSuggestionVariant",
        "NesRenameSuggestionVariant",
        "NesSearchAndReplaceSuggestionVariant",
        "OtherNesSuggestion",
    ),
    "PlanUpdateContent": (
        "PlanUpdateItems",
        "PlanUpdateFile",
        "PlanUpdateMarkdown",
        "OtherPlanUpdateContent",
    ),
    "ReplayFrom": ("ReplayFromStartVariant", "OtherReplayFrom"),
    "RequestPermissionOutcome": (
        "CancelledPermissionOutcome",
        "SelectedPermissionOutcomeVariant",
        "OtherPermissionOutcome",
    ),
    "RequestPermissionSubject": (
        "ToolCallPermissionSubjectVariant",
        "CommandPermissionSubjectVariant",
        "OtherPermissionSubject",
    ),
    "SessionConfigOption": (
        "SessionConfigOptionSelect",
        "SessionConfigOptionBoolean",
        "OtherSessionConfigOption",
    ),
    "SessionUpdate": (
        "UserMessageChunk",
        "UserMessageUpdate",
        "AgentMessageChunk",
        "AgentMessageUpdate",
        "AgentThoughtChunk",
        "AgentThoughtUpdate",
        "RunningSessionStateUpdate",
        "IdleSessionStateUpdate",
        "RequiresActionSessionStateUpdate",
        "OtherSessionStateUpdate",
        "ToolCallContentChunkUpdate",
        "ToolCallProgress",
        "TerminalStatusUpdate",
        "TerminalOutputChunkUpdate",
        "AgentPlanUpdate",
        "AgentPlanRemovedUpdate",
        "AvailableCommandsUpdate",
        "ConfigOptionUpdate",
        "SessionInfoUpdate",
        "UsageUpdate",
        "CompactionUpdate",
        "CompactionSummaryChunkUpdate",
        "OtherSessionUpdate",
    ),
    "SetSessionConfigOptionRequest": (
        "SetSessionConfigOptionIdRequest",
        "SetSessionConfigOptionBooleanRequest",
        "OtherSetSessionConfigOptionRequest",
    ),
    "StateUpdate": (
        "RunningSessionState",
        "IdleSessionState",
        "RequiresActionSessionState",
        "OtherStateUpdate",
    ),
    "ToolCallContent": (
        "ContentToolCallContent",
        "DiffToolCallContent",
        "TerminalToolCallContent",
        "OtherToolCallContent",
    ),
}

EXTENSIBLE_UNIONS_V2 = {
    name: next(
        variant for variant in variants if variant and variant.startswith(("Other", "CreateOther", "ElicitationOther"))
    )
    for name, variants in UNION_VARIANT_MODELS_V2.items()
    if any(variant and variant.startswith(("Other", "CreateOther", "ElicitationOther")) for variant in variants)
}

STRING_ENUM_TYPES_V2 = (
    "PermissionOptionKind",
    "PlanEntryPriority",
    "PlanEntryStatus",
    "StopReason",
    "ToolCallStatus",
    "ToolKind",
    "ElicitationSchemaType",
    "NesDiagnosticSeverity",
    "NesRejectReason",
    "NesTriggerKind",
    "PositionEncodingKind",
    "Role",
    "StringFormat",
    "TextDocumentSyncKind",
    "CompactionStatus",
    "DiffFileType",
    "DiffPatchFormat",
    "IconTheme",
)
