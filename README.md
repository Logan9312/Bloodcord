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
        let bot = bloodcord.bot(bloodcord.token_from_env()?)
        defer bot.close()
        provide { bloodcord.Live(bot, .{}), MyBot } {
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
- **`bloodcord.bot`** makes the bot, and `bloodcord.run` connects it and handles events until it stops.

The [API reference](https://logan9312.github.io/Bloodcord/) lists every public function and type.

More examples, each a complete bot in one `main.blood`:

- [`ping`](examples/ping/main.blood): the smallest bot
- [`options`](examples/options/main.blood): choices, optional options, limits and translations
- [`http_interactions`](examples/http_interactions/main.blood): commands over HTTP, without a gateway connection
- [`oauth2`](examples/oauth2/main.blood): turning a login code into a user's access token
- [`resuming`](examples/resuming/main.blood): events sent during a restart still arrive
- [`sharding`](examples/sharding/main.blood): one bot split over several processes
- [`subcommands`](examples/subcommands/main.blood): `/shop buy` and `/shop sell`
- [`autocomplete`](examples/autocomplete/main.blood): suggestions while someone types
- [`components`](examples/components/main.blood): buttons, a menu and a modal
- [`followups`](examples/followups/main.blood): a second message after the reply
- [`context_menus`](examples/context_menus/main.blood): commands in the right-click menu of users and messages
- [`echo`](examples/echo/main.blood): joining a voice channel, hearing people and talking
- [`embeds`](examples/embeds/main.blood): a reply with an embed and a file
- [`events`](examples/events/main.blood): reacting to events, setting the bot's status and stopping cleanly
- [`play`](examples/play/main.blood): playing a sound file in a voice channel
- [`replies`](examples/replies/main.blood): replying to a message
- [`permissions`](examples/permissions/main.blood): checking what someone may do, using the cache
- [`several_bots`](examples/several_bots/main.blood): two bots with the same commands in one program
- [`voice`](examples/voice/main.blood): saying who is in voice, using the cache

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

Inside a handler, calls come from the bot that received the event. Anywhere else, call them on the bot itself. It doesn't need to be running:

```rust
let bot = bloodcord.bot(token)
defer bot.close()
bot.create_message(channel_id, bloodcord.MessageCreate { content: "Hello" })?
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

Some intents have to be switched on in the Developer Portal first. Reading the text of every message needs one more than your events ask for: `bloodcord.Live(bot, .{ extra_intents: [.MessageContent] })`.

## Several bots

Make as many bots as you like, at any time. Each has its own token and rate limits, and they can share the same handlers:

```rust
let _ = all {
    { provide { bloodcord.Live(main_bot, .{}), MyBot } { bloodcord.run()? } },
    { provide { bloodcord.Live(custom_bot, .{}), MyBot } { bloodcord.run()? } },
}
```

With `all`, an error that stops one bot stops the others too. To keep them apart, catch each bot's errors or start it with `fork`. A crash, such as a number overflow, always stops the whole program.

## Stopping

`bot.stop()` disconnects one bot, and its `bloodcord.run()` returns once its handlers finish. A stopped bot can't run again, so make a new one.

`bloodcord.run_until_stopped()` runs the bot until Ctrl+C or a `SIGTERM`. It then goes offline, lets handlers that already started finish, and returns, so a `defer` after it can close your database. A second Ctrl+C quits at once. On Linux, call it before starting tasks of your own with `fork`, or the first Ctrl+C quits at once too. Calling Discord first is fine.

Calls to Discord share connections, which `bloodcord.Host` keeps for 30 seconds after their last use. To keep them longer, provide your own client next to `bloodcord.Live`, such as `http.Client.Reactor(http.ClientReactorConfig { idle_pool_timeout_ms: 90_000 })`.

## Commands over HTTP

Discord can send interactions to your own web server instead of the gateway. Bloodcord checks the signature and runs the same handlers:

```rust
let key = bloodcord.public_key(public_key_from_the_developer_portal)?
match key.read(signature, timestamp, body) {
    .Unverified => respond(401),
    .Malformed => respond(400),
    .Ping => respond_json(200, r#"{"type":1}"#),
    .Received(interaction) => { queue(interaction); respond(202) },
}
```

Answer Discord first, then call `bloodcord.handle_interaction(interaction)` from another task. [`http_interactions`](examples/http_interactions/main.blood) is a complete bot that does this.

## Log in with Discord

`OAuth2Client` turns the code from Discord's login page into a user's access token, refreshes it and revokes it. It uses the application's client secret, not a bot token:

```rust
let client = bloodcord.OAuth2Client { id: application_id, secret: client_secret }
let token = client.exchange_code(code, redirect_uri)?
```

Create a random `state` for each login and check it when the user comes back, as Discord advises.

## Resuming after a restart

Discord can hold on to a bot's events for a few minutes while it restarts:

```rust
provide { bloodcord.Live(bot, .{ resume: saved, keep_sessions: true }), MyBot } {
    bloodcord.run_until_stopped()?
}
save(bot.sessions())
```

`keep_sessions` leaves the sessions open when the bot stops, so it looks online until they run out. Store `bot.sessions()` anywhere, such as in a file, and pass it as `resume` next time. A session that Discord no longer has is replaced by a normal login. [`resuming`](examples/resuming/main.blood) is a complete bot that does this.

Discord doesn't send `ready` or the bot's servers again after a resume, so `bloodcord.Cached` starts empty.

## Remembering servers

Add `bloodcord.Cached` to keep servers, channels, threads and roles in memory, so looking one up doesn't call Discord:

```rust
provide { bloodcord.Live(bot, .{}) } {
    provide { bloodcord.Cached(.{}), MyBot } {
        bloodcord.run()?
    }
}
```

Handlers that need `bloodcord.Cache` can then look things up, or ask what a member or the bot itself may do in a channel:

```rust
let role = bloodcord.Cache.role(guild_id, role_id)
let can_post = bloodcord.Cache.my_permissions(guild_id, channel_id) is .Some(mine) && mine.has(.SendMessages)
let allowed = bloodcord.Cache.permissions(guild_id, channel_id, user_id, member)
if allowed is .Some(permissions) && permissions.has(.PinMessages) { bloodcord.create_pin(channel_id, message_id)? }
```

The cache is up to date with an event before your handler gets it. It never calls Discord, so anything it doesn't know is `None`. Messages and archived threads aren't kept.

`Cache.me()` is the bot's own user. `Cache.guilds()` lists its servers, and `Cache.is_available(guild_id)` is `false` while a server is still loading or has an outage.

A thread follows the permissions of its channel, and `SendMessages` tells you whether someone can send in the thread. For a private thread the answer is `None` unless they can manage threads or can't see its channel, because the cache doesn't know who was added to it. `my_permissions` does answer there.

Two more things are kept only when you ask for them:

```rust
bloodcord.Cached(.{ members: true, voice: true })
```

- `members` keeps other people for `Cache.member` and `Cache.members`, and turns on `Cache.member_count`. Switch on the Server Members intent in the Developer Portal first. Discord doesn't send everyone at the start, so the cache knows people who joined, were in voice or were in a list you requested. To load a whole server, request it when `guild_create` arrives:

  ```rust
  bloodcord.Gateway.send_command(.RequestGuildMembers(.{ guild_id, query: .Some("") }))
  ```

- `voice` keeps who is in which voice channel, for `Cache.voice_state` and `Cache.voice_states`.

## Voice

Add `bloodcord.voice.Live` inside `bloodcord.Live` to let the bot join voice channels:

```rust
provide { bloodcord.Live(bot, .{}) } {
    provide { bloodcord.voice.Live, MyBot } {
        bloodcord.run()?
    }
}
```

Handlers that ask for `bloodcord.voice.Voice` can then join, talk and listen:

```rust
let song = bloodcord.voice.opus_frames(std.sys.Fs.read("song.opus")?)
let call = bloodcord.voice.join(guild_id, channel_id)?
defer call.leave()
for frame in song { call.send(frame)? }
```

Audio is [Opus](https://opus-codec.org) in both directions, 48 kHz stereo. `opus_frames` reads mono and stereo `.opus` files, and gives an empty list for anything else. To make one from another sound file, use `ffmpeg -i song.mp3 -c:a libopus song.opus`.

- `send` waits until there is room for the next frame, so you can send a whole song in a loop. While nobody else is in the channel it keeps time but sends nothing.
- `receive` waits for the next packet and says who it is from. One task can receive while another sends.
- Discord doesn't answer when a bot can't join, because the channel is full or the bot isn't allowed in, so `join` keeps waiting. To give up after a while, `race` it against a sleep.
- When the call ends for good, such as when someone disconnects the bot, `send` and `receive` fail with a `VoiceError` that says why.

Bloodcord reconnects by itself and follows the bot when it is moved to another channel or voice server. Calls are end-to-end encrypted with [DAVE](https://daveprotocol.com), as Discord requires. This encryption hasn't had a security audit, and neither has the cryptography in Blood that it uses.

[`play`](examples/play/main.blood) and [`echo`](examples/echo/main.blood) are complete bots that do this.

## Sharding

Discord makes bots in more than 2,500 servers split their servers over several connections, called shards. Bloodcord opens as many as Discord recommends, all in one process, so your code stays the same. Every shard shares the same rate limits, handlers and cache, and a status you set appears on all of them.

`ready` runs once for each shard. To choose the number yourself, use `bloodcord.Live(bot, .{ shards: .All { total: 16 } })`.

To have Discord compress what it sends, use `bloodcord.Live(bot, .{ compression: .ZstdStream })`. It saves bandwidth, mostly for larger bots.

Discord allows a bot about 1,000 logins a day, and resets its token if it goes over. If fewer are left than the shards need, `run()` fails with `NotEnoughLogins`, which says when they reset. Logins after that aren't counted.

To split one bot over several processes, give each a part of the shards and all of them the same total:

```rust
bloodcord.Live(bot, .{ shards: .Range { first: 8, count: 8, total: 16 } })
```

[`sharding`](examples/sharding/main.blood) is a complete bot that does this. Each process only knows its own servers, requests and logins:

- Discord's limits are for the whole bot, so start the processes one after another, and expect some rate limits if together they make more than 50 requests a second.
- Direct messages only arrive in the process with shard 0.
- A status you set, and commands sent with `send_command`, only reach the shards of that process.
- Register commands from one process.

## Status

Working:

- Every REST call Discord documents, except the server widget image, exchanging OAuth2 codes for tokens, and the ones Discord has deprecated or disabled
- Every documented gateway event. `on.unknown` passes on new ones Bloodcord doesn't know yet, with their name and JSON
- Slash commands with every option type, choices, subcommands, autocomplete, permissions and translations
- User and message commands, buttons, menus and modals
- Embeds, files, polls and Discord's newer message layouts
- Setting the bot's status and sending the other gateway commands
- Reconnecting by itself and resuming, so events sent during a short drop still arrive. The bot only stops for problems a retry can't fix, such as a wrong token or an intent you haven't enabled
- Sharding, in one process or several
- Rate limits. Requests wait their turn instead of failing. If the wait would be longer than two minutes, the call fails with `RateLimited`, which says how long to wait. Change that with `longest_rate_limit_wait_ms` in `Config`
- An optional cache of servers, channels, threads and roles, and of members and voice if you want them. It also works out what the bot or a member may do
- Voice calls, with end-to-end encryption
- Handling events at the same time, so a slow handler doesn't hold up the others

The API types are generated from Discord's published API, and a daily check reports when Discord changes it.

## Add it to a project

Add Bloodcord to `package.blood`:

```rust
Package {
    name: "mybot"
    entry: "mybot.main"
    toolchain: "0.0.24"
    deps: [
        Dep {
            name: "bloodcord"
            source: .Git { url: "https://github.com/Logan9312/Bloodcord", branch: "main" }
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

Then run `blood pkg lock`. It saves the exact commit in `package.lock`, so your bot stays on that version until you update it:

```sh
blood pkg update bloodcord
```

Blood gives packages no permissions by default, so `caps` and `grants` list what Bloodcord and Blood's `http` package need.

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
voice/fetch-official-data.sh
blood test
cd tools && blood run
```

The last one rewrites `api/generated` from Discord's API.

## Licence

[MIT](LICENSE). Bloodcord isn't affiliated with Discord.
