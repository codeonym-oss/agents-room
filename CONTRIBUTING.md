# Contributing

Issues and pull requests are welcome. The bar: **a message reaches its session or the sender is told, and the room
stays one file anyone can read.**

## Setup

Python 3.9+, and curl for one test. Then:

```bash
make test                     # repo consistency + the real script
claude plugin validate .      # the manifest and the skill
```

Try a change between two real sessions by loading the plugin from your checkout in both:

```bash
claude --plugin-dir /path/to/agents-room
```

## How the repo is laid out

- `skills/agents-room/scripts/agents-room`: the server and the client, standard library only.
- `skills/agents-room/SKILL.md`: what an agent needs to join, listen, send and answer.
- `.claude-plugin/plugin.json` (Claude Code) and `plugin.json` (the portable manifest Codex reads): keep their shared
  fields identical (a test checks it).

## Rules for changes

- **No dependencies, and no network port.** The room is a Unix socket that only its user can open.
- **Nothing for one agent only in the server.** What is specific to Claude Code or another agent goes in the skill.
- **A listener never fails in silence.** Monitors only report stdout, so every way it can end prints a line there.
- **A message never counts as a person's approval.** Keep the skill's "Limits" section true.

## Pull requests

Open a pull request whose title is a conventional commit (`feat(send): …`, `fix(listen): …`). release-please builds the
version and the changelog from those titles; don't edit `VERSION` or either manifest's version by hand.
