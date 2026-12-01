# Evaluating prompt-upgrader

Research shows a rewrite can help or hurt, so check that the plugin actually improves results before sharing a new version.

## Procedure

1. Take the prompts in `prompts.md` and add your own real ones. Aim for about 30, in at least 3 languages.
2. For each prompt, run it twice in fresh Claude Code sessions in the same project: once with the plugin off (`PROMPT_UPGRADER_MODE=off`, or start the message with `*`) and once with it on.
3. Save both answers. Label them A and B in random order, so the judge doesn't know which used the plugin.
4. Have a judge (a person, or a fresh Claude session given only the original prompt and both answers) score each pair with the rubric below.
5. Count wins, ties and losses. Look closely at every loss: which rule caused it?

## Rubric (score each answer 1-5)

| Criterion | Question |
| --- | --- |
| Intent | Does it do what the person actually wanted? |
| Completeness | Is every detail from the original request respected? |
| No invention | Does it avoid adding requirements nobody asked for? |
| Language | Is the reply in the person's language, with the deliverable in the right language? |
| Friction | Were any questions it asked necessary, and few? |

Release a version only if it wins or ties on most pairs and never loses on Completeness or No invention.
