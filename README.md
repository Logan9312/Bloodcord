# Bloodcord

A Discord library for the [Blood](https://blood-lang.org) programming language.

> [!WARNING]
> Bloodcord is at an early stage and its API will change. Blood is pre-alpha too, and its TLS and cryptography are unaudited.

## Project Goals
My hope is to have a fully featured discord library that works with blood, so people can quickly iterate on bots with this language without reinventing the wheel. Most of the library will attempt to be 1:1 with the discord API, but there will be some opinionated helpers with the goal of cleaner code quality. 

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
        times: .{ description: "How many times", min_value: 1.0, max_value: 5.0 },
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
            let app = bloodcord.current_application()?
            let _ = app.overwrite_commands(.Global)?
            bloodcord.run(bloodcord.dispatch)?
        }
    }
}
```

- **`Greet`** is what your handler receives. An `Option` field is an optional option in Discord.
- **`GREET`** is what Discord shows people. Leaving out or misspelling an option won't compile.
- **`bot.route`** connects the two.

[`examples/ping`](examples/ping) is a larger bot with choices, subcommands, autocomplete and translations.

## Registering commands

Discord only shows commands you've registered. Each call takes `.Global` for every server, or `.Guild(id)` for one:

| Call | What it does |
|---|---|
| `app.overwrite_commands(.Global)?` | Registers every command your bot routes and removes any others |
| `app.create_command(.Global, GREET)?` | Adds or replaces one command |
| `app.edit_command(.Global, id, GREET)?` | Changes one command by ID |
| `app.list_commands(.Global)?` | Lists registered commands |
| `app.delete_command(.Global, id)?` | Removes one command |

A command registered both globally and in a server shows up twice there.

## Status

Working:

- Connecting to the gateway, identifying and sending heartbeats
- Reconnecting by itself and resuming, so events sent during a short drop still arrive. The bot only stops for problems a retry can't fix, such as a wrong token or an intent you haven't enabled
- Slash commands with every option type, choices, subcommands, autocomplete, permissions and translations
- Registering commands
- Handling events at the same time, so a slow handler doesn't hold up the others
- Passing on events Bloodcord doesn't know, with their name and JSON

So far this has only been tested against a fake Discord in Bloodcord's own tests, not Discord itself.

Planned for v0.1:

- The full REST API and every documented gateway event
- Automatic rate limiting
- User and message commands, buttons, menus and modals
- Replies with more than text

Voice audio, caching and running one bot across several processes aren't planned for v0.1.

## Add it to a project

There's no release yet, so pin a commit. In `package.blood`:

```rust
Package {
    name: "mybot"
    entry: "mybot.main"
    toolchain: "0.0.20"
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

## Try the example

You need [Blood](https://github.com/anomalyco/blood#get-started), Clang 16 or newer, and a Discord bot:

1. Create an application in the [Discord Developer Portal](https://discord.com/developers/applications). On its **Bot** page, reset the token and copy it.
2. Add the bot to a server you own, using your application ID: `https://discord.com/oauth2/authorize?client_id=APPLICATION_ID&scope=bot+applications.commands`
3. Run the example with your token:

```sh
git clone https://github.com/Logan9312/Bloodcord && cd Bloodcord
DISCORD_TOKEN=your-token blood run ping.main
```

The example replaces every global command the application already has, so use a new application. Then try `/ping` in your server.

## Development

```sh
blood check
blood test
```

## Licence

[MIT](LICENSE). Bloodcord isn't affiliated with Discord.
