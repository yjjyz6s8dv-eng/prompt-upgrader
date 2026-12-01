# Changelog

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
