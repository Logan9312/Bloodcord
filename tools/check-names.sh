#!/bin/sh
cd "$(dirname "$0")/.." || exit 1
if git grep -nE '^(@.*\) )?((pub|priv|shareable|linear) )*(fn|struct|enum|layer|service|bundle|const|trait|type) [a-z][a-z0-9_]*\.' -- '*.blood'; then
    echo "Leave the namespace out of these names: write 'pub fn run', not 'pub fn bloodcord.run'." >&2
    exit 1
fi
