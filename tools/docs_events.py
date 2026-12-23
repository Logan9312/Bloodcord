import re

import corrections as c
import overrides as o

LINK = r"\[([^\]]+)\]\(/developers/([^)]+)\)"


def pascal(text):
    return "".join(word[0].upper() + word[1:].lower() for word in re.split(r"[^A-Za-z0-9]+", text) if word)


def tables(section):
    heading = ""
    rows = None
    for line in section.split("\n") + [""]:
        if line.startswith("######"):
            heading = line.strip("# ")
        elif line.startswith("| Field"):
            rows = []
        elif line.startswith("|") and rows is not None:
            if not line.startswith("|-"):
                rows.append([cell.strip().replace("\\", "") for cell in line.strip().strip("|").split("|")])
        elif rows is not None:
            yield heading, rows
            rows = None


class Events:
    def __init__(self, generator, events_text, unhandled):
        self.generator = generator
        self.unhandled = unhandled
        self.sections = {}
        self.anchors = {}
        for section in re.split(r"\n#### ", events_text.split("## Receive Events")[1])[1:]:
            self.sections[section.split("\n")[0].strip()] = section
        listed = re.findall(r"^\| \[([^\]]+)\]\(/developers/events/gateway-events#", events_text.split("## Receive Events")[1], re.M)
        self.names = [title.upper().replace(" ", "_") for title in listed]
        self.titles = dict(zip(self.names, listed))
        self.structs = {}
        self.aliases = {}

    def known_type(self, name):
        generator = self.generator
        if name in o.HAND_WRITTEN_DOC_TYPES or name in generator.structs or name.endswith("Event"):
            return name
        if name in {generator.enum_name(enum) for enum in generator.used_enums}:
            return name
        raise self.unhandled(f"the event docs use {name}, which no call uses")

    def linked_type(self, target):
        if target in o.DOC_TYPES:
            return self.known_type(o.DOC_TYPES[target])
        if target.startswith("events/gateway-events#"):
            return self.local_struct(target.split("#")[1])
        raise self.unhandled(f"the event docs link to an unknown type: {target}")

    def local_struct(self, anchor):
        for title, section in self.sections.items():
            prefix = title.lower().replace(" ", "-")
            for heading, rows in tables(section):
                slug = f"{prefix}-{heading.lower().replace(' ', '-')}" if heading else prefix
                if anchor in (slug, prefix):
                    name = pascal(re.sub(r"( Structure| Object)$", "", heading or title))
                    if name not in self.structs:
                        self.structs[name] = []
                        self.structs[name] = [self.field(name, row) for row in rows]
                    return name
            if anchor == "rate-limited-rate-limit-metadata-for-opcode-structure":
                return self.local_struct("rate-limited-request-guild-member-rate-limit-metadata-structure")
        raise self.unhandled(f"the event docs have no table for #{anchor}")

    def field(self, owner, row):
        name = re.sub(r"[ *]+$", "", row[0])
        optional = name.endswith("?")
        name = name.rstrip("?")
        if name in c.EVENT_NOT_ALWAYS_SENT.get(owner, ()):
            if optional:
                raise self.unhandled(f"the docs now say {owner}.{name} can be missing; remove it from EVENT_NOT_ALWAYS_SENT")
            optional = True
        text = row[1]
        nullable = text.startswith("?")
        text = text.lstrip("?")
        link = re.search(LINK, text)
        fixed = o.EVENT_FIELD_TYPES.get((owner, name))
        kind_owner = self.struct_name(owner) if owner.isupper() else owner
        plain = {"string": "str", "integer": "i64", "boolean": "bool", "double": "f64", "float": "f64",
                 "ISO8601 timestamp": "Timestamp", "array of strings": "Vec<str>"}
        if fixed:
            kind = fixed
        elif text in ("integer", "string") and (enum := re.search(LINK.replace("([^)]+)", "([^)]+-types)"), row[-1])):
            if enum[2] not in o.EVENT_ENUMS:
                raise self.unhandled(f"{owner}.{name} is one of {enum[2]}; add it to EVENT_ENUMS")
            kind = o.EVENT_ENUMS[enum[2]]
        elif text in ("integer", "string") and self.generator.flags_type(kind_owner, name):
            kind = self.generator.flags_type(kind_owner, name)
        elif text == "integer" and re.search(r"\bunix (time|timestamp)\b", row[-1], re.I):
            unit = re.search(r"\b(milli)?seconds\b", row[-1])
            if not unit:
                raise self.unhandled(f"the docs don't say whether {owner}.{name} is in seconds or milliseconds; add it to EVENT_FIELD_TYPES")
            kind = "UnixMillis" if unit[1] else "UnixSeconds"
        elif text == "snowflake":
            kind = self.generator.id_type(kind_owner, name)
        elif text == "array of snowflakes":
            kind = f"Vec<{self.generator.id_type(kind_owner, 'message_id' if name == 'ids' else name)}>"
        elif text in plain:
            kind = plain[text]
        elif text.startswith("array of two integers"):
            kind = "Vec<i64>"
        elif text.startswith("array of") and link:
            kind = f"Vec<{self.linked_type(link[2])}>"
        elif text == "array" and re.search(LINK, row[2]):
            kind = f"Vec<{self.linked_type(re.search(LINK, row[2])[2])}>"
        elif link:
            kind = self.linked_type(link[2])
        else:
            raise self.unhandled(f"{owner}.{name} has a type this generator doesn't know: {row[1]}")
        return name, kind, optional, nullable

    def payload(self, name):
        if name in o.EVENT_SAME_AS:
            self.payload(o.EVENT_SAME_AS[name])
            return self.struct_name(o.EVENT_SAME_AS[name])
        if name in c.EVENT_PAYLOADS:
            self.structs[self.struct_name(name)] = [(field, kind.removeprefix("Option<").removesuffix(">") if kind.startswith("Option<") else kind,
                                                     kind.startswith("Option<"), False) for field, kind in c.EVENT_PAYLOADS[name]]
            return self.struct_name(name)
        section = self.sections[self.titles[name]]
        found = list(tables(section))
        base = re.search(r"[Ii]nner payload (?:is|can be)[^\[]*" + LINK, section)
        if not base and name == "GUILD_CREATE":
            base = re.search(r"An available Guild: a " + LINK, section)
        if not found:
            if name in c.EXTRA_EVENT_FIELDS:
                extras = [(field, kind[7:-1], True, False) for field, kind in c.EXTRA_EVENT_FIELDS[name]]
                return self.extended(name, self.linked_type(base[2]), extras)
            if base:
                return self.linked_type(base[2])
            if name == "RESUMED":
                return None
            raise self.unhandled(f"the docs don't say what {name} carries")
        heading, rows = found[0]
        fields = [self.field(name, row) for row in rows]
        if re.search(r"(Extra|Additional) Fields$", heading):
            return self.extended(name, self.linked_type(base[2]), fields)
        self.structs[self.struct_name(name)] = fields
        return self.struct_name(name)

    def struct_name(self, name):
        return f"{pascal(name)}Event"

    def extended(self, name, base, extras):
        known = {field for field, *_ in self.generator.struct_fields(self.generator.structs[base])}
        field = re.sub(r"(?<=[a-z])(?=[A-Z])", "_", base).lower()
        self.structs[self.struct_name(name)] = [(field, base, None, False), *[extra for extra in extras if extra[0] not in known]]
        return self.struct_name(name)

    def render_struct(self, name, fields):
        lines = []
        for field, kind, optional, nullable in fields:
            if optional is None:
                lines.append(f"    @std.Json(flatten) pub {self.generator.identifier(field)}: {kind},\n")
            elif optional and kind.startswith("Vec<") and not nullable:
                lines.append(f"    @std.Json(omit_empty) pub {self.generator.identifier(field)}: {kind} = [],\n")
            elif optional:
                lines.append(f"    @std.Json(omit_empty) pub {self.generator.identifier(field)}: Option<{kind}> = .None,\n")
            else:
                lines.append(f"    pub {self.generator.identifier(field)}: {f'Option<{kind}>' if nullable else kind},\n")
        return f"@derive(std.Json, Eq, std.Show)\npub struct bloodcord.{name} {{\n{''.join(lines)}}}\n"


def read_intents(gateway_text):
    block = gateway_text.split("### List of Intents")[1].split("```")[1]
    intents = []
    for line in block.split("\n"):
        header = re.match(r"([A-Z_]+) \(1 << (\d+)\)( \*\*)?", line)
        event = re.match(r"\s+- ([A-Z_]+)", line)
        if header:
            intents.append((header[1], int(header[2]), [], bool(header[3])))
        elif event:
            intents[-1][2].append(event[1])
    return intents


def render(generator, events_text, gateway_text, unhandled):
    events = Events(generator, events_text, unhandled)
    names = [name for name in events.names if name not in o.SKIPPED_EVENTS]
    if len(names) + len(o.SKIPPED_EVENTS) != len(events.names):
        raise unhandled("SKIPPED_EVENTS lists events Discord no longer has")
    payloads = {name: events.payload(name) for name in names}
    intents = read_intents(gateway_text)
    for _, _, listed, _ in intents:
        for name in listed:
            if name not in payloads:
                raise unhandled(f"the intents list has {name}, which isn't in the event list")

    shown = "".join(f"    {pascal(name)}{f'({payload})' if payload else ''},\n" for name, payload in payloads.items())
    def decoded(payload):
        return f"({o.EVENT_DECODERS.get(payload, f'std.json.decode<{payload}>(json)?')})" if payload else ""

    reads = "".join(f'        "{name}" => .{pascal(name)}{decoded(payload)},\n' for name, payload in payloads.items())
    intent_names = "".join(f"    {pascal(name)},\n" for name, _, _, _ in intents)
    intent_bits = "".join(f"        .{pascal(name)} => 1 << {bit},\n" for name, bit, _, _ in intents)
    needed = ""
    for name in names:
        matching = [(pascal(intent), privileged) for intent, _, listed, privileged in intents if name in listed]
        wanted = [intent for intent, privileged in matching if not privileged] or [intent for intent, _ in matching]
        if wanted:
            needed += f'        "{name}" => [{", ".join(f".{intent}" for intent in wanted)}],\n'
    handlers = "\n".join(f"""@inline
pub fn Events.{name.lower()}(mut x: Events, run: {f"|{payload}| -> ()" if payload else "|| -> ()"} from {{ run }} fails E) fails E {{
    match x.received {{
        .None => x.wanted.push("{name}"),
        .Some(.{pascal(name)}{"(event)" if payload else ""}) => run({"event" if payload else ""})?,
        _ => (),
    }}
}}
""" for name, payload in payloads.items())
    structs = "\n".join(events.render_struct(name, fields) for name, fields in sorted(events.structs.items()))
    text = f"""{structs}
@derive(Eq, std.Show)
pub enum bloodcord.Event {{
{shown}    Unknown {{ name: str, json: str }},
    Malformed {{ name: str, json: str, error: str }},
}}

priv fn read_event(name: str, json: str) -> Event fails {{ std.json.Bad }} {{
    match name {{
{reads}        _ => .Unknown {{ name: name.clone(), json: json.clone() }},
    }}
}}

@derive(Copy, Eq, std.Show)
pub enum bloodcord.Intent {{
{intent_names}}}

pub fn Intent.bit(x: Intent) -> u64 {{
    match x {{
{intent_bits}    }}
}}

priv fn intents_for(event: str) -> Vec<Intent> {{
    match event {{
{needed}        _ => [],
    }}
}}

{handlers}"""
    return {"text": text, "count": len(names)}
