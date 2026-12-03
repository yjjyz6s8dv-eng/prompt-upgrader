# Changelog

## 2.1.0 — 2026-12-03

Much lower token use, and a choice of reply language.

- Fixed: v2.0 re-sent its full instructions (about 680 tokens) with every message, and every copy stayed in the conversation, so cost grew with each turn. The rulebook is now loaded once per session via a `SessionStart` hook; each message adds only a one-line marker of about 15 tokens. About 78-89% fewer extra tokens with default settings.
- New setting `reply`: `auto` (your language, as before), `english`, or any language name.
- New setting `show`: `compact` (default, at most 4 lines), `full`, or `off` (nothing shown, fewest tokens).
- Simple requests no longer get a restatement line.
- If the rulebook was not loaded at session start (for example the plugin was switched on mid-session), it is sent once with the next message.
- Tests extended to 22, including token-budget checks.

## 2.0.0 — 2026-12-01

Rebuilt from an evidence review of official prompting guides and published research.

- Sorts each message as PASS, LIGHT or FULL, so simple requests get a one-line restatement instead of the full structure.
- Fixed slots: Goal (including purpose), Context, Requirements, Output, Assumptions.
- Stricter rewrite rules: keep every concrete detail, never invent requirements, separate the user's hunches from facts, keep material to be worked on in its original language.
- Up to 3 clarifying questions with options, only when missing context would change the result.
- Smarter skipping: slash commands, `*` prefix, acknowledgements in 10+ languages, and short replies right after Claude asked a question.
- Modes: `auto`, `confirm`, `off`; optional `coach` tips. Configurable per user, per project or by environment variable.
- New commands: `/prompt-upgrader:upgrade` (copy-ready prompt for any AI) and `/prompt-upgrader:settings`.
- Windows-friendly hook command (`python3`, falls back to `python`). Never blocks a prompt on error.
- Unit tests and a starter evaluation set.

## 1.0.0 — 2026-12-01

First version (as prompt-polish): a fixed instruction to rewrite every prompt into English and check for missing context.
