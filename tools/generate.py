#!/usr/bin/env python3
import argparse
import json
import pathlib
import re
import sys
import tarfile
import urllib.request

import corrections as c
import docs_events
import docs_flags
import missing_calls
import overrides as o
import tracked

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "api" / "generated"
CACHE = ROOT / ".blood" / "discord"
METHODS = ("get", "post", "put", "patch", "delete")
SPEC = "discord/discord-api-spec"
DOCS = "discord/discord-api-docs"

CHECKED_ELSEWHERE = {"ENUMS_ONLY_IN_THE_DOCS", "ID_FIELDS", "ONE_TYPE", "RETIRED_CALLS"}

tracked.track(c)
tracked.track(o)


class Unhandled(Exception):
    pass


def fetch(url, revision):
    cached = CACHE / revision / url.rsplit("/", 1)[-1]
    if revision == "main" or not cached.exists():
        with urllib.request.urlopen(url) as reply:
            cached.parent.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(reply.read())
    return cached


def fetch_docs(revision):
    with tarfile.open(fetch(f"https://codeload.github.com/{DOCS}/tar.gz/{revision}", revision)) as archive:
        pages = {entry.name.split("/", 1)[1]: entry for entry in archive if entry.name.endswith(".mdx")}
        return {name: archive.extractfile(entry).read().decode() for name, entry in pages.items() if name.startswith("developers/")}


def without_names(path):
    return re.sub(r"\{[^}]*\}", "{}", path.split("?")[0])


def check_documented_calls(spec, docs):
    known = {(method.upper(), without_names(path)) for path, item in spec["paths"].items() for method in item}
    documented = {(method, without_names(re.sub(r"\]\([^)]*\)|[\[\\\]]", "", route)))
                  for page in docs.values() for method, route in re.findall(r'<Route method="(\w+)">(.*?)</Route>', page)}
    if len(documented) < 200:
        raise Unhandled("the docs no longer list their calls the way this generator reads them")
    missing = documented - known - set(c.RETIRED_CALLS)
    if missing:
        raise Unhandled(f"the docs have calls that the OpenAPI file lacks; add them to missing_calls.py: {sorted(missing)}")
    if set(c.RETIRED_CALLS) - documented:
        raise Unhandled(f"RETIRED_CALLS lists calls the docs no longer have: {set(c.RETIRED_CALLS) - documented}")


def add_missing_calls(spec):
    for ours, theirs in [(missing_calls.PATHS, spec["paths"]), (missing_calls.SCHEMAS, spec["components"]["schemas"])]:
        if set(ours) & set(theirs):
            raise Unhandled(f"Discord's OpenAPI file now has {set(ours) & set(theirs)}; remove them from missing_calls.py")
        theirs.update(ours)
    for name, listed in c.ENUMS_ONLY_IN_THE_DOCS.items():
        if name in spec["components"]["schemas"]:
            raise Unhandled(f"Discord's OpenAPI file now has {name}; remove it from ENUMS_ONLY_IN_THE_DOCS")
        spec["components"]["schemas"][name] = {"oneOf": [{"title": title, "const": value} for title, value in listed]}


def pascal(text):
    parts = re.split(r"[^A-Za-z0-9]+", text)
    return "".join(part[0].upper() + (part[1:].lower() if part.isupper() else part[1:]) for part in parts if part)


def identifier(name):
    return f"r#{name}" if name in o.KEYWORDS else name


def type_names(kind):
    return re.findall(r"\w+", re.sub(r"\bFlags<\w+>", "", kind or ""))


def ref_name(schema):
    return schema["$ref"].rsplit("/", 1)[-1] if "$ref" in schema else None


class Struct:
    def __init__(self, name):
        self.name = name
        self.schemas = []
        self.is_input = False
        self.is_edit = False


class Generator:
    identifier = staticmethod(identifier)

    def __init__(self, spec):
        self.paths = spec["paths"]
        self.schemas = spec["components"]["schemas"]
        self.received = set()
        self.enums = {name for name, schema in self.schemas.items() if schema.get("oneOf") and all("const" in one for one in schema["oneOf"])}
        self.names = tracked.Tracked({schema: name for name, schemas in o.ONE_TYPE.items() for schema in schemas.split()})
        unknown = [schema for schema in [*self.names, *o.ENUM_NAMES] if schema not in self.schemas]
        if unknown:
            raise Unhandled(f"overrides name schemas Discord no longer has: {unknown}")
        self.structs = {}
        self.used_enums = set()
        self.component_unions = {}
        self.fields = {}
        self.added = {}
        self.used_flags = set()
        self.used_ids = {"InteractionId"}
        self.id_fields = tracked.Tracked({field: kind for kind, fields in o.ID_FIELDS.items() for field in fields.split()})

    def id_type(self, owner, field):
        if field == "id":
            kind = o.IDS_OF.get(owner, owner)
        elif field in ("before", "after", "around", "min_id", "max_id"):
            kind = o.PAGES_OF.get(owner)
        else:
            kind = self.id_fields.get(field)
        if not kind:
            raise Unhandled(f"{owner}.{field} is an ID of something unknown; add it to ID_FIELDS, IDS_OF or PAGES_OF")
        if kind == "Snowflake":
            return kind
        self.used_ids.add(f"{kind}Id")
        return f"{kind}Id"

    def flags_type(self, owner, field):
        kind = o.FLAGS_OF.get(owner) if field == "flags" else o.FLAG_FIELDS.get(field)
        if kind:
            self.used_flags.add(kind)
            return f"Flags<{kind}>"
        if "flags" in field and owner not in c.UNDOCUMENTED_FLAGS:
            raise Unhandled(f"{owner}.{field} has unknown flags; add it to FLAGS_OF, FLAG_FIELDS or UNDOCUMENTED_FLAGS")
        return None

    def struct_name(self, schema):
        if schema in self.names:
            return self.names[schema]
        component = re.fullmatch(r"(\w+?)Component(ForMessageRequest|ForModalRequest|Response)", schema)
        if component:
            return o.COMPONENT_STRUCTS.get(component[1], component[1])
        return re.sub(r"(ForMessageRequest|ForModalRequest|ForRequest|RequestPartial|Request|Response)$", "", schema)

    def enum_name(self, schema):
        return o.ENUM_NAMES.get(schema) or re.sub(r"Types$", "Type", schema)

    def is_component(self, schema):
        return bool(re.fullmatch(r"\w+?Component(ForMessageRequest|ForModalRequest|Response)", schema))

    def add_struct(self, name, schema):
        struct = self.structs.setdefault(name, Struct(name))
        if not any(schema is known for known in struct.schemas):
            for field, value in c.MISSING_FIELDS.get(name, {}).items():
                self.added.setdefault((name, field), []).append(field not in schema["properties"])
                schema["properties"].setdefault(field, value)
            struct.schemas.append(schema)
            for field, value in self.properties(schema).items():
                self.type_of(value, name, field)
        return name

    def properties(self, schema):
        merged = dict(schema.get("properties", {}))
        for part in schema.get("allOf", []):
            merged.update(self.properties(self.schemas[ref_name(part)] if ref_name(part) else part))
        return merged

    def required(self, schema):
        names = set(schema.get("required", []))
        for part in schema.get("allOf", []):
            names |= self.required(self.schemas[ref_name(part)] if ref_name(part) else part)
        return names

    def type_of(self, schema, owner, field):
        """Returns (blood type, nullable)."""
        if (owner, field) in o.FIELD_TYPES:
            return o.FIELD_TYPES[owner, field], self.is_nullable(schema)
        if ref_name(schema) == "SnowflakeType":
            return self.id_type(owner, field), False
        if ref_name(schema) in ("Int53Type", "UInt32Type"):
            return self.flags_type(owner, field) or "i64", False
        if ref_name(schema):
            if field == "components" and self.is_component(ref_name(schema)):
                return self.component_union([ref_name(schema)], owner, field), False
            return self.type_of_ref(ref_name(schema)), False
        options = schema.get("oneOf") or schema.get("anyOf")
        if options:
            real = [one for one in options if one.get("type") != "null"]
            nullable = len(real) < len(options)
            found = {}
            refs = [ref_name(one) for one in real]
            if len(real) > 1 and all(ref and self.is_component(ref) for ref in refs):
                return self.component_union(refs, owner, field), nullable
            for one in real:
                name, inner_nullable = self.type_of(one, owner, field)
                found[name] = True
                nullable |= inner_nullable
            if len(found) != 1:
                raise Unhandled(f"{owner}.{field} can be any of {list(found)}; add them to ONE_TYPE or FIELD_TYPES")
            return next(iter(found)), nullable
        if schema.get("allOf") and "type" not in schema:
            return self.type_of(schema["allOf"][0], owner, field)
        if not set(schema) - {"description"}:
            return "AnyJson", False
        kinds = schema["type"] if isinstance(schema["type"], list) else [schema["type"]]
        nullable = "null" in kinds
        if kinds == ["null"]:
            if (owner, field) in c.ALWAYS_NULL:
                return None, True
            raise Unhandled(f"{owner}.{field} is always null; add it to FIELD_TYPES as NullFlag, or to ALWAYS_NULL")
        kind = next(kind for kind in kinds if kind != "null")
        if schema.get("allOf"):
            return self.type_of(schema["allOf"][0], owner, field)[0], nullable
        if kind == "string" and schema.get("format") == "date-time":
            return "Timestamp", nullable
        if kind == "string" and owner != "TeamMember":
            return self.flags_type(owner, field) or "str", nullable
        if kind == "string":
            return "str", nullable
        if kind == "integer":
            return self.flags_type(owner, field) or "i64", nullable
        if kind == "number":
            return "f64", nullable
        if kind == "boolean":
            return "bool", nullable
        if kind == "array":
            item, item_nullable = self.type_of(schema["items"], owner, field)
            return f"Vec<{item}>", nullable
        if kind == "object" and "properties" in schema:
            return self.add_struct(owner + pascal(field), schema), nullable
        if kind == "object" and isinstance(schema.get("additionalProperties"), dict):
            value, value_nullable = self.type_of(schema["additionalProperties"], owner, field)
            return f"Map<str, {f'Option<{value}>' if value_nullable else value}>", nullable
        raise Unhandled(f"{owner}.{field} has a type this generator doesn't know: {json.dumps(schema)[:200]}")

    def is_nullable(self, schema):
        return "null" in schema.get("type", []) or any(one.get("type") == "null" for one in schema.get("oneOf", []))

    def type_of_ref(self, name):
        if name in self.enums:
            self.used_enums.add(name)
            return self.enum_name(name)
        return self.add_struct(self.struct_name(name), self.schemas[name])

    def component_union(self, refs, owner, field):
        name = o.SINGLE_COMPONENT_FIELDS.get((owner, field), "Component")
        members = self.component_unions.setdefault(name, {})
        for ref in refs:
            struct = self.struct_name(ref)
            if ref in o.SCHEMAS_WITHOUT_CONTENT:
                continue
            members[struct] = self.properties(self.schemas[ref])["type"]["enum"][0]
            self.type_of_ref(ref)
        return name

    def types_inside(self, name):
        return {word for _, field_type, *_ in self.struct_fields(self.structs[name]) for word in type_names(field_type)}

    def mark_inputs(self, name):
        if name in self.component_unions:
            for member in self.component_unions[name]:
                self.mark_inputs(member)
        struct = self.structs.get(name)
        if struct and not struct.is_input:
            struct.is_input = True
            for schema in struct.schemas:
                for field, value in self.properties(schema).items():
                    for word in type_names(self.type_of(value, name, field)[0]):
                        self.mark_inputs(word)

    def mark_received(self, schema):
        if isinstance(schema, list):
            for one in schema:
                self.mark_received(one)
        elif isinstance(schema, dict) and id(schema) not in self.received:
            self.received.add(id(schema))
            for value in schema.values():
                self.mark_received(value)
            if ref_name(schema):
                self.mark_received(self.schemas[ref_name(schema)])

    def discord_may_send_null(self, struct, field):
        return any(self.type_of(self.properties(schema)[field], struct.name, field)[1]
                   for schema in struct.schemas if id(schema) in self.received and field in self.properties(schema))

    def struct_fields(self, struct):
        """Yields (field, blood type, always present, nullable, constant)."""
        if struct.name in self.fields:
            return self.fields[struct.name]
        merged = {}
        for schema in struct.schemas:
            for field, value in self.properties(schema).items():
                merged.setdefault(field, []).append((schema, value))
        rows = []
        for field, uses in merged.items():
            types = {}
            nullable = False
            constants = set()
            for schema, value in uses:
                found, can_be_null = self.type_of(value, struct.name, field)
                if found:
                    types[found] = True
                nullable |= can_be_null
                constants.add(value["enum"][0] if value.get("allOf") and len(value.get("enum", [])) == 1 else None)
            if not types:
                continue
            if len(types) != 1:
                raise Unhandled(f"{struct.name}.{field} is {list(types)} in different schemas; set it in FIELD_TYPES")
            always = len(uses) == len(struct.schemas) and all(field in self.required(schema) for schema, _ in uses)
            if field in c.NOT_ALWAYS_SENT.get(struct.name, ()):
                if not always:
                    raise Unhandled(f"Discord now says {struct.name}.{field} can be missing; remove it from NOT_ALWAYS_SENT")
                always = False
            constant = constants.pop() if len(constants) == 1 else None
            rows.append((field, next(iter(types)), always, nullable, constant))
        self.fields[struct.name] = rows
        return rows

    def enum_variants(self, schema):
        listed = [(one["title"], one["const"]) for one in self.schemas[schema]["oneOf"]]
        known = {value for _, value in listed}
        for title, value in c.MISSING_ENUM_VALUES.get(schema, []):
            if value in known:
                raise Unhandled(f"Discord now lists {schema} {title}; remove it from MISSING_ENUM_VALUES")
            listed.append((title, value))
        return [(pascal(title), value) for title, value in listed]

    def constant_name(self, field_type, value):
        for schema in self.used_enums:
            if self.enum_name(schema) == field_type:
                return next(name for name, code in self.enum_variants(schema) if code == value)
        raise Unhandled(f"no variant {value} in {field_type}")

    def type_without_override(self, name, field):
        override = o.FIELD_TYPES.pop((name, field))
        try:
            return {self.type_of(self.properties(schema)[field], name, field)[0] for schema in self.structs[name].schemas if field in self.properties(schema)}
        except Unhandled:
            return None
        finally:
            o.FIELD_TYPES[name, field] = override

    def outdated_overrides(self):
        found = tracked.unused(o, CHECKED_ELSEWHERE) + tracked.unused(c, CHECKED_ELSEWHERE)
        found += [f"ONE_TYPE: {schema}" for schema in self.names if schema not in self.names.used]
        found += [f"ID_FIELDS: {field}" for field in self.id_fields if field not in self.id_fields.used]
        found += [f"MISSING_FIELDS: {name}.{field}" for (name, field), was_missing in self.added.items() if not any(was_missing)]
        found += [f"NOT_ALWAYS_SENT: {name}.{field}" for name, fields in c.NOT_ALWAYS_SENT.items()
                  for field in fields if name not in self.structs or field not in {row[0] for row in self.struct_fields(self.structs[name])}]
        found += [f"FIELD_TYPES: {name}.{field}" for (name, field), kind in list(o.FIELD_TYPES.items())
                  if name in self.structs and self.type_without_override(name, field) == {kind}]
        return found

    def render_struct(self, struct):
        lines = []
        for field, field_type, always, nullable, constant in self.struct_fields(struct):
            empty_means_unset = struct.is_input and not self.discord_may_send_null(struct, field)
            if struct.is_edit:
                if nullable:
                    declared, default, attribute = f"std.FieldPatch<{field_type}>", ".Unchanged", ""
                elif always:
                    declared, default, attribute = field_type, None, ""
                elif field_type == "str":
                    declared, default, attribute = "str", '""', ""
                else:
                    declared, default, attribute = f"Option<{field_type}>", ".None", ""
            elif field_type == "NullFlag":
                declared, default, attribute = field_type, "NullFlag { is_set: false }", ""
            elif (struct.name, field) in o.SENT_WHEN_EMPTY:
                declared, default, attribute = field_type, "[]" if field_type.startswith("Vec<") else f"{field_type} {{}}", ""
            else:
                attribute = "" if always else "@std.Json(omit_empty) "
                default = None
                if always and nullable:
                    declared = f"Option<{field_type}>"
                elif always:
                    declared = field_type
                    default = f".{self.constant_name(field_type, constant)}" if constant is not None else None
                elif field_type.startswith("Vec<") and (empty_means_unset or not nullable):
                    declared, default = field_type, "[]"
                elif field_type.startswith("Map<") and (empty_means_unset or not nullable):
                    declared, default = field_type, f"Map.new<{field_type[4:-1]}>()"
                elif field == "flags" and not struct.is_input and not nullable and field_type.startswith("Flags<"):
                    attribute, declared, default = "", field_type, f"{field_type} {{}}"
                elif field_type == "str" and empty_means_unset:
                    declared, default = "str", '""'
                else:
                    declared, default = f"Option<{field_type}>", ".None"
            lines.append(f"    {attribute}pub {identifier(field)}: {declared}{f' = {default}' if default else ''},\n")
        derives = "Eq, std.Show" if struct.is_edit else "std.Json, Eq, std.Show"
        text = f"@derive({derives})\npub struct bloodcord.{struct.name} {{\n{''.join(lines)}}}\n"
        return text + (self.render_edit_encoder(struct) if struct.is_edit else "")

    def render_edit_encoder(self, struct):
        lines = []
        for field, field_type, always, nullable, _ in self.struct_fields(struct):
            if nullable:
                lines.append(f'    w.field_patch("{field}", x.{identifier(field)})\n')
            elif always:
                lines.append(f'    w.field("{field}", x.{identifier(field)})\n')
            elif field_type == "str":
                lines.append(f'    if x.{identifier(field)} != "" {{ w.field_str("{field}", x.{identifier(field)}) }}\n')
            else:
                lines.append(f'    w.field_opt("{field}", x.{identifier(field)})\n')
        return (f"\npub fn {struct.name}.to_json_str(x: {struct.name}) -> str {{\n    let w = std.json.Writer.new()\n"
                f"    w.begin_object()\n{''.join(lines)}    w.end_object()\n    w.finish()\n}}\n")

    def render_enum(self, schema):
        name = self.enum_name(schema)
        variants = self.enum_variants(schema)
        is_text = isinstance(variants[0][1], str)
        code = "str" if is_text else "i64"
        literal = (lambda value: json.dumps(value)) if is_text else str
        derives = "Eq, std.Show" if is_text else "Copy, Eq, std.Show"
        given = "value.clone()" if is_text else "value"
        shown = "".join(f"    {variant},\n" for variant, _ in variants)
        codes = "".join(f"        .{variant} => {literal(value)},\n" for variant, value in variants)
        reads = "".join(f"        {literal(value)} => .{variant},\n" for variant, value in variants)
        return f"""@derive({derives})
pub enum bloodcord.{name} {{
{shown}    Unrecognized {{ value: {code} }},
}}

pub fn {name}.code(x: {name}) -> {code} {{
    match x {{
{codes}        .Unrecognized(value) => {given},
    }}
}}

pub fn {name}.from_code(value: {code}) -> {name} {{
    match value {{
{reads}        _ => .Unrecognized({given}),
    }}
}}

impl std.Json for bloodcord.{name} {{
    fn to_json(x: Self, mut out: [u8], mut at: u64) {{ std.Json.to_json(x.code(), mut out, mut at) }}
    fn from_json(bytes: [u8], mut at: u64) -> Self fails {{ std.json.Bad }} {{ {name}.from_code(std.Json.from_json<{code}>(bytes, mut at)?) }}
    fn from_json_at(bytes: [u8], mut at: u64, depth: u64) -> Self fails {{ std.json.Bad }} {{ {name}.from_code(std.Json.from_json_at<{code}>(bytes, mut at, depth)?) }}
    fn absent() -> Self fails {{ std.json.Bad }} {{ {name}.from_code(std.Json.absent<{code}>()?) }}
}}
"""

    def render_component_union(self, name, members):
        listed = sorted(members.items(), key=lambda member: member[1])
        shown = "".join(f"    {struct}({struct}),\n" for struct, _ in listed)
        writes = "".join(f"            .{struct}(component) => std.Json.to_json(component, mut out, mut at),\n" for struct, _ in listed)
        reads = "".join(f"            {code} => .{struct}(std.Json.from_json_at<{struct}>(bytes, mut at, depth + 1)?),\n" for struct, code in listed)
        return f"""@derive(Eq, std.Show)
pub enum bloodcord.{name} {{
{shown}    Unrecognized {{ json: str }},
}}

impl std.Json for bloodcord.{name} {{
    fn to_json(x: Self, mut out: [u8], mut at: u64) {{
        match x {{
{writes}            .Unrecognized(json) => std.json.put_raw_or_null(mut out, mut at, json),
        }}
    }}
    fn from_json(bytes: [u8], mut at: u64) -> Self fails {{ std.json.Bad }} {{ std.Json.from_json_at<Self>(bytes, mut at, 0)? }}
    fn from_json_at(bytes: [u8], mut at: u64, depth: u64) -> Self fails {{ std.json.Bad }} {{
        let (type, json, end) = component_at(bytes, at)?
        match type {{
{reads}            _ => {{ at = end; .Unrecognized(json) }},
        }}
    }}
    fn absent() -> Self fails {{ std.json.Bad }} {{ fail std.json.Bad {{ at: 0, field: .None, expected: "component", found: .Missing }} }}
}}
"""

    def calls(self):
        for path, item in self.paths.items():
            for method in METHODS:
                if method in item:
                    yield path, method, item[method], item.get("parameters", []) + item[method].get("parameters", [])

    def read_call(self, path, method, call, parameters):
        name = call["operationId"]
        call_type = pascal(name)
        arguments = []
        if "BotToken" not in [scheme for option in call["security"] for scheme in option] and call["security"]:
            if not any(not option for option in call["security"]):
                arguments.append(("access_token", "str", None))
        for parameter in parameters:
            if parameter["in"] == "path":
                arguments.append((parameter["name"], self.type_of(parameter["schema"], call_type, parameter["name"])[0], None))

        query = []
        for parameter in parameters:
            if parameter["in"] == "query":
                kind, _ = self.type_of(parameter["schema"], f"{call_type}Query", parameter["name"])
                query.append((parameter["name"], kind, parameter.get("required", False)))

        body = files = form = None
        content = call.get("requestBody", {}).get("content", {})
        if content:
            json_schema = content.get("application/json", {}).get("schema")
            form_schema = content.get("multipart/form-data", {}).get("schema")
            if name in c.BODY_SCHEMA:
                json_schema = {"$ref": f"#/components/schemas/{c.BODY_SCHEMA[name]}"}
            form_fields = self.binary_fields(form_schema) if form_schema else {}
            if json_schema:
                if "properties" in json_schema:
                    body = self.add_struct(call_type, json_schema)
                else:
                    body = self.type_of(json_schema, call_type, "body")[0]
                edited = body.removeprefix("Vec<").removesuffix(">")
                if (method == "patch" or name in o.EDIT_BODIES_FOR_PUT) and edited in self.structs:
                    self.structs[edited].is_edit = True
            elif form_schema:
                text = {"type": "object", "properties": {key: value for key, value in form_schema["properties"].items() if key not in form_fields},
                        "required": [key for key in form_schema.get("required", []) if key not in form_fields]}
                if text["properties"]:
                    form = self.add_struct(call_type, text)
            files = form_fields
        for word in type_names(body or form):
            self.mark_inputs(word)

        replies = {}
        for status, reply in call["responses"].items():
            if status.startswith("2"):
                for kind, media in reply.get("content", {"": None}).items():
                    self.mark_received(media)
                    if ref_name((media or {}).get("schema", {})) in o.REPLIES_THAT_ARE_ERRORS:
                        continue
                    if kind == "application/json":
                        replies[self.type_of(media["schema"], call_type, "reply")[0]] = True
                    elif kind == "text/csv":
                        replies["str"] = True
                    elif kind == "":
                        replies[None] = True
                    else:
                        raise Unhandled(f"{name} replies with {kind}")
        kinds = [reply for reply in replies if reply]
        if len(kinds) > 1:
            raise Unhandled(f"{name} replies with one of {kinds}; add them to ONE_TYPE")
        reply = kinds[0] if kinds else None
        maybe_empty = bool(reply) and None in replies and name not in c.ALWAYS_HAS_REPLY
        is_csv = any("text/csv" in response.get("content", {}) for response in call["responses"].values())
        return dict(name=name, type=call_type, path=path, method=method, arguments=arguments, query=query, body=body, form=form,
                    files=files or {}, reply=reply, maybe_empty=maybe_empty, is_csv=is_csv)

    def binary_fields(self, schema):
        found = {}
        for part in [schema, *schema.get("allOf", [])]:
            for field, value in part.get("properties", {}).items():
                if value.get("contentEncoding") == "binary":
                    found["files" if field.startswith("files[") else field] = field in part.get("required", [])
        return found

    def all_optional(self, name):
        return name in self.structs and not any(always for _, _, always, _, constant in self.struct_fields(self.structs[name]) if constant is None)

    def render_call(self, call):
        text = ""
        arguments = [f"{name}: {kind}" for name, kind, _ in call["arguments"]]
        kinds = {name: kind for name, kind, _ in call["arguments"]}
        path = re.sub(r"\{(\w+)\}", lambda found: f"${{url_part({found[1]})}}" if kinds[found[1]] == "str" else f"${{{found[1]}}}", call["path"])
        given = call["body"] or call["form"]
        required_files = [name for name, required in call["files"].items() if required]
        for name in required_files:
            arguments.append(f"{name}: Upload")
        optional = []
        if given:
            if self.all_optional(given):
                optional.append(f"body: {given} = {given} {{}}")
            else:
                arguments.append(f"body: {given}")
        if call["query"]:
            query_type = f"{call['type']}Query"
            fields = "".join(f"    pub {name}: {kind},\n" if required else
                             f"    pub {name}: {kind} = [],\n" if kind.startswith("Vec<") else
                             f"    pub {name}: Option<{kind}> = .None,\n" for name, kind, required in call["query"])
            text += f"@derive(Eq, std.Show)\npub struct bloodcord.{query_type} {{\n{fields}}}\n\n"
            if any(required for _, _, required in call["query"]):
                arguments.append(f"query: {query_type}")
            else:
                optional.append(f"query: {query_type} = {query_type} {{}}")
        takes_files = "files" in call["files"] or call["name"] in c.ATTACHES_FILES
        if takes_files:
            optional.append("files: Vec<Upload> = []")
        optional_files = [name for name, required in call["files"].items() if not required and name != "files"]
        for name in optional_files:
            optional.append(f"{name}: Option<Upload> = .None")

        parts = []
        if call["form"]:
            parts.append("form_parts(std.json.encode(body))")
        for name in required_files:
            parts.append(f'[file_part("{name}", {name})]')
        if takes_files:
            parts.append("attached_files(files)")
        for name in optional_files:
            parts.append(f'optional_file("{name}", {name})')
        joined = parts[0] if len(parts) == 1 else f"joined_parts([{', '.join(parts)}])"

        request = [f"method: .{call['method'].capitalize()}", "path"]
        if call["body"]:
            edited = self.structs.get(call["body"].removeprefix("Vec<").removesuffix(">"))
            encoded = "std.json.encode(body)" if not (edited and edited.is_edit) else "body.to_json_str()"
            if edited and edited.is_edit and call["body"].startswith("Vec<"):
                encoded = "json_list([item.to_json_str() for item in body])"
            request.append(f"body: .Some({encoded})")
        if parts:
            request.append(f"parts: {joined}")
        if any(name == "access_token" for name, _, _ in call["arguments"]):
            request.append("access_token: access_token.clone()")
        reply = f"Option<{call['reply']}>" if call["maybe_empty"] else call["reply"]
        sender = "Rest.send" if call["is_csv"] else f"call_maybe<{call['reply']}>" if call["maybe_empty"] else f"call<{call['reply']}>" if reply else "call_empty"
        lines = [f'    let path = "{path}"\n']
        for name, kind, required in call["query"]:
            if kind.startswith("Vec<"):
                shown = "${item.code()}" if kind[4:-1] in {self.enum_name(enum) for enum in self.used_enums} else "$item"
                push = "push_query_joined" if (call["name"], name) in c.COMMA_SEPARATED else "push_query_repeated"
                lines.append(f'    {push}(mut path, "{name}", ["{shown}" for item in query.{name}])\n')
            else:
                value = f"query.{name}" if required else "value"
                shown = f"{value}.code()" if kind in {self.enum_name(enum) for enum in self.used_enums} else value
                push = f'push_query(mut path, "{name}", "${{{shown}}}")'
                lines.append(f"    {push}\n" if required else f"    if query.{name} is .Some(value) {{ {push} }}\n")
        text += (f"pub fn bloodcord.{call['name']}({', '.join(arguments + optional)}){f' -> {reply}' if reply else ''}"
                 f" needs {{ Rest }} fails {{ ApiError }} {{\n{''.join(lines)}    {sender}(Request {{ {', '.join(request)} }})?\n}}\n")
        return text


def render_id(name):
    return f"""@derive(Copy, Eq, std.Hash)
pub struct bloodcord.{name} {{ pub value: u64 }}

pub fn {name}.created_at(x: {name}) -> Timestamp {{ snowflake_time(x.value) }}

impl std.Show for bloodcord.{name} {{
    fn show(x: Self, mut s: str) {{ s.push_u64(x.value) }}
}}

impl std.Json for bloodcord.{name} {{
    fn to_json(x: Self, mut out: [u8], mut at: u64) {{ std.Json.to_json("${{x.value}}", mut out, mut at) }}
    fn from_json(bytes: [u8], mut at: u64) -> Self fails {{ std.json.Bad }} {{ {name} {{ value: whole_number_at(bytes, mut at, 0, "ID")? }} }}
    fn from_json_at(bytes: [u8], mut at: u64, depth: u64) -> Self fails {{ std.json.Bad }} {{ {name} {{ value: whole_number_at(bytes, mut at, depth, "ID")? }} }}
    fn absent() -> Self fails {{ std.json.Bad }} {{ fail std.json.Bad {{ at: 0, field: .None, expected: "ID", found: .Missing }} }}
}}
"""


def generate(spec, docs):
    generator = Generator(spec)
    calls = []
    seen = set()
    for path, method, call, parameters in generator.calls():
        seen.add(call["operationId"])
        if call["operationId"] not in o.SKIPPED_CALLS:
            calls.append(generator.read_call(path, method, call, parameters))
    if set(o.SKIPPED_CALLS) - seen:
        raise Unhandled(f"SKIPPED_CALLS lists calls Discord no longer has: {set(o.SKIPPED_CALLS) - seen}")
    for schema in o.HAND_USED_REQUESTS:
        generator.mark_inputs(generator.type_of_ref(schema))
    generator.type_of_ref("ResolvedObjectsResponse")
    generator.mark_received(generator.schemas["ResolvedObjectsResponse"])
    for schema in [*c.ENUMS_ONLY_IN_THE_DOCS, "AvailableLocalesEnum", "InteractionTypes", "InteractionContextType", "InteractionCallbackTypes"]:
        generator.type_of_ref(schema)
    rendered_calls = "\n".join(generator.render_call(call) for call in calls)
    events = docs_events.render(generator, docs["developers/events/gateway-events.mdx"], docs["developers/events/gateway.mdx"], Unhandled)
    locales = docs_flags.read_locales(docs, {one["const"] for one in generator.schemas["AvailableLocalesEnum"]["oneOf"]}, pascal, Unhandled)
    generator.schemas["AvailableLocalesEnum"]["oneOf"] = [{"title": name, "const": code} for name, code in locales]

    enum_names = [generator.enum_name(name) for name in generator.used_enums]
    if len(set(enum_names)) != len(enum_names):
        raise Unhandled(f"two enums share a name: {sorted(name for name in set(enum_names) if enum_names.count(name) > 1)}")
    clashes = set(generator.structs) & ({*enum_names, *generator.used_ids, *generator.used_flags} | set(generator.component_unions))
    if clashes:
        raise Unhandled(f"two types share a name: {clashes}")
    enums = "\n".join(generator.render_enum(name) for name in sorted(generator.used_enums, key=generator.enum_name))
    structs = "\n".join(generator.render_struct(generator.structs[name]) for name in sorted(generator.structs))
    unions = "\n".join(generator.render_component_union(name, members) for name, members in sorted(generator.component_unions.items()))
    head = "namespace bloodcord\n\n"
    flags = docs_flags.render(docs, generator.used_flags, pascal, Unhandled)
    outdated = generator.outdated_overrides()
    if outdated:
        raise Unhandled("these overrides have no effect any more; remove them:\n" + "\n".join(outdated))
    print(f"{len(calls)} calls, {len(generator.structs)} structs, {len(generator.used_enums)} enums, {events['count']} events", file=sys.stderr)
    print(f"skipped: {', '.join([*o.SKIPPED_CALLS, *o.SKIPPED_EVENTS])}", file=sys.stderr)
    return {"enums.blood": head + enums, "types.blood": head + structs, "components.blood": head + unions,
            "calls.blood": head + rendered_calls, "events.blood": head + events["text"],
            "ids.blood": head + "\n".join(render_id(name) for name in ["Snowflake", *sorted(generator.used_ids)]),
            "flags.blood": head + flags}


def main():
    arguments = argparse.ArgumentParser(description="Writes api/generated from Discord's published API.")
    arguments.add_argument("--check", action="store_true", help="fail if api/generated is out of date, and change nothing")
    arguments.add_argument("--latest", action="store_true", help="use what Discord publishes today, not the pinned revisions")
    chosen = arguments.parse_args()
    revisions = json.loads((ROOT / "tools" / "sources.json").read_text())
    spec_revision, docs_revision = ("main", "main") if chosen.latest else (revisions[SPEC], revisions[DOCS])
    spec = json.loads(fetch(f"https://raw.githubusercontent.com/{SPEC}/{spec_revision}/specs/openapi.json", spec_revision).read_text())
    docs = fetch_docs(docs_revision)
    try:
        add_missing_calls(spec)
        check_documented_calls(spec, docs)
        files = generate(spec, docs)
    except Unhandled as problem:
        sys.exit(f"Discord's API has something the generator can't handle: {problem}")
    OUTPUT.mkdir(parents=True, exist_ok=True)
    stale = [name for name, text in files.items() if not (OUTPUT / name).exists() or (OUTPUT / name).read_text() != text]
    if chosen.check:
        sys.exit(f"api/generated is out of date: {', '.join(stale)}" if stale else 0)
    for name in stale:
        (OUTPUT / name).write_text(files[name])


if __name__ == "__main__":
    main()
