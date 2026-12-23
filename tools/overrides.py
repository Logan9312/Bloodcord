KEYWORDS = {"match", "region"}

SKIPPED_CALLS = {
    "create_interaction_response": "written by hand in api/interactions.blood, where the response is one enum",
    "get_guild_widget_png": "an image to link to, not JSON to read",
    "deprecated_list_pins": "replaced by list_pins",
    "deprecated_create_pin": "replaced by create_pin",
    "deprecated_delete_pin": "replaced by delete_pin",
}

SKIPPED_EVENTS = {
    "HELLO": "handled by the gateway client",
    "RECONNECT": "handled by the gateway client",
    "INVALID_SESSION": "handled by the gateway client",
}

ONE_TYPE = {
    "Channel": "GuildChannelResponse PrivateChannelResponse PrivateGroupChannelResponse ThreadResponse CreatedThreadResponse",
    "ChannelEdit": "UpdateDMRequestPartial UpdateGroupDMRequestPartial UpdateGuildChannelRequestPartial UpdateThreadRequestPartial",
    "GuildChannelCreate": "CreateGuildChannelRequest",
    "ThreadCreate": "CreateForumThreadRequest CreateTextThreadWithoutMessageRequest",
    "ThreadFromMessageCreate": "CreateTextThreadWithMessageRequest",
    "PermissionOverwrite": "ChannelPermissionOverwriteRequest ChannelPermissionOverwriteResponse",
    "ForumTag": "ForumTagResponse UpdateThreadTagRequest CreateOrUpdateThreadTagRequest",
    "DefaultReactionEmoji": "DefaultReactionEmojiResponse UpdateDefaultReactionEmojiRequest",
    "Message": "MessageResponse BasicMessageResponse SearchMessageResponse",
    "MessageCreate": "MessageCreateRequest BaseCreateMessageCreateRequest IncomingWebhookInteractionRequest",
    "MessageEdit": "MessageEditRequestPartial IncomingWebhookUpdateRequestPartial IncomingWebhookUpdateForInteractionCallbackRequestPartial",
    "WebhookMessageCreate": "IncomingWebhookRequestPartial",
    "AllowedMentions": "MessageAllowedMentionsRequest",
    "MessageInteractionMetadata": "ApplicationCommandInteractionMetadataResponse MessageComponentInteractionMetadataResponse ModalSubmitInteractionMetadataResponse",
    "Attachment": "MessageAttachmentResponse AttachmentResponse",
    "AttachmentEdit": "MessageAttachmentRequest",
    "Embed": "RichEmbed MessageEmbedResponse",
    "EmbedAudio": "RichEmbedAudio MessageEmbedAudioResponse",
    "EmbedAuthor": "RichEmbedAuthor MessageEmbedAuthorResponse",
    "EmbedField": "RichEmbedField MessageEmbedFieldResponse",
    "EmbedFooter": "RichEmbedFooter MessageEmbedFooterResponse",
    "EmbedImage": "RichEmbedImage RichEmbedThumbnail MessageEmbedImageResponse",
    "EmbedProvider": "RichEmbedProvider MessageEmbedProviderResponse",
    "EmbedVideo": "RichEmbedVideo MessageEmbedVideoResponse",
    "User": "UserResponse UserPIIResponse",
    "GuildMember": "GuildMemberResponse PrivateGuildMemberResponse",
    "Role": "GuildRoleResponse",
    "RoleColors": "RoleColors GuildRoleColorsResponse GuildTemplateRoleColorsResponse",
    "RoleTags": "GuildRoleTagsResponse",
    "RoleCreate": "CreateRoleRequest",
    "RoleEdit": "UpdateRoleRequestPartial",
    "RolePosition": "UpdateRolePositionsRequest",
    "PartialEmoji": "MessageReactionEmojiResponse ComponentEmojiResponse ComponentEmojiForRequest PollEmoji PollEmojiCreateRequest SettingsEmojiResponse",
    "Sticker": "GuildStickerResponse StandardStickerResponse",
    "StickerItem": "MessageStickerItemResponse",
    "Invite": "FriendInviteResponse GroupDMInviteResponse GuildInviteResponse",
    "InviteCreate": "CreateGroupDMInviteRequest CreateGuildInviteRequest",
    "Webhook": "ApplicationIncomingWebhookResponse ChannelFollowerWebhookResponse GuildIncomingWebhookResponse",
    "Integration": "DiscordIntegrationResponse ExternalConnectionIntegrationResponse GuildSubscriptionIntegrationResponse",
    "PartialIntegration": "PartialDiscordIntegrationResponse PartialExternalConnectionIntegrationResponse PartialGuildSubscriptionIntegrationResponse",
    "Application": "ApplicationResponse PrivateApplicationResponse",
    "ApplicationEdit": "ApplicationUpdateFormPartial",
    "PartialApplication": "BasicApplicationResponseWithBot",
    "AutoModerationRule": "DefaultKeywordRuleResponse KeywordRuleResponse MLSpamRuleResponse MentionSpamRuleResponse UserProfileRuleResponse",
    "AutoModerationRuleCreate": "DefaultKeywordListUpsertRequest KeywordUpsertRequest MLSpamUpsertRequest MentionSpamUpsertRequest UserProfileUpsertRequest",
    "AutoModerationRuleEdit": "DefaultKeywordListUpsertRequestPartial KeywordUpsertRequestPartial MLSpamUpsertRequestPartial MentionSpamUpsertRequestPartial UserProfileUpsertRequestPartial",
    "AutoModerationAction": "BlockMessageAction FlagToChannelAction QuarantineUserAction UserCommunicationDisabledAction BlockMessageActionResponse FlagToChannelActionResponse QuarantineUserActionResponse UserCommunicationDisabledActionResponse",
    "AutoModerationActionMetadata": "BlockMessageActionMetadata FlagToChannelActionMetadata QuarantineUserActionMetadata UserCommunicationDisabledActionMetadata BlockMessageActionMetadataResponse FlagToChannelActionMetadataResponse QuarantineUserActionMetadataResponse UserCommunicationDisabledActionMetadataResponse",
    "AutoModerationTriggerMetadata": "DefaultKeywordListTriggerMetadata KeywordTriggerMetadata MLSpamTriggerMetadata MentionSpamTriggerMetadata UserProfileMetadata DefaultKeywordListTriggerMetadataResponse KeywordTriggerMetadataResponse MLSpamTriggerMetadataResponse MentionSpamTriggerMetadataResponse UserProfileMetadataResponse",
    "GuildScheduledEvent": "ExternalScheduledEventResponse StageScheduledEventResponse VoiceScheduledEventResponse ScheduledEventResponse",
    "GuildScheduledEventCreate": "ExternalScheduledEventCreateRequest StageScheduledEventCreateRequest VoiceScheduledEventCreateRequest",
    "GuildScheduledEventEdit": "ExternalScheduledEventPatchRequestPartial StageScheduledEventPatchRequestPartial VoiceScheduledEventPatchRequestPartial",
    "GuildScheduledEventEntityMetadata": "EntityMetadataExternal EntityMetadataStageInstance EntityMetadataVoice EntityMetadataExternalResponse EntityMetadataStageInstanceResponse EntityMetadataVoiceResponse",
    "GuildScheduledEventExceptionEdit": "GuildScheduledEventExceptionPatchRequestPartial",
    "RecurrenceRuleNWeekday": "ByNWeekday ByNWeekdayResponse",
    "GuildEdit": "GuildPatchRequestPartial",
    "WelcomeScreenEdit": "WelcomeScreenPatchRequestPartial",
    "WelcomeScreen": "GuildWelcomeScreenResponse",
    "WelcomeScreenChannel": "GuildWelcomeChannel GuildWelcomeScreenChannelResponse",
    "GuildOnboardingEdit": "UpdateGuildOnboardingRequest",
    "OnboardingPromptEdit": "UpdateOnboardingPromptRequest",
    "OnboardingPromptOptionEdit": "OnboardingPromptOptionRequest",
    "SoundboardSoundCreate": "SoundboardCreateRequest",
    "SoundboardSoundEdit": "SoundboardPatchRequestPartial",
    "CurrentUserEdit": "BotAccountPatchRequest",
    "CurrentVoiceStateEdit": "UpdateSelfVoiceStateRequestPartial",
    "VoiceStateEdit": "UpdateVoiceStateRequestPartial",
    "ApplicationCommandEdit": "ApplicationCommandPatchRequestPartial",
    "ApplicationCommandCreate": "ApplicationCommandCreateRequest ApplicationCommandUpdateRequest",
    "ApplicationCommandOption": "ApplicationCommandAttachmentOption ApplicationCommandBooleanOption ApplicationCommandChannelOption ApplicationCommandIntegerOption ApplicationCommandMentionableOption ApplicationCommandNumberOption ApplicationCommandRoleOption ApplicationCommandStringOption ApplicationCommandSubcommandGroupOption ApplicationCommandSubcommandOption ApplicationCommandUserOption ApplicationCommandAttachmentOptionResponse ApplicationCommandBooleanOptionResponse ApplicationCommandChannelOptionResponse ApplicationCommandIntegerOptionResponse ApplicationCommandMentionableOptionResponse ApplicationCommandNumberOptionResponse ApplicationCommandRoleOptionResponse ApplicationCommandStringOptionResponse ApplicationCommandSubcommandGroupOptionResponse ApplicationCommandSubcommandOptionResponse ApplicationCommandUserOptionResponse",
    "ApplicationCommandOptionChoice": "ApplicationCommandOptionIntegerChoice ApplicationCommandOptionNumberChoice ApplicationCommandOptionStringChoice ApplicationCommandOptionIntegerChoiceResponse ApplicationCommandOptionNumberChoiceResponse ApplicationCommandOptionStringChoiceResponse",
    "ApplicationCommandPermission": "ApplicationCommandPermission CommandPermissionResponse",
    "GuildApplicationCommandPermissions": "CommandPermissionsResponse",
    "SelectDefaultValue": "ChannelSelectDefaultValue RoleSelectDefaultValue UserSelectDefaultValue ChannelSelectDefaultValueResponse RoleSelectDefaultValueResponse UserSelectDefaultValueResponse",
    "SelectOption": "StringSelectOptionForRequest StringSelectOptionResponse",
    "UnfurledMedia": "UnfurledMediaRequest UnfurledMediaRequestWithAttachmentReferenceRequired UnfurledMediaResponse",
    "FormField": "TermsFormFieldResponse TextInputFormFieldResponse ParagraphFormFieldResponse MultipleChoiceFormFieldResponse",
    "PollMedia": "PollMedia PollMediaCreateRequest PollMediaResponse",
    "PollAnswer": "PollAnswerCreateRequest PollAnswerResponse",
    "PrivateChannelCreate": "CreatePrivateChannelRequest",
    "EntitlementCreate": "CreateEntitlementRequestData",
    "LobbyMessageCreate": "SDKMessageRequest",
    "ActivityLocation": "GuildChannelLocation PrivateChannelLocation",
    "GuildSearchResult": "GuildSearchResponse",
    "GatewayUrl": "GatewayResponse",
    "SessionStartLimit": "GatewayBotSessionStartLimitResponse",
    "Modal": "ModalInteractionCallbackRequestData",
    "SkuPurchaseEligibility": "SocialLayerSKUPurchaseEligibilityCallbackData",
    "ThreadSearchResult": "ThreadSearchResponse",
}

SCHEMAS_WITHOUT_CONTENT = {"CollapsibleComponentResponse", "OverflowMenuComponentResponse"}

COMPONENT_STRUCTS = {"File": "FileComponent"}

SINGLE_COMPONENT_FIELDS = {("Section", "accessory"): "SectionAccessory", ("Label", "component"): "LabelComponent"}

ENUM_NAMES = {
    "ActionTypes": "ApplicationWebhookEventType",
    "AfkTimeouts": "AfkTimeout",
    "ApplicationIntegrationType": "InstallType",
    "AutomodActionType": "AutoModerationActionType",
    "AutomodEventType": "AutoModerationEventType",
    "AutomodKeywordPresetType": "AutoModerationKeywordPreset",
    "AutomodTriggerType": "AutoModerationTriggerType",
    "ButtonStyleTypes": "ButtonStyle",
    "ChannelPermissionOverwrites": "PermissionOverwriteType",
    "ConnectedAccountProviders": "ConnectedAccountProvider",
    "EntitlementTenantFulfillmentStatusResponse": "EntitlementFulfillmentStatus",
    "GuildExplicitContentFilterTypes": "GuildExplicitContentFilter",
    "GuildFeatures": "GuildFeature",
    "GuildScheduledEventPrivacyLevels": "GuildScheduledEventPrivacyLevel",
    "GuildScheduledEventStatuses": "GuildScheduledEventStatus",
    "GuildScheduledEventUserResponses": "GuildScheduledEventUserResponse",
    "IntegrationExpireBehaviorTypes": "IntegrationExpireBehavior",
    "IntegrationExpireGracePeriodTypes": "IntegrationExpireGracePeriod",
    "MenuActionItemStyleTypes": "MenuActionItemStyle",
    "MessageComponentSeparatorSpacingSize": "SeparatorSpacing",
    "MessageComponentTypes": "ComponentType",
    "OAuth2Scopes": "OAuth2Scope",
    "PremiumGuildTiers": "PremiumGuildTier",
    "RecurrenceRuleFrequencies": "RecurrenceRuleFrequency",
    "RecurrenceRuleMonths": "RecurrenceRuleMonth",
    "RecurrenceRuleWeekdays": "RecurrenceRuleWeekday",
    "SnowflakeSelectDefaultValueTypes": "SelectDefaultValueType",
    "StageInstancesPrivacyLevels": "StageInstancePrivacyLevel",
    "SubscriptionResponseStatusType": "SubscriptionStatus",
    "TargetUsersJobStatusTypes": "TargetUsersJobState",
    "TeamMemberRoles": "TeamMemberRole",
    "TeamMembershipStates": "TeamMembershipState",
    "TextInputStyleTypes": "TextInputStyle",
    "ThumbnailComponentSizes": "ThumbnailSize",
    "VerificationLevels": "VerificationLevel",
    "VideoQualityModes": "VideoQualityMode",
}

MISSING_ENUM_VALUES = {"ChannelTypes": [("GUILD_MEDIA", 16)], "MessageReferenceType": [("FORWARD", 1)]}

MISSING_FIELDS = {
    "ThreadMember": {"presence": {"type": ["object", "null"]}},
    "ApplicationCommandCreate": {"nsfw": {"type": "boolean"}},
    "ApplicationCommandEdit": {"nsfw": {"type": "boolean"}},
}

PLAIN_TEXT_ENUMS = {"AvailableLocalesEnum"}

FIELD_TYPES = {
    ("RoleTags", "premium_subscriber"): "NullFlag",
    ("RoleTags", "available_for_purchase"): "NullFlag",
    ("RoleTags", "guild_connections"): "NullFlag",
    ("ThreadMember", "presence"): "PresenceUpdateEvent",
    ("GetEntitlementsQuery", "sku_ids"): "Vec<Snowflake>",
    ("GetCurrentUserApplicationEntitlementsQuery", "sku_ids"): "Vec<Snowflake>",
    ("PruneGuild", "include_roles"): "Vec<Snowflake>",
    ("PreviewPruneGuildQuery", "include_roles"): "Vec<Snowflake>",
    ("Message", "nonce"): "AnyJson",
    ("MessageCreate", "nonce"): "str",
    ("ApplicationCommandOptionChoice", "value"): "AnyJson",
    ("ApplicationCommandOption", "min_value"): "AnyJson",
    ("ApplicationCommandOption", "max_value"): "AnyJson",
    ("ApplicationOAuth2InstallParams", "permissions"): "str",
    ("ApplicationRoleConnectionsMetadataItem", "name_localizations"): "Map<str, str>",
    ("ApplicationRoleConnectionsMetadataItem", "description_localizations"): "Map<str, str>",
    ("ApplicationCommandCreate", "default_member_permissions"): "str",
    ("ApplicationCommandEdit", "default_member_permissions"): "str",
    ("PermissionOverwrite", "allow"): "str",
    ("PermissionOverwrite", "deny"): "str",
    ("SetChannelPermissionOverwrite", "allow"): "str",
    ("SetChannelPermissionOverwrite", "deny"): "str",
    ("Integration", "id"): "Snowflake",
    ("FormField", "response"): "AnyJson",
    ("InviteCreate", "role_ids"): "Vec<Snowflake>",
    ("InviteCreate", "target_user_ids"): "Vec<Snowflake>",
    ("ThreadSearchQuery", "tag"): "Vec<Snowflake>",
    ("LobbyMessageCreate", "nonce"): "str",
}

ALWAYS_NULL = {("WidgetMember", "avatar")}

SENT_WHEN_EMPTY = {("AllowedMentions", "parse")}

COMMA_SEPARATED = {
    ("get_entitlements", "sku_ids"),
    ("get_current_user_application_entitlements", "sku_ids"),
    ("preview_prune_guild", "include_roles"),
}

RETIRED_CALLS = {
    ("PATCH", "/guilds/{}/members/@me/nick"): "deprecated for update_my_guild_member",
    ("PUT", "/applications/{}/guilds/{}/commands/permissions"): "disabled by Discord",
}

NOT_ALWAYS_SENT = {
    "Application": {"flags", "flags_new"},
    "Channel": {"flags"},
    "CustomClientTheme": {"base_theme"},
    "Emoji": {"animated", "available", "managed", "require_colons", "roles"},
    "Entitlement": {"user_id"},
    "Guild": {"max_members", "max_stage_video_channel_users", "max_video_channel_users", "premium_subscription_count", "region", "stickers", "widget_enabled"},
    "GuildMember": {"user", "mute", "deaf", "joined_at", "pending", "flags"},
    "GuildWithCounts": {"max_members", "max_stage_video_channel_users", "max_video_channel_users", "premium_subscription_count", "region", "stickers", "widget_enabled"},
    "InviteApplication": {"description", "flags", "flags_new", "verify_key"},
    "Message": {"components", "flags"},
    "Poll": {"expiry", "results"},
    "ThreadMember": {"id", "user_id"},
    "User": {"flags", "public_flags"},
    "Webhook": {"name"},
}

EDIT_BODIES_FOR_PUT = {"put_guilds_onboarding", "set_guild_application_command_permissions", "update_guild_incident_actions", "update_voice_channel_status"}

ALWAYS_HAS_REPLY = {"create_channel_invite"}

BODY_SCHEMA = {"execute_webhook": "IncomingWebhookRequestPartial"}

REPLIES_THAT_ARE_ERRORS = {"SearchIndexNotReadyResponse"}

ATTACHES_FILES = {"create_thread", "execute_webhook"}

HAND_USED_REQUESTS = [
    "ModalInteractionCallbackRequestData",
    "SocialLayerSKUPurchaseEligibilityCallbackData",
]

DOC_TYPES = {
    "resources/audit-log#audit-log-entry-object": "AuditLogEntry",
    "resources/auto-moderation#auto-moderation-action-object": "AutoModerationAction",
    "resources/auto-moderation#auto-moderation-rule-object": "AutoModerationRule",
    "resources/auto-moderation#auto-moderation-rule-object-trigger-types": "AutoModerationTriggerType",
    "resources/channel#channel-object": "Channel",
    "resources/channel#thread-member-object": "ThreadMember",
    "resources/emoji#emoji-object": "Emoji",
    "resources/entitlement#entitlement-object": "Entitlement",
    "resources/guild#guild-member-object": "GuildMember",
    "resources/guild#guild-object": "Guild",
    "resources/guild#integration-object": "Integration",
    "resources/guild#unavailable-guild-object": "UnavailableGuild",
    "resources/guild-scheduled-event#guild-scheduled-event-object": "GuildScheduledEvent",
    "resources/message#message-object": "Message",
    "resources/soundboard#soundboard-sound-object": "SoundboardSound",
    "resources/stage-instance#stage-instance-object": "StageInstance",
    "resources/sticker#sticker-object": "Sticker",
    "resources/subscription#subscription-object": "Subscription",
    "resources/user#avatar-decoration-data-object": "UserAvatarDecoration",
    "resources/user#collectibles": "UserCollectibles",
    "resources/user#user-object": "User",
    "resources/voice#voice-state-object": "VoiceState",
    "topics/permissions#role-object": "Role",
    "interactions/application-commands#application-command-permissions-object-guild-application-command-permissions-structure": "GuildApplicationCommandPermissions",
    "interactions/receiving-and-responding#interaction-object-interaction-structure": "Interaction",
    "events/gateway-events#presence": "PresenceUpdateEvent",
    "events/gateway-events#presence-update": "PresenceUpdateEvent",
}

HAND_WRITTEN_DOC_TYPES = {"Interaction", "UnavailableGuild"}

EVENT_NOT_ALWAYS_SENT = {"PRESENCE_UPDATE": {"guild_id"}}

EVENT_FIELD_TYPES = {
    ("Activity", "buttons"): "Vec<str>",
    ("VOICE_CHANNEL_EFFECT_SEND", "emoji"): "PartialEmoji",
    ("Activity", "type"): "ActivityType",
    ("MESSAGE_REACTION_ADD", "emoji"): "PartialEmoji",
    ("MESSAGE_REACTION_REMOVE", "emoji"): "PartialEmoji",
    ("MESSAGE_REACTION_REMOVE_EMOJI", "emoji"): "PartialEmoji",
    ("GUILD_MEMBERS_CHUNK", "not_found"): "Vec<Snowflake>",
    ("INVITE_CREATE", "target_application"): "InviteApplication",
    ("READY", "application"): "ReadyApplication",
    ("PRESENCE_UPDATE", "user"): "PartialUser",
    ("VOICE_CHANNEL_EFFECT_SEND", "sound_id"): "AnyJson",
}

EVENT_PAYLOADS = {
    "THREAD_DELETE": [("id", "Snowflake"), ("guild_id", "Snowflake"), ("parent_id", "Option<Snowflake>"), ("type", "ChannelType")],
}

EVENT_DECODERS = {"Interaction": "Interaction.from_json_str(json)?"}

EVENT_SAME_AS = {"MESSAGE_UPDATE": "MESSAGE_CREATE"}

EXTRA_EVENT_FIELDS = {"THREAD_CREATE": [("newly_created", "Option<bool>")]}
