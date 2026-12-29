# Bloodcord

- `api/` mirrors Discord, `client/` connects to it, `kit/` holds the opinionated helpers and `voice/` handles calls. Names and fields in `api/` stay the same as Discord's.
- Never edit `api/generated/`. Change the files in `tools/` and run `blood run` there. `tools/` is its own workspace, so it still runs when the generated code is broken.
- Don't make assumptions Discord doesn't make. Defaults are Discord's defaults, limits are the ones Discord documents, and an event that doesn't match its type is rejected whole, not repaired. Another library doing it differently is not a reason to change.
- Never replace a missing or unreadable value silently. Return it as missing, fail, or log it.
- The generator stops on anything it doesn't understand. Handle it or add a reasoned override; don't make it skip silently.
- Our own names go in `tools/overrides.blood`, and fixes for mistakes in Discord's docs or OpenAPI file in `tools/corrections.blood`. The generator stops when an entry is no longer needed, so delete it.
- Calls that Discord documents but leaves out of its OpenAPI file go in `tools/missing_calls.json`, written the way Discord's file is.
- To take Discord's newest API, update the commits in `tools/sources.json` and regenerate.
- New features get a short example in `examples/`.
- There are no releases. Bots follow `main`, so it must always work, and a pull request that breaks existing bots says what to change in them.
- Prefer deleting code to adding options. Almost no comments, no planning documents.
- Never retry a request whose outcome is unknown.
- `voice/fetch-official-data.sh` downloads the official MLS test files that `blood test` reads. They have no licence, so don't commit them.
- Leave the namespace out of definitions: `pub fn run`, not `pub fn bloodcord.run`.
- Before committing, run `tools/check-names.sh`, `blood run -- --check` in `tools/`, and `blood check` at the root. Run `blood lint` and `blood test` in both workspaces. Discord's docs are sometimes wrong, so try new API types against a real server.
