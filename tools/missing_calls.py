"""Calls that Discord documents but leaves out of its OpenAPI file."""


def ref(name):
    return {"$ref": f"#/components/schemas/{name}"}


def struct(required=(), **fields):
    return {"type": "object", "properties": fields, "required": list(required)}


def answers(**statuses):
    return {status.removeprefix("s"): {"content": {"application/json": {"schema": schema}}} if schema else {} for status, schema in statuses.items()}


def body(schema):
    return {"content": {"application/json": {"schema": schema}}}


def call(name, responses, **rest):
    return {"operationId": name, "responses": responses, "security": [{"BotToken": []}], **rest}


def path_arguments(**kinds):
    return [{"name": name, "in": "path", "schema": schema} for name, schema in kinds.items()]


ID = ref("SnowflakeType")
TEXT = {"type": "string"}
WHOLE = {"type": "integer"}
NUMBER = {"type": "number"}
PROVIDER_ID = {"name": "provider_id", "in": "query", "schema": TEXT}

SCHEMAS = {
    "SkuTypes": {"type": "integer", "oneOf": [{"title": title, "const": value} for title, value in
                 [("DURABLE", 2), ("CONSUMABLE", 3), ("SUBSCRIPTION", 5), ("SUBSCRIPTION_GROUP", 6)]]},
    "Sku": struct(["id", "type", "application_id", "name", "slug", "flags"],
                  id=ID, type=ref("SkuTypes"), application_id=ID, name=TEXT, slug=TEXT, flags=WHOLE),
    "ApplicationIdentity": struct(["user_id", "provider_type", "provider_issued_user_id"],
                                  user_id=ID, provider_type=TEXT, provider_id=TEXT, provider_issued_user_id=TEXT),
    "ApplicationIdentities": struct(["identities"], identities={"type": "array", "items": ref("ApplicationIdentity")}),
    "ApplicationIdentityProfile": struct(username={"type": ["string", "null"]}, metadata={},
                                         data={"oneOf": [{"type": "null"}, ref("ProfileData")]}),
    "ProfileData": struct(primary=ref("PrimaryProfileData"), dynamic={"type": "array", "items": ref("DynamicProfileField")}),
    "PrimaryProfileData": struct(
        season=TEXT, rank_name=TEXT, rank_image=ref("ProfileMedia"), highest_rank=TEXT, highest_rank_image=ref("ProfileMedia"),
        featured_played_character=TEXT, featured_played_character_image=ref("ProfileMedia"), playtime_hours=NUMBER,
        **{name: WHOLE for name in ["total_wins", "current_period_wins", "total_games", "current_period_games", "total_kills",
                                    "current_period_kills", "total_assists", "current_period_assists", "total_deaths", "current_period_deaths"]}),
    "DynamicProfileFieldTypes": {"type": "integer", "oneOf": [{"title": "STRING", "const": 1}, {"title": "NUMBER", "const": 2}, {"title": "MEDIA", "const": 3}]},
    "DynamicProfileField": struct(["type", "name", "value"], type=ref("DynamicProfileFieldTypes"), name=TEXT, value={}),
    "ProfileMedia": struct(["url"], url=TEXT),
}

PROFILE = "/applications/{application_id}/users/{user_id}/identities/{provider_issued_user_id}/profile"
IDENTITIES = "/users/{user_id}/application-identities/{application_id}"

PATHS = {
    "/applications/{application_id}/skus": {
        "parameters": path_arguments(application_id=ID),
        "get": call("list_skus", answers(s200={"type": "array", "items": ref("Sku")})),
    },
    PROFILE: {
        "parameters": path_arguments(application_id=ID, user_id=ID, provider_issued_user_id=TEXT),
        "get": call("get_application_identity_profile", answers(s200=ref("ApplicationIdentityProfile"))),
        "patch": call("update_application_identity_profile", answers(s201=ref("ApplicationIdentityProfile"), s204=None),
                      requestBody=body(struct(username=TEXT, data=ref("ProfileData")))),
    },
    IDENTITIES: {
        "parameters": path_arguments(user_id=ID, application_id=ID),
        "get": call("list_user_application_identities", answers(s200=ref("ApplicationIdentities"))),
    },
    "/applications/{application_id}/application-identities/{provider_type}/{provider_issued_user_id}": {
        "parameters": path_arguments(application_id=ID, provider_type=TEXT, provider_issued_user_id=TEXT),
        "get": call("list_application_identities", answers(s200=ref("ApplicationIdentities")), parameters=[PROVIDER_ID]),
    },
    IDENTITIES + "/{provider_type}/{provider_issued_user_id}/delete": {
        "parameters": path_arguments(user_id=ID, application_id=ID, provider_type=TEXT, provider_issued_user_id=TEXT),
        "post": call("delete_application_identity", answers(s204=None), requestBody=body(struct(provider_id=TEXT))),
    },
}
