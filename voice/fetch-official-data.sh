#!/bin/sh
set -eu
cd "$(dirname "$0")"
commit=66e31c515528f7e69c4ad440fcedb733f4b0bf33
mkdir -p official
downloads=""
for name in crypto-basics key-schedule transcript-hashes tree-math tree-operations tree-validation treekem passive-client-welcome; do
    curl -fsSL --retry 6 -o "official/$name.json" "https://raw.githubusercontent.com/mlswg/mls-implementations/$commit/test-vectors/$name.json" &
    downloads="$downloads $!"
done
for download in $downloads; do wait "$download"; done
