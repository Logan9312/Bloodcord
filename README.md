# Bloodcord

A Discord library for the [Blood](https://blood-lang.org) programming language.

> [!WARNING]
> Blood is pre-alpha. Its TLS and cryptography are unaudited, and so is Bloodcord's voice encryption.

## Project Goals
My hope is to have a fully featured discord library that works with blood, so people can quickly iterate on bots with this language without reinventing the wheel. Most of the library will attempt to be 1:1 with the discord API, but there will be some opinionated helpers with the goal of cleaner code quality. 
Expect breaking changes early in development. I'll be iterating on design to keep improving the structure

## Example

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

pub fn main() fails { bloodcord.MissingEnv, bloodcord.GatewayError, bloodcord.HandleError } {
    provide { bloodcord.Host } {
        let bot = bloodcord.bot(bloodcord.token_from_env()?)
        defer bot.close()
        provide { bloodcord.Live(bot, .{}), MyBot } {
            let _ = bloodcord.overwrite_commands(.Global)?
            bloodcord.run()?
        }
    }
}
```

Every Discord call has a function named after it:

```rust
let message = bloodcord.create_message(channel_id, bloodcord.MessageCreate { content: "Hello" })?
bloodcord.update_message(channel_id, message.id, bloodcord.MessageEdit { content: .Set("Bye"), embeds: .Clear })?
```

In an edit, fields you leave out stay as they are.

The [API reference](https://logan9312.github.io/Bloodcord/) lists everything else.

## Try it

You need [Blood](https://github.com/anomalyco/blood#get-started), Clang 16 or newer, and a Discord bot:

1. Create a new application in the [Discord Developer Portal](https://discord.com/developers/applications), because the examples replace all of an application's global commands. On its **Bot** page, reset the token and copy it.
2. Add the bot to a server you own, using your application ID: `https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&scope=bot+applications.commands`
3. Run an example with your token:

```sh
git clone https://github.com/Logan9312/Bloodcord && cd Bloodcord
DISCORD_TOKEN=your-token blood run ping.main
```

Then try `/ping` in your server.

## More examples

- **Commands:** [options](examples/options/main.blood), [subcommands](examples/subcommands/main.blood), [autocomplete](examples/autocomplete/main.blood), [right-click menus](examples/context_menus/main.blood)
- **Messages:** [replies](examples/replies/main.blood), [follow-ups](examples/followups/main.blood), [embeds and files](examples/embeds/main.blood), [the server widget image](examples/widget/main.blood), [buttons, menus and modals](examples/components/main.blood)
- **Events and cache:** [events and status](examples/events/main.blood), [checking permissions](examples/permissions/main.blood), [how many are in voice](examples/voice/main.blood)
- **Voice calls:** [playing a file](examples/play/main.blood), [hearing and talking](examples/echo/main.blood)
- **Running bots:** [several bots in one program](examples/several_bots/main.blood), [sharding over several processes](examples/sharding/main.blood), [resuming after a restart](examples/resuming/main.blood)
- **Without the gateway:** [commands over HTTP](examples/http_interactions/main.blood), [logging in with Discord](examples/oauth2/main.blood)

## Add it to a project

In `package.blood`:

```rust
Package {
    name: "mybot"
    entry: "mybot.main"
    toolchain: "0.0.27"
    deps: [
        Dep {
            name: "bloodcord"
            source: .Git { url: "https://github.com/Logan9312/Bloodcord", branch: "main" }
            caps: [.Clock, .Env, .Fs, .Net, .Process, .Random, .Scheduler, .Stdio]
        }
    ]
    grants: [
        Grant { source: .Blood, via: ["bloodcord", "http"], caps: [.Clock, .Fs, .Net, .Process, .Random, .Scheduler] }
        Grant { source: .Blood, via: ["bloodcord", "http", "schedule"], caps: [.Clock] }
        Grant { source: .Blood, via: ["bloodcord", "http", "tls"], caps: [.Fs] }
        Grant { source: .Blood, via: ["bloodcord", "http", "tls.io"], caps: [.Fs, .Net] }
    ]
}
```

`caps` and `grants` are the permissions Bloodcord and Blood's `http` package need.

Run `blood pkg lock` to save the current commit, and `blood pkg update bloodcord` to move to the newest one.

When upgrading from Blood 0.0.26, update your toolchain and add `source:` to your grants as shown above before running `blood pkg update bloodcord`. `bloodcord.Host` provides TLS. If you wire your own host, provide a `tls.Tls` layer for HTTP and WebSocket connections.

## Good to know

- Rate-limited calls wait as long as Discord asks, then go through.
- `Cache.member_count` goes out of date as people join and leave unless `CacheOptions.members` is on. Even then it can end up too high, because Discord sometimes announces a member who had already joined.
- `Channel.last_message_id` in the cache only follows new messages if the bot handles `message_create`.
- `Cached` starts empty after a restart with `GatewayConfig.resume`, because Discord only lists servers in a new session. Leave `resume` out if the bot needs its cache.
- `bloodcord.run_until_stopped()` lets handlers finish after Ctrl+C. On Linux, call it before you `fork` any tasks.
- Only warnings and errors are logged. To also see reconnects, put `provide { bloodcord.StderrLogFrom(.Info) } { .. }` inside `provide { bloodcord.Host }`, around the rest of the bot.
- Voice plays `.opus` files. Convert others with `ffmpeg -i song.mp3 -c:a libopus song.opus`.
- `voice.join` waits forever if the bot can't get into the channel, because Discord doesn't answer. `race` it against a sleep.
- Bloodcord shards by itself. If you split a bot over several processes, direct messages only reach the one with shard 0. Each process only spaces out its own logins, so wait until one's shards are ready before starting the next.

## Not supported

Calls Discord has deprecated or disabled.

## Contributing

[AGENTS.md](AGENTS.md) has the project's rules and the checks to run.

## Licence

[MIT](LICENSE)
