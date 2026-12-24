import re

import corrections as c
import overrides as o


def bit_table(docs, title):
    found = []
    for page in docs.values():
        for section in page.split(f"###### {title}\n")[1:]:
            for line in re.split(r"\n#+ ", section)[0].split("\n"):
                cells = [cell.strip().replace("\\*", "").strip() for cell in line.strip().strip("|").split("|")]
                bit = re.search(r"1\s*<<\s*(\d+)", line)
                name = next((cell for cell in cells if re.fullmatch(r"[A-Za-z][A-Za-z0-9_]+", cell)), None)
                if line.startswith("|") and bit and name:
                    found.append((name, int(bit[1])))
    return found


def render_flags(name, listed, is_text):
    shown = "".join(f"    {variant},\n" for variant, _ in listed)
    bits = "".join(f"        .{variant} => 1 << {bit},\n" for variant, bit in listed)
    text = "    fn is_text() -> bool { true }\n" if is_text else ""
    return f"""@derive(Copy, Eq, std.Show)
pub enum bloodcord.{name} {{
{shown}}}

impl bloodcord.Flag for {name} {{
    fn bit(x: Self) -> u64 {{
        match x {{
{bits}        }}
    }}
    fn every_bit() -> u64 {{ {sum(1 << bit for bit in {bit for _, bit in listed})} }}
{text}}}
"""


def render(docs, used, pascal, unhandled):
    rendered = []
    for name in sorted(used):
        listed = [(pascal(flag), bit) for flag, bit in bit_table(docs, o.FLAG_TABLES[name])]
        if not listed or len({flag for flag, _ in listed}) != len(listed):
            raise unhandled(f"the docs no longer have one readable table of {o.FLAG_TABLES[name]}")
        rendered.append(render_flags(name, listed, name in o.FLAGS_SENT_AS_TEXT))
    return "\n".join(rendered)


def read_locales(docs, codes, pascal, unhandled):
    rows = re.findall(r"^\| ([a-z]{2}(?:-\w+)?)\s*\| ([^|]+?)\s*\|", docs["developers/reference.mdx"].split("## Locales")[1], re.M)
    listed = sorted([(o.LOCALE_NAMES.get(code, pascal(language)), code) for code, language in rows] + c.UNDOCUMENTED_LOCALES)
    if sorted(code for _, code in listed) != sorted(codes):
        raise unhandled(f"the docs, the API and UNDOCUMENTED_LOCALES disagree about locales: {sorted(code for _, code in listed)} and {sorted(codes)}")
    return listed
