# Bloodcord

- `api/` mirrors Discord, `client/` connects to it, `kit/` holds the opinionated helpers. Names and fields in `api/` stay the same as Discord's.
- Never edit `api/generated/`. Change the files in `tools/` and run `blood run` there. `tools/` is its own workspace, so it still runs when the generated code is broken.
- The generator stops on anything it doesn't understand. Handle it or add a reasoned override; don't make it skip silently.
- Our own names go in `tools/overrides.blood`, and fixes for mistakes in Discord's docs or OpenAPI file in `tools/corrections.blood`. The generator stops when an entry is no longer needed, so delete it.
- Calls that Discord documents but leaves out of its OpenAPI file go in `tools/missing_calls.json`, written the way Discord's file is.
- To take Discord's newest API, update the commits in `tools/sources.json` and regenerate.
- Add a feature only when a bot needs it, starting from the bot code you want to write. New features get a short example in `examples/`.
- Prefer deleting code to adding options. Almost no comments, no planning documents.
- Never retry a request whose outcome is unknown.
- Leave the namespace out of definitions: `pub fn run`, not `pub fn bloodcord.run`.
- Before committing: `tools/check-names.sh`, `blood run -- --check` in `tools/`, `blood check`, `blood test`. Discord's docs are sometimes wrong, so try new API types against a real server.
