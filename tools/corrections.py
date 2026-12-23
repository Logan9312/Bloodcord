ENUMS_ONLY_IN_THE_DOCS = {
    "ActivityType": [("Playing", 0), ("Streaming", 1), ("Listening", 2), ("Watching", 3), ("Custom", 4), ("Competing", 5)],
    "PresenceStatus": [("Online", "online"), ("Idle", "idle"), ("Dnd", "dnd"), ("Invisible", "invisible"), ("Offline", "offline")],
    "StatusDisplayType": [("Name", 0), ("State", 1), ("Details", 2)],
    "VoiceEffectAnimationType": [("Premium", 0), ("Basic", 1)],
    "EmbedType": [(name, name.lower()) for name in ("Rich", "Image", "Video", "Audio", "Gifv", "Article", "Link")] + [("PollResult", "poll_result"), ("Components", "components")],
}

UNDOCUMENTED_LOCALES = [("Arabic", "ar"), ("Hebrew", "he")]

MISSING_ENUM_VALUES = {"ChannelTypes": [("GUILD_MEDIA", 16)], "MessageReferenceType": [("FORWARD", 1)]}

MISSING_FIELDS = {
    "Channel": {"app_permissions": {"type": "string"}},
    "ThreadMember": {"presence": {"type": ["object", "null"]}},
    "ApplicationCommandCreate": {"nsfw": {"type": "boolean"}},
    "ApplicationCommandEdit": {"nsfw": {"type": "boolean"}},
}

UNDOCUMENTED_FLAGS = {"CreateLobby", "CreateOrJoinLobby", "EditLobby", "Lobby", "ThreadMember"}

ALWAYS_NULL = {("WidgetMember", "avatar")}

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
    "Lobby": {"flags"},
    "Message": {"components", "flags"},
    "Poll": {"expiry", "results"},
    "ThreadMember": {"id", "user_id"},
    "User": {"flags", "public_flags"},
    "Webhook": {"name"},
}

ALWAYS_HAS_REPLY = {"create_channel_invite"}

EVENT_NOT_ALWAYS_SENT = {"Activity": {"created_at"}, "PRESENCE_UPDATE": {"guild_id"}}

EVENT_PAYLOADS = {
    "THREAD_DELETE": [("id", "ChannelId"), ("guild_id", "GuildId"), ("parent_id", "Option<ChannelId>"), ("type", "ChannelType")],
}

EXTRA_EVENT_FIELDS = {"THREAD_CREATE": [("newly_created", "Option<bool>")]}

BODY_SCHEMA = {"execute_webhook": "IncomingWebhookRequestPartial"}

COMMA_SEPARATED = {
    ("get_entitlements", "sku_ids"),
    ("get_current_user_application_entitlements", "sku_ids"),
    ("preview_prune_guild", "include_roles"),
}

ATTACHES_FILES = {"create_thread", "execute_webhook"}
