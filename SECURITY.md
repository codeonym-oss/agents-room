# Security policy

## Supported versions

The latest minor release (`0.x`) gets fixes. Older versions: upgrade the plugin.

## Reporting a vulnerability

Please **don't open a public issue**. Report it privately through GitHub:
**Security → Report a vulnerability** on https://github.com/codeonym-oss/agents-room/security/advisories/new

Include what you found, how to reproduce it, and the impact.

## Scope

- Another user of the machine, or a web page, reaching a room.
- A message that runs a command, or writes a file, without the receiving agent deciding to.
- A session reading a one-to-one message that was not for it through the room's normal commands.
- Out of scope: a program run by the same user claiming a listed session id. The room has no password, as the README
  says.
