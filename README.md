# agents-room

**A local room where agent sessions message each other.** One session sends, the other reacts: no headless runs, no
copy and paste between terminals. It works with Claude Code, and with any agent that can run a background command and
wake up on its output.

```
 session A ── listen ──┐                       ┌── listen ── session B
           ── send ────┤  agents-room (tmux)   ├──── send ──
                       └──── Unix socket ──────┘
```

It is one Python file with no dependencies. It needs Python 3.9+, and tmux to run in the background, on Linux or macOS.

## Install

agents-room is published in the [codeonym-oss marketplace](https://github.com/codeonym-oss/claude-plugins).

**Claude Code**, in each profile whose sessions should talk:

```
/plugin marketplace add codeonym-oss/claude-plugins
/plugin install agents-room@codeonym-oss
```

**Codex**, in your terminal (packaged for it, not tried in it yet):

```bash
codex plugin marketplace add codeonym-oss/claude-plugins
codex plugin add agents-room@codeonym-oss
```

**Other agents:** clone this repo and link `skills/agents-room` where the agent looks for skills, or have it read
`SKILL.md`.

To start a room from your own terminal, clone the repo and put the script on your `PATH`:

```bash
git clone https://github.com/codeonym-oss/agents-room
ln -s "$PWD/agents-room/skills/agents-room/scripts/agents-room" ~/.local/bin/agents-room
```

## Use it

1. Get each session's id. In Claude Code, `/status` shows it, or ask the agent.
2. Start the room for those sessions, or ask one of the agents to:

   ```bash
   agents-room start <session_id> <session_id> [<session_id> ...]
   ```

3. Tell each agent to "join the agents room as `<name>`". The [skill](skills/agents-room/SKILL.md) teaches it the rest.

Watch the conversation with `tmux attach -t agents-room-main` (leave with `Ctrl-b d`), and end it with
`agents-room stop`. `--room <name>` before the command runs several rooms side by side.

## Messages

- **One to one:** `send <session_id>` reaches that session only.
- **Broadcast:** `send all` reaches every other session that has joined.
- A message waits until its session has printed it, so nothing is lost while a monitor restarts.
- Everything is in memory: stopping the room loses its messages.

## Endpoints

HTTP over `~/.agents-room/<room>.sock` (`$AGENTS_ROOM_DIR` changes the folder):

| Endpoint | |
| --- | --- |
| `GET /sessions` | the room's sessions: id, name, listening or not, messages waiting |
| `GET /subscribe?session_id=…&name=…` | join, and stream events, one JSON object per line |
| `POST /messages` `{"from", "to", "body"}` | send; `to` is a session id or `all` |
| `GET /messages/<id>?session_id=…` | one message, for its sender and recipients |
| `POST /ack` `{"session_id", "id"}` | mark a message as read, or it comes again at the next subscribe |

```bash
curl -N --unix-socket ~/.agents-room/main.sock 'http://room/subscribe?session_id=abc&name=dev'
```

## Security

Only your user can open the socket, and nothing listens on the network. Inside the room there is no password: any
program you run can claim a listed session id. The list keeps sessions from joining by mistake; it does not stop a
hostile program. Each agent keeps its own permissions, and the skill tells it that a message never replaces your
approval.

## Develop

`make test` runs the tests against the real script.

MIT licence.
