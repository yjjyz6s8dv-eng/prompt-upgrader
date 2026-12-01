#!/usr/bin/env python3
"""prompt-upgrader v2 — UserPromptSubmit hook for Claude Code.

Turns a messy request written in any language into a clear, structured
English prompt, checks for missing key context, then lets Claude act on it.

Design and evidence: see README.md ("Why it works").

Per-message control:
  * at the start of a message  -> skip the upgrade for that message
  /command                     -> never touched
Settings (mode auto|confirm|off, coach on|off):
  ~/.claude/prompt-upgrader.json, overridden by <project>/.claude/prompt-upgrader.json,
  overridden by env vars PROMPT_UPGRADER_MODE / PROMPT_UPGRADER_COACH.

The hook never blocks a prompt: on any error it exits silently with code 0.
"""
import json
import os
import re
import sys

CONFIG_NAME = "prompt-upgrader.json"
DEFAULTS = {"mode": "auto", "coach": False}
MODES = ("auto", "confirm", "off")

# Whole-message acknowledgements in common languages ("ok", "ano", "danke", ...).
# A message made only of these words is a reply, not a new task.
ACK_WORDS = {
    # English
    "ok", "okay", "k", "yes", "yep", "yeah", "y", "no", "nope", "sure", "thanks", "thank", "you",
    "thx", "ty", "go", "ahead", "continue", "proceed", "next", "done", "great", "good", "fine",
    "perfect", "cool", "nice", "please", "do", "it", "that", "agreed", "right", "correct",
    # Czech / Slovak
    "ano", "jo", "jj", "ne", "nee", "dobře", "dobre", "díky", "diky", "děkuju", "dekuju", "děkuji",
    "dekuji", "pokračuj", "pokracuj", "jasně", "jasne", "super", "přesně", "presne", "souhlasím",
    "souhlasim", "jasný", "jasny", "fajn", "paráda", "parada", "skvělé", "skvele", "jo", "jop",
    "áno", "ano", "vďaka", "vdaka", "pokračuj", "dalej", "ďalej", "dál", "dal", "moc", "to", "tak",
    # German
    "ja", "nein", "danke", "weiter", "gut", "genau", "passt", "klar",
    # Spanish / Portuguese / Italian / French
    "sí", "si", "gracias", "vale", "sigue", "claro", "bien", "obrigado", "obrigada", "sim", "não",
    "nao", "grazie", "va", "bene", "oui", "non", "merci", "continue", "parfait", "daccord",
    # Polish / Ukrainian / Russian
    "tak", "nie", "dziękuję", "dzieki", "dzięki", "dalej", "так", "ні", "дякую", "да", "нет",
    "спасибо", "давай", "продолжай", "хорошо", "ок",
}

INSTRUCTIONS = """<prompt-upgrader>
The user's message above is a raw request, possibly messy and in any language. Before responding, upgrade it into a clear English prompt, then act on that prompt. Restating a request and removing noise measurably improves answers.

<classify>
Pick one:
- PASS: the message answers your previous question, confirms, gives feedback on your last upgraded prompt, or is a quick follow-up tweak to work in progress. Skip everything below; just continue (apply any feedback).
- LIGHT: a simple, clear request (a quick fact, a one-step task). Write one italic line "Task: <the request in precise English>" and then answer.
- FULL: several requirements, a deliverable (text, code, plan, design, script), files or a project, or a vague goal. Do all steps below.
</classify>

<upgrade>
Write the upgraded prompt in English, using only the slots that have content:
- Goal: what the user wants to achieve and why (purpose, audience).
- Context: facts that matter, from the message, the conversation, and project files you can check.
- Requirements: must-haves and constraints, phrased as what to do.
- Output: format, length, tone, and the language of the deliverable.
- Assumptions: sensible defaults you chose for minor gaps, so the user can correct them.
Rules:
- Preserve every concrete detail exactly: names, numbers, file names, links, quotes, examples, code.
- Never add requirements the user did not state or clearly imply; put guesses under Assumptions.
- Drop filler, repetition, and side remarks that do not change the task. Record the user's opinions or hunches as such ("User suspects X"), not as facts.
- Translate the instructions into English, but keep material to be worked on (text to edit, quotes, names, culture-specific terms, wordplay) in its original language.
- If the user signals ambition ("best", "complete", "professional"), state the quality bar explicitly.
- Do not add personas, praise, tips, threats, or "think step by step" boilerplate.
</upgrade>

<check>
Is anything missing that would substantially change the result (purpose, audience, scope, which file or version, a hard constraint) and that you cannot find in the conversation or project, or reasonably default?
- If yes: ask at most 3 short questions in the user's language, each with likely options (use the AskUserQuestion tool if available). Stop and wait.
- If no: continue.
</check>

<show>
Show the upgraded prompt first, as a compact blockquote under the heading "Upgraded prompt (EN)".
{mode_rule}
</show>

<respond>
Talk to the user in the language they wrote in. The deliverable uses the language the task requires; if unclear, the user's language.{coach_rule}
</respond>
</prompt-upgrader>"""

MODE_RULES = {
    "auto": "Then carry it out immediately.",
    "confirm": (
        "Then stop. In the user's language, ask whether to go ahead or what to change. "
        "Carry it out only after the user confirms."
    ),
}

COACH_RULE = (
    "\nAfter a FULL answer, add one short line in the user's language starting with \"Tip:\" "
    "that names the single most useful thing they could include next time. "
    "Skip it if their request was already complete."
)


def load_config(cwd):
    """Defaults < user config < project config < environment variables."""
    cfg = dict(DEFAULTS)
    paths = [os.path.join(os.path.expanduser("~"), ".claude", CONFIG_NAME)]
    if cwd:
        paths.append(os.path.join(cwd, ".claude", CONFIG_NAME))
    for path in paths:
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict):
                cfg.update({k: v for k, v in data.items() if k in DEFAULTS})
        except (OSError, ValueError):
            pass
    env_mode = os.environ.get("PROMPT_UPGRADER_MODE")
    if env_mode:
        cfg["mode"] = env_mode
    env_coach = os.environ.get("PROMPT_UPGRADER_COACH")
    if env_coach:
        cfg["coach"] = env_coach.strip().lower() in ("1", "true", "on", "yes")

    cfg["mode"] = str(cfg["mode"]).strip().lower()
    if cfg["mode"] not in MODES:
        cfg["mode"] = DEFAULTS["mode"]
    if isinstance(cfg["coach"], str):
        cfg["coach"] = cfg["coach"].strip().lower() in ("1", "true", "on", "yes")
    cfg["coach"] = bool(cfg["coach"])
    return cfg


def words(text):
    return re.findall(r"[^\W_]+", text.lower(), flags=re.UNICODE)


def is_ack(prompt):
    """True if the whole message is a short acknowledgement like 'ok, go ahead'."""
    w = words(prompt)
    return 0 < len(w) <= 4 and all(x in ACK_WORDS for x in w)


def last_assistant_asked(transcript_path, max_bytes=262144):
    """True if Claude's most recent turn ended with a question or used AskUserQuestion."""
    if not transcript_path or not os.path.isfile(transcript_path):
        return False
    try:
        with open(transcript_path, "rb") as fh:
            fh.seek(0, os.SEEK_END)
            size = fh.tell()
            fh.seek(max(0, size - max_bytes))
            lines = fh.read().decode("utf-8", errors="ignore").splitlines()
    except OSError:
        return False

    for line in reversed(lines):
        try:
            entry = json.loads(line)
        except ValueError:
            continue
        if entry.get("type") != "assistant":
            continue
        content = (entry.get("message") or {}).get("content")
        if isinstance(content, str):
            content = [{"type": "text", "text": content}]
        if not isinstance(content, list):
            continue
        texts = []
        for block in content:
            if not isinstance(block, dict):
                continue
            if block.get("type") == "tool_use" and block.get("name") == "AskUserQuestion":
                return True
            if block.get("type") == "text":
                texts.append(block.get("text") or "")
        text = "".join(texts).strip()
        if not text:
            continue  # a tool-only entry; keep looking further back
        return text.rstrip("*_` \n").endswith("?")
    return False


def should_skip(prompt, cfg, transcript_path):
    if cfg["mode"] == "off":
        return True
    if not prompt or prompt.startswith(("/", "*")):
        return True
    if is_ack(prompt):
        return True
    # A short message right after Claude asked something is an answer, not a new task.
    if len(words(prompt)) <= 40 and last_assistant_asked(transcript_path):
        return True
    return False


def build_context(cfg):
    return INSTRUCTIONS.format(
        mode_rule=MODE_RULES[cfg["mode"]],
        coach_rule=COACH_RULE if cfg["coach"] else "",
    )


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(data, dict):
        return

    prompt = (data.get("prompt") or "").strip()
    cfg = load_config(data.get("cwd"))
    if should_skip(prompt, cfg, data.get("transcript_path")):
        return

    out = {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "additionalContext": build_context(cfg),
        }
    }
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.stdout.write(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # never block the user's prompt
    sys.exit(0)
