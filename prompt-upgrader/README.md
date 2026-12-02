# prompt-upgrader

**Write your request in any language, however messy. prompt-upgrader turns it into a clear, structured English prompt, asks only for the context that really matters, then gets it done.**

A plugin for [Claude Code](https://claude.com/claude-code). Made for beginners and for anyone who thinks faster in their own language than in English.

## What it does

Every time you send a message, Claude first:

1. **Sorts it.** A reply or "ok" passes through untouched. A simple question gets a one-line restatement. A real task gets the full upgrade.
2. **Upgrades it** into an English prompt with clear slots: **Goal** (including *why*), **Context**, **Requirements**, **Output**, and **Assumptions** for any gaps it filled.
3. **Checks for missing key context.** If something would really change the result (who it's for, what it's for, which file), it asks up to 3 short questions with options, in your language. Otherwise it goes on.
4. **Does the work**, talking to you in your language.

Illustrative example (Czech in, English prompt out):

> **You:** udělej mi skript na short o zombie, nějak vtipně, asi minutu, minule to bylo moc dlouhý
>
> **Upgraded prompt (EN)**
> > **Goal:** Write a script for a funny YouTube Short about zombies.
> > **Requirements:** Humorous tone; about 60 seconds when spoken; noticeably shorter than the previous script, which was too long.
> > **Output:** A ready-to-record script in Czech.
> > **Assumptions:** One narrator; a hook in the first 3 seconds.

## Install

Requires Claude Code and Python 3.10+ (`python --version` in a terminal; get it from [python.org](https://www.python.org/downloads/) if missing).

In Claude Code:

```
/plugin marketplace add yjjyz6s8dv-eng/prompt-upgrader
/plugin install prompt-upgrader@prompt-upgrader
```

Then start a new session. To update later: `/plugin marketplace update prompt-upgrader`.

Offline alternative: download the repository, unzip it (for example to `C:\Users\you\prompt-upgrader`) and use that folder path in `/plugin marketplace add`.

## Use

Just type as you normally would. In addition:

| You want to... | Do this |
| --- | --- |
| Skip the upgrade for one message | Start it with `*` |
| Upgrade a prompt to copy into another AI (ChatGPT, Gemini...) without running it | `/prompt-upgrader:upgrade <your prompt>` |
| See or change settings | `/prompt-upgrader:settings` |
| Check the rewrite before Claude starts | `/prompt-upgrader:settings mode confirm` |
| Get a short tip after bigger answers on what to include next time | `/prompt-upgrader:settings coach on` |
| Turn it off | `/prompt-upgrader:settings mode off` |

Settings live in `~/.claude/prompt-upgrader.json` (`{"mode": "auto", "coach": false}`). A project can override them in `.claude/prompt-upgrader.json`, and the environment variables `PROMPT_UPGRADER_MODE` and `PROMPT_UPGRADER_COACH` override both.

## Why it works

The rules are based on official guides from Anthropic, OpenAI and Google, plus published research:

- **Restating a request before answering improves results.** [Rephrase and Respond](https://arxiv.org/abs/2311.04205) (Deng et al., 2023) showed gains across tasks and models. Anthropic's own [prompt improver](https://docs.anthropic.com/en/docs/build-with-claude/prompt-engineering/prompt-improver) uses the same idea.
- **Removing noise improves accuracy.** Irrelevant sentences measurably lower accuracy ([Shi et al., ICML 2023](https://arxiv.org/abs/2302.00093)). Regenerating a clean context helps ([System 2 Attention](https://arxiv.org/abs/2311.11829), 51.7% to 61.3% on GSM-IC).
- **English instructions help, especially for smaller models and less common languages** ([XLT, EMNLP 2023](https://arxiv.org/abs/2305.07004); [self-translate, NAACL 2024](https://aclanthology.org/2024.naacl-short.46)). Material to be worked on stays in its original language, because native wording matters for culture-dependent tasks ([Liu et al., NAACL 2025](https://arxiv.org/abs/2403.10258)).
- **Models notice ambiguity but rarely ask** ([Su and Cardie, 2026](https://arxiv.org/abs/2605.25284)), so the plugin explicitly triggers a few targeted questions when key context is missing.
- **It deliberately leaves out tricks that don't work on modern models**: expert personas ([Zheng et al., EMNLP 2024](https://arxiv.org/abs/2311.10054)), tips and threats, and generic "think step by step" ([Wharton Prompting Science Reports](https://gail.wharton.upenn.edu/research-and-insights/)).

## Limits

- **It adds, it doesn't replace.** Claude Code hooks can't swap out your message, so Claude sees your original message plus the upgrade instructions, and shows the upgraded prompt at the top of its reply.
- **It costs some tokens.** About 680 extra input tokens per upgraded message, plus the short upgraded prompt in the reply. Replies and confirmations are skipped automatically.
- **A rewrite can occasionally miss your intent.** Check the Upgraded prompt block; correct it in your next message, or use `confirm` mode.

## Privacy

Everything runs locally. The hook is a small Python script that reads your message and adds instructions. It makes no network calls and stores nothing.

## Development

```
python -m unittest discover tests
```

`eval/` contains a starter set of messy prompts in several languages and a procedure for comparing results with and without the plugin.

## License

MIT, see [LICENSE](LICENSE).
