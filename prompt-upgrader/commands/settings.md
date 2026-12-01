---
description: Show or change prompt-upgrader settings — mode (auto, confirm, off) and coach tips (on, off)
argument-hint: [mode auto|confirm|off] [coach on|off]
allowed-tools: Read, Write, Edit
---

Manage the settings of the prompt-upgrader plugin. Answer in the user's language.

Settings file: `~/.claude/prompt-upgrader.json` (the `.claude` folder in the user's home directory). Format:

```json
{ "mode": "auto", "coach": false }
```

- `mode`
  - `auto` (default): every request is upgraded, the upgraded prompt is shown, and the work starts right away.
  - `confirm`: the upgraded prompt is shown and Claude waits for the user's OK or corrections before starting.
  - `off`: the plugin does nothing.
- `coach`: `true` adds one short tip after bigger answers about what to include in the prompt next time. Default `false`.

A project can override these in `<project>/.claude/prompt-upgrader.json`. Environment variables `PROMPT_UPGRADER_MODE` and `PROMPT_UPGRADER_COACH` override both.

Requested change: `$ARGUMENTS`

- If nothing was requested: read the settings file (if it does not exist, the defaults apply) and show the current settings with a one-line explanation of each.
- Otherwise: update only the requested keys, keep all other keys, and create the file if it does not exist. Accept natural variants (for example "confirm", "potvrzování", "on", "zapnout"). If a value is not valid, show the valid options instead of guessing.
- Changes apply from the next message. Confirm what changed in one sentence.
