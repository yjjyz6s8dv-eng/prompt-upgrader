<div align="center">

# prompt-upgrader

**Write your request in any language, however messy.<br>Get a clear, structured English prompt and a better result.**

A plugin for [Claude Code](https://claude.com/claude-code)

[![tests](https://github.com/yjjyz6s8dv-eng/prompt-upgrader/actions/workflows/tests.yml/badge.svg)](https://github.com/yjjyz6s8dv-eng/prompt-upgrader/actions/workflows/tests.yml)
[![version](https://img.shields.io/badge/version-2.1.0-blue)](prompt-upgrader/CHANGELOG.md)
[![license: MIT](https://img.shields.io/badge/license-MIT-green)](LICENSE)
[![python](https://img.shields.io/badge/python-3.10%2B-informational)](https://www.python.org/downloads/)

</div>

---

Most people don't write good prompts. They write the way they think: in their own language, with side remarks, and without the one detail that matters most. **prompt-upgrader** fixes that automatically, on every message, so you can focus on what you want instead of how to phrase it.

## How it works

```
your message (any language)
        │
        ▼
  ┌─────────────┐   reply / "ok"     ──▶ passes through untouched
  │  classify   │   simple question  ──▶ answered directly
  └─────────────┘   real task        ──▶ full upgrade ▼
        │
        ▼
  Upgraded prompt (EN): Goal · Context · Requirements · Output · Assumptions
        │
        ▼
  key context missing? ──yes──▶ up to 3 short questions, in your language
        │ no
        ▼
  Claude does the work and answers in your language (or one you choose)
```

**Example** (illustrative)

> **You:** udělej mi skript na short o zombie, nějak vtipně, asi minutu, minule to bylo moc dlouhý
>
> **Upgraded prompt (EN)**
> > **Goal:** Write a script for a funny YouTube Short about zombies.<br>
> > **Requirements:** Humorous tone; about 60 seconds when spoken; noticeably shorter than the previous script.<br>
> > **Output:** A ready-to-record script in Czech.<br>
> > **Assumptions:** One narrator; a hook in the first 3 seconds.

## Install

Requires Claude Code and Python 3.10+.

```
/plugin marketplace add yjjyz6s8dv-eng/prompt-upgrader
/plugin install prompt-upgrader@prompt-upgrader
```

Start a new session. That's it: from now on every message is upgraded automatically.

## Usage

| You want to... | Do this |
| --- | --- |
| Just work | Type as usual, in any language |
| Skip the upgrade for one message | Start it with `*` |
| Get a copy-ready prompt for another AI, without running it | `/prompt-upgrader:upgrade <your prompt>` |
| Review the upgraded prompt before Claude starts | `/prompt-upgrader:settings mode confirm` |
| Always get replies in English (or any language) | `/prompt-upgrader:settings reply english` |
| Hide the upgraded prompt, use the fewest tokens | `/prompt-upgrader:settings show off` |
| Get a short tip after bigger answers | `/prompt-upgrader:settings coach on` |
| Turn it off | `/prompt-upgrader:settings mode off` |

## Light on tokens

The full rulebook is loaded once per session. Each message adds only a one-line marker of about 15 tokens, and the upgraded prompt shows in at most 4 lines. Compared with v2.0, a 30-message session uses about 86% fewer extra tokens. Details: [token cost](prompt-upgrader/README.md#token-cost).

## Built on evidence

The rules follow the official prompting guides by **Anthropic**, **OpenAI** and **Google**, and published research on rephrasing, irrelevant context, multilingual prompting and clarifying questions. Tricks that don't help modern models, like expert personas, tips, threats or generic "think step by step", are deliberately left out.

Details, sources and limitations: **[plugin documentation](prompt-upgrader/README.md)**.

## Repository layout

```
.claude-plugin/marketplace.json   marketplace listing the plugin
prompt-upgrader/
├── .claude-plugin/plugin.json    plugin manifest
├── hooks/hooks.json              runs the upgrade on every message
├── scripts/upgrade.py            the hook (local, no network calls)
├── commands/                     /prompt-upgrader:upgrade and :settings
├── tests/                        unit tests (run in CI on Windows, macOS, Linux)
└── eval/                         test prompts and evaluation procedure
```

## Contributing

Issues and pull requests are welcome. Before submitting, run the tests:

```
cd prompt-upgrader
python -m unittest discover tests
```

## License

[MIT](LICENSE) © 2026 yjjyz6s8dv-eng
