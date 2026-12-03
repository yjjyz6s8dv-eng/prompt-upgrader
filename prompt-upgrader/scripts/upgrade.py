#!/usr/bin/env python3
"""prompt-upgrader v2.1 — hooks for Claude Code.

Turns a messy request written in any language into a clear, structured
English prompt, checks for missing key context, then lets Claude act on it.

Token design (v2.1):
  SessionStart      -> the full protocol, once per session (and again after
                       /clear, /compact or resume, when the context is reset).
  UserPromptSubmit  -> a one-line marker (about 30 tokens) with the current
                       settings. v2.0 re-sent the whole protocol (about 680
                       tokens) with every message, and every copy stayed in
                       the conversation.

Per-message control:
  * at the start of a message  -> skip the upgrade for that message
  /command                     -> never touched
Settings (~/.claude/prompt-upgrader.json, overridden by
<project>/.claude/prompt-upgrader.json, overridden by environment variables):
  mode   auto | confirm | off                  (PROMPT_UPGRADER_MODE)
  show   compact | full | off                  (PROMPT_UPGRADER_SHOW)
  reply  auto | english | <any language name>  (PROMPT_UPGRADER_REPLY)
  coach  true | false                          (PROMPT_UPGRADER_COACH)

The hook never blocks a prompt: on any error it exits silently with code 0.
"""
import json
import os
import re
import sys
import tempfile
import time

VERSION = "2.1.0"
CONFIG_NAME = "prompt-upgrader.json"
DEFAULTS = {"mode": "auto", "show": "compact", "reply": "auto", "coach": False}
MODES = ("auto", "confirm", "off")
SHOWS = ("compact", "full", "off")
STATE_DIR = os.path.join(tempfile.gettempdir(), "prompt-upgrader")
STATE_MAX_AGE = 7 * 24 * 3600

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
    "souhlasim", "jasný", "jasny", "fajn", "paráda", "parada", "skvělé", "skvele", "jop",
    "áno", "vďaka", "vdaka", "dalej", "ďalej", "dál", "dal", "moc", "to", "tak",
    # German
    "ja", "nein", "danke", "weiter", "gut", "genau", "passt", "klar",
    # Spanish / Portuguese / Italian / French
    "sí", "si", "gracias", "vale", "sigue", "claro", "bien", "obrigado", "obrigada", "sim", "não",
    "nao", "grazie", "va", "bene", "oui", "non", "merci", "parfait", "daccord",
    # Polish / Ukrainian / Russian
    "nie", "dziękuję", "dzieki", "dzięki", "так", "ні", "дякую", "да", "нет",
    "спасибо", "давай", "продолжай", "хорошо", "ок",
}

PROTOCOL = """<prompt-upgrader-protocol version="{version}">
This session uses the prompt-upgrader plugin. A user message that carries a [prompt-upgrader ...] marker is a raw request, possibly messy and in any language. Handle it as below. The settings in the marker override the defaults here.

1. Classify:
- PASS: it answers your question, confirms, gives feedback on your last upgrade, or tweaks work in progress. Just continue.
- LIGHT: a simple, clear request. Answer it; show nothing extra.
- FULL: several requirements, a deliverable (text, code, plan, script), files, or a vague goal. Do steps 2-4.

2. Upgrade it into an English prompt with these slots, using only the ones that have content: Goal (including why and for whom), Context, Requirements (phrased as what to do), Output (format, length, tone, language), Assumptions (defaults you chose for minor gaps).
Rules: keep every concrete detail exactly (names, numbers, files, links, quotes, code); never add requirements the user did not state or clearly imply; drop filler and side remarks; record the user's hunches as hunches; keep material to be worked on (text to edit, quotes, wordplay) in its original language; if the user signals ambition, state the quality bar; add no personas, praise, tips, threats or "think step by step".

3. Check: if something that would substantially change the result is missing and cannot be found or reasonably defaulted, ask at most 3 short questions with likely options (use AskUserQuestion if available), then stop.

4. Show and act, following the marker:
- show=compact: before your answer, give the upgraded prompt in at most 4 short lines under "Upgraded prompt (EN)". show=full: all slots as a compact blockquote. show=off: show nothing; just act on it.
- mode=auto: then carry it out. mode=confirm: show it in full and wait for the user's OK or corrections.
- reply=auto: write to the user in the language they wrote in. reply=english or another language: write in that language, whatever language the user wrote in. The deliverable itself uses the language the task requires.
- coach=on: after a FULL answer, one short line starting "Tip:" naming the most useful thing to include next time, unless the request was already complete.
</prompt-upgrader-protocol>"""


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
    for key in DEFAULTS:
        val = os.environ.get("PROMPT_UPGRADER_" + key.upper())
        if val:
            cfg[key] = val

    cfg["mode"] = str(cfg["mode"]).strip().lower()
    if cfg["mode"] not in MODES:
        cfg["mode"] = DEFAULTS["mode"]
    cfg["show"] = str(cfg["show"]).strip().lower()
    if cfg["show"] not in SHOWS:
        cfg["show"] = DEFAULTS["show"]
    reply = re.sub(r"[^\w -]", "", str(cfg["reply"]), flags=re.UNICODE).strip().lower()[:30]
    cfg["reply"] = reply or DEFAULTS["reply"]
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


# --- once-per-session bookkeeping -------------------------------------------

def _state_path(session_id):
    safe = re.sub(r"[^A-Za-z0-9_-]", "", str(session_id or ""))[:100]
    return os.path.join(STATE_DIR, safe) if safe else None


def protocol_sent(session_id):
    path = _state_path(session_id)
    return bool(path) and os.path.isfile(path)


def mark_protocol_sent(session_id):
    path = _state_path(session_id)
    if not path:
        return
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(VERSION)
        _cleanup_state()
    except OSError:
        pass


def _cleanup_state():
    now = time.time()
    try:
        for name in os.listdir(STATE_DIR):
            p = os.path.join(STATE_DIR, name)
            if now - os.path.getmtime(p) > STATE_MAX_AGE:
                os.remove(p)
    except OSError:
        pass


# --- context builders --------------------------------------------------------

def protocol_text():
    return PROTOCOL.format(version=VERSION)


def marker(cfg):
    return "[prompt-upgrader mode={mode} show={show} reply={reply} coach={coach}]".format(
        mode=cfg["mode"], show=cfg["show"], reply=cfg["reply"],
        coach="on" if cfg["coach"] else "off",
    )


def emit(event, context):
    out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": context}}
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    sys.stdout.write(json.dumps(out, ensure_ascii=False))


def handle_session_start(data, cfg):
    if cfg["mode"] == "off":
        return
    emit("SessionStart", protocol_text())
    mark_protocol_sent(data.get("session_id"))


def handle_prompt(data, cfg):
    prompt = (data.get("prompt") or "").strip()
    if should_skip(prompt, cfg, data.get("transcript_path")):
        return
    session_id = data.get("session_id")
    context = marker(cfg)
    # Fallback: the protocol was not loaded at session start (for example the
    # plugin was installed or switched on mid-session). Send it once now.
    if not protocol_sent(session_id):
        context = protocol_text() + "\n" + context
        mark_protocol_sent(session_id)
    emit("UserPromptSubmit", context)


def main():
    try:
        data = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(data, dict):
        return
    cfg = load_config(data.get("cwd"))
    if data.get("hook_event_name") == "SessionStart":
        handle_session_start(data, cfg)
    else:
        handle_prompt(data, cfg)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # never block the user's prompt
    sys.exit(0)
