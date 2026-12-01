---
description: Turn a prompt (any language) into a strong English prompt you can copy into any AI. Does not run it.
argument-hint: <your prompt in any language>
---

Upgrade the prompt below into a clear, structured English prompt that the user can copy into any AI tool. Do NOT carry out the task itself.

<raw_prompt>
$ARGUMENTS
</raw_prompt>

If the raw prompt is empty, ask the user (in their language) to paste the prompt they want upgraded, and stop.

Write the upgraded prompt in English, using only the slots that have content:
- Goal: what the user wants to achieve and why (purpose, audience).
- Context: the facts that matter.
- Requirements: must-haves and constraints, phrased as what to do.
- Output: format, length, tone, and the language of the result.
- Assumptions: sensible defaults you chose for minor gaps.

Rules:
- Preserve every concrete detail exactly: names, numbers, links, quotes, examples, code.
- Never add requirements the user did not state or clearly imply; put guesses under Assumptions.
- Drop filler and side remarks that do not change the task.
- Keep material to be worked on (text to edit, quotes, culture-specific terms) in its original language.
- If the result should be in a language other than English, say so explicitly under Output.
- Do not add personas, praise, tips, threats, or "think step by step" boilerplate.

Reply in the user's language with:
1. The upgraded prompt in a single fenced code block, ready to copy.
2. If something important is missing, up to 3 short questions (with likely options) whose answers would make the prompt stronger.
3. One line explaining the most important improvement you made.
