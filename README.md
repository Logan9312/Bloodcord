# Bloodcord

A Discord library for the [Blood](https://blood-lang.org) programming language.

> [!WARNING]
> Bloodcord is at an early stage and its API will change. Blood is pre-alpha too, and its TLS and cryptography are unaudited.

## Project Goals
My hope is to have a fully featured discord library that works with blood, so people can quickly iterate on bots with this language without reinventing the wheel. Most of the library will attempt to be 1:1 with the discord API, but there will be some opinionated helpers with the goal of cleaner code quality. 
Expect breaking changes early in development. I'll be iterating on design to keep improving the structure

## Example

A bot with one slash command, `/greet`:

```rust
namespace mybot

@derive(bloodcord.Options)
pub struct Greet {
    who: bloodcord.User,
    times: Option<i64>,
}

pub const GREET: bloodcord.Command<Greet> = bloodcord.Command {
    name: "greet",
    description: "Says hello to someone",
    options: Greet.options(
        who: .{ description: "Who to greet" },
        times: .{ description: "How many times", min_value: 1, max_value: 5 },
    ),
}

pub fn greet(command: bloodcord.SlashCommand<Greet>) needs { bloodcord.Rest } fails { bloodcord.ApiError } {
    let hello = "Hello ${command.options.who.username}! "
    command.reply(hello.repeat(command.options.times.unwrap_or(1).to_u64()))?
}

pub layer MyBot: bloodcord.Handler needs { bloodcord.Rest } {
    fn commands(mut bot: bloodcord.Commands) fails { bloodcord.ApiError, bloodcord.BadCommand } {
        bot.route(GREET, greet)?
    }
}

pub fn main() fails { bloodcord.MissingEnv, bloodcord.GatewayError, bloodcord.ApiError, bloodcord.BadCommand } {
    provide { bloodcord.Host } {
        let config = bloodcord.Config.from_env()?
        provide { bloodcord.Live(config), MyBot } {
            let app = bloodcord.get_my_application()?
            let _ = app.overwrite_commands(.Global)?
            bloodcord.run()?
        }
    }
}
```

- **`Greet`** is what your handler receives. An `Option` field is an optional option in Discord.
- **`GREET`** is what Discord shows people. Leaving out or misspelling an option won't compile.
- **`bot.route`** connects the two.

The [API reference](https://logan9312.github.io/Bloodcord/) lists every public function and type.

More examples, each a complete bot in one `main.blood`:

- [`ping`](examples/ping/main.blood): the smallest bot
- [`options`](examples/options/main.blood): choices, optional options, limits and translations
- [`subcommands`](examples/subcommands/main.blood): `/shop buy` and `/shop sell`
- [`autocomplete`](examples/autocomplete/main.blood): suggestions while someone types
- [`components`](examples/components/main.blood): buttons, a menu and a modal
- [`context_menus`](examples/context_menus/main.blood): commands in the right-click menu of users and messages
- [`embeds`](examples/embeds/main.blood): a reply with an embed and a file
- [`events`](examples/events/main.blood): reacting to events, setting the bot's status and stopping cleanly
- [`replies`](examples/replies/main.blood): replying to a message
- [`permissions`](examples/permissions/main.blood): checking what someone may do, using the cache

Fields can also be an enum, which Discord shows as a list to pick from. Choices are named after their variants unless you describe them:

```rust
size: .{
    description: "Which size",
    choices: Size.choices(
        small: .{ name: "Small" },
        extra_large: .{ name: "XL", name_localizations: [(.French, "Très grand")] },
    ),
},
```

## Calling Discord

Every call has a function named after it in Discord's API, such as `create_message` or `update_guild_role`:

```rust
let message = bloodcord.create_message(channel_id, bloodcord.MessageCreate { content: "Hello" })?
bloodcord.update_message(channel_id, message.id, bloodcord.MessageEdit { content: .Set("Bye"), embeds: .Clear })?
```

In an edit, `.Set` changes a field, `.Clear` removes it, and fields you leave out stay as they are.

`message.reply("Hi!")` answers a message, and Discord shows which one it answers. `message.respond` does the same with everything `create_message` can send:

```rust
let _ = message.respond(bloodcord.MessageCreate { embeds: [embed], allowed_mentions: .Some(bloodcord.AllowedMentions { replied_user: .Some(false) }) })?
```

IDs, permissions and dates have their own types, so passing a `UserId` where a `ChannelId` belongs won't compile:

```rust
if role.permissions.has(.KickMembers) { std.Log.info("${role.name} can kick, and was made ${role.id.created_at()}") }
let quieter = bloodcord.RoleEdit { permissions: .Set(role.permissions.without([.MentionEveryone])) }
```

Times that Discord sends as plain numbers are `UnixSeconds` or `UnixMillis`. `.time()` turns either into a normal time.

To handle events, add `events` next to `commands`. Bloodcord asks Discord for the intents those events need:

```rust
fn events(mut on: bloodcord.Events) fails { bloodcord.ApiError } {
    on.message_reaction_add(thank)?
}
```

Some intents have to be switched on in the Developer Portal first. Reading the text of every message also needs `intents: [.MessageContent]` in `Config`.

## Stopping

`bloodcord.run_until_stopped()` runs the bot until Ctrl+C or a `SIGTERM`. It then goes offline, lets handlers that already started finish, and returns, so a `defer` after it can close your database. A second Ctrl+C quits at once. On Linux, call it before starting tasks of your own with `fork`, or the first Ctrl+C quits at once too. Calling Discord first is fine.

Calls to Discord share connections, which `bloodcord.Host` keeps for 30 seconds after their last use. To keep them longer, provide your own client next to `bloodcord.Live`, such as `http.Client.Reactor(http.ClientReactorConfig { idle_pool_timeout_ms: 90_000 })`.

## Remembering servers

Add `bloodcord.Cached` to keep servers, channels and roles in memory, so looking one up doesn't call Discord:

```rust
provide { bloodcord.Live(config) } {
    provide { bloodcord.Cached, MyBot } {
        bloodcord.run()?
    }
}
```

Handlers that need `bloodcord.Cache` can then look things up, or ask what a member may do in a channel:

```rust
let role = bloodcord.Cache.role(guild_id, role_id)
let allowed = bloodcord.Cache.permissions(guild_id, channel_id, user_id, member)
if allowed is .Some(permissions) && permissions.has(.PinMessages) { bloodcord.create_pin(channel_id, message_id)? }
```

The cache is up to date with an event before your handler gets it. It never calls Discord, so anything it doesn't know is `None`. Members, messages and threads aren't kept.

## Sharding

Discord makes bots in more than 2,500 servers split their servers over several connections, called shards. Bloodcord opens as many as Discord recommends, all in one process, so your code stays the same. Every shard shares the same rate limits, handlers and cache, and a status you set appears on all of them.

`ready` runs once for each shard. To choose the number yourself, set `shards` in `Config`.

## Status

Working:

- Every REST call Discord documents, except the server widget image, exchanging OAuth2 codes for tokens, and the ones Discord has deprecated or disabled
- Every documented gateway event. `on.unknown` passes on new ones Bloodcord doesn't know yet, with their name and JSON
- Slash commands with every option type, choices, subcommands, autocomplete, permissions and translations
- User and message commands, buttons, menus and modals
- Embeds, files, polls and Discord's newer message layouts
- Setting the bot's status and sending the other gateway commands
- Reconnecting by itself and resuming, so events sent during a short drop still arrive. The bot only stops for problems a retry can't fix, such as a wrong token or an intent you haven't enabled
- Sharding, all in one process
- Rate limits. Requests wait their turn instead of failing. If the wait would be longer than two minutes, the call fails with `RateLimited`, which says how long to wait. Change that with `longest_rate_limit_wait_ms` in `Config`
- An optional cache of servers, channels and roles, which also works out a member's permissions
- Handling events at the same time, so a slow handler doesn't hold up the others

The API types are generated from Discord's published API, and a daily check reports when Discord changes it.

Voice audio and running one bot across several processes aren't supported yet.

## Add it to a project

Copy the commit from the [latest release](https://github.com/Logan9312/Bloodcord/releases/latest) into `package.blood`:

```rust
Package {
    name: "mybot"
    entry: "mybot.main"
    toolchain: "0.0.22"
    deps: [
        Dep {
            name: "bloodcord"
            source: .Git { url: "https://github.com/Logan9312/Bloodcord", rev: "FULL_COMMIT_SHA" }
            caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
        }
    ]
    grants: [
        Grant { via: ["bloodcord", "http"], caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Grant { via: ["bloodcord", "http", "schedule"], caps: [.Clock] }
        Grant { via: ["bloodcord", "http", "tls"], caps: [.Fs] }
        Grant { via: ["bloodcord", "http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
```

Then run `blood pkg lock`. Blood gives packages no permissions by default, so `caps` and `grants` list what Bloodcord and Blood's `http` package need.

## Try the examples

You need [Blood](https://github.com/anomalyco/blood#get-started), Clang 16 or newer, and a Discord bot:

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications). On its **Bot** page, reset the token and copy it.
2. Add the bot to a server you own, using your application ID: `https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&scope=bot+applications.commands`
3. Run an example with your token:

```sh
git clone https://github.com/Logan9312/Bloodcord && cd Bloodcord
blood pkg fetch
DISCORD_TOKEN=your-token blood run ping.main
```

Then try `/ping` in your server. For another example, change `ping` to its name, such as `options.main`.

Each example replaces every global command the application already has, so use a new application.

## Development

```sh
blood check
blood test
cd tools && blood run
```

The last one rewrites `api/generated` from Discord's API.

## Licence

[MIT](LICENSE). Bloodcord isn't affiliated with Discord.
