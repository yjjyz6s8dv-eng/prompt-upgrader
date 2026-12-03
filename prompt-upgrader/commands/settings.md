---
description: Show or change prompt-upgrader settings — mode, show, reply language, coach tips
argument-hint: [mode auto|confirm|off] [show compact|full|off] [reply auto|english|<language>] [coach on|off]
allowed-tools: Read, Write, Edit
---

Manage the settings of the prompt-upgrader plugin. Answer in the user's language.

Settings file: `~/.claude/prompt-upgrader.json` (the `.claude` folder in the user's home directory). Format:

```json
{ "mode": "auto", "show": "compact", "reply": "auto", "coach": false }
```

- `mode`
  - `auto` (default): requests are upgraded and the work starts right away.
  - `confirm`: the full upgraded prompt is shown and Claude waits for the user's OK or corrections.
  - `off`: the plugin does nothing.
- `show`: how much of the upgraded prompt appears in the reply.
  - `compact` (default): at most 4 short lines.
  - `full`: every slot (Goal, Context, Requirements, Output, Assumptions).
  - `off`: nothing is shown; Claude just acts on the upgraded prompt. Uses the fewest tokens.
- `reply`: the language Claude writes to the user in.
  - `auto` (default): the language the user wrote in.
  - `english`, or any other language name such as `czech` or `german`: always that language, whatever language the user wrote in.
- `coach`: `true` adds one short tip after bigger answers about what to include next time. Default `false`.

A project can override these in `<project>/.claude/prompt-upgrader.json`. Environment variables `PROMPT_UPGRADER_MODE`, `PROMPT_UPGRADER_SHOW`, `PROMPT_UPGRADER_REPLY` and `PROMPT_UPGRADER_COACH` override both.

Requested change: `$ARGUMENTS`

- If nothing was requested: read the settings file (if it does not exist, the defaults apply) and show the current settings with a one-line explanation of each.
- Otherwise: update only the requested keys, keep all other keys, and create the file if it does not exist. Accept natural variants (for example "confirm", "potvrzování", "anglicky", "on", "zapnout"); store `reply` as a lowercase English language name. If a value is not valid, show the valid options instead of guessing.
- Changes apply from the next message. Confirm what changed in one sentence.
