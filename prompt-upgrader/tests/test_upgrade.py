"""Tests for the prompt-upgrader hook. Run:  python -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, "..", "scripts", "upgrade.py")


def run_hook(payload, env_extra=None, home=None):
    env = dict(os.environ)
    env.pop("PROMPT_UPGRADER_MODE", None)
    env.pop("PROMPT_UPGRADER_COACH", None)
    home = home or tempfile.mkdtemp()
    env["HOME"] = home          # POSIX home
    env["USERPROFILE"] = home   # Windows home
    env.update(env_extra or {})
    raw = payload if isinstance(payload, str) else json.dumps(payload)
    res = subprocess.run([sys.executable, SCRIPT], input=raw.encode("utf-8"),
                         capture_output=True, env=env, timeout=10)
    out = res.stdout.decode("utf-8").strip()
    return res.returncode, (json.loads(out) if out else None)


def ctx(result):
    return result["hookSpecificOutput"]["additionalContext"]


def transcript(entries):
    fd, path = tempfile.mkstemp(suffix=".jsonl")
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        for e in entries:
            fh.write(json.dumps(e) + "\n")
    return path


def assistant(text=None, tool=None):
    content = []
    if text is not None:
        content.append({"type": "text", "text": text})
    if tool:
        content.append({"type": "tool_use", "name": tool, "input": {}})
    return {"type": "assistant", "message": {"role": "assistant", "content": content}}


class TestUpgradeHook(unittest.TestCase):
    def test_upgrades_real_task_in_czech(self):
        code, out = run_hook({"prompt": "udělej mi skript na short o zombie, nějak vtipně, asi minutu"})
        self.assertEqual(code, 0)
        self.assertIn("Upgraded prompt (EN)", ctx(out))
        self.assertIn("carry it out immediately", ctx(out))

    def test_short_task_is_still_upgraded(self):
        # Short does not mean "not a task": vague short prompts benefit the most.
        _, out = run_hook({"prompt": "udělej kalkulačku"})
        self.assertIsNotNone(out)

    def test_skips_slash_commands_and_star(self):
        for p in ["/help", "/prompt-upgrader:settings", "* just do it as is", "*rychle"]:
            _, out = run_hook({"prompt": p})
            self.assertIsNone(out, p)

    def test_skips_acknowledgements_in_many_languages(self):
        for p in ["ok", "Ano, pokračuj.", "díky moc", "yes go ahead", "danke", "sí, gracias", "ок"]:
            _, out = run_hook({"prompt": p})
            self.assertIsNone(out, p)

    def test_skips_empty_and_garbage(self):
        for raw in ["", "not json", "[]", json.dumps({"prompt": "   "})]:
            code, out = run_hook(raw)
            self.assertEqual(code, 0)
            self.assertIsNone(out)

    def test_reply_after_question_is_skipped(self):
        t = transcript([assistant("Pro koho je ten text určený?")])
        _, out = run_hook({"prompt": "pro spolužáky ve třídě, je jim 17", "transcript_path": t})
        self.assertIsNone(out)

    def test_reply_after_ask_user_question_tool_is_skipped(self):
        t = transcript([assistant("Let me check.", tool="AskUserQuestion")])
        _, out = run_hook({"prompt": "the second option", "transcript_path": t})
        self.assertIsNone(out)

    def test_new_task_after_statement_is_upgraded(self):
        t = transcript([assistant("Done. The file is saved.")])
        _, out = run_hook({"prompt": "teď mi napiš popisek na youtube", "transcript_path": t})
        self.assertIsNotNone(out)

    def test_long_message_after_question_is_upgraded(self):
        t = transcript([assistant("Anything else?")])
        long_prompt = " ".join(["slovo"] * 60)
        _, out = run_hook({"prompt": long_prompt, "transcript_path": t})
        self.assertIsNotNone(out)

    def test_tool_only_entries_are_skipped_when_looking_back(self):
        t = transcript([assistant("Which file do you mean?"), assistant(tool="Read")])
        _, out = run_hook({"prompt": "ten druhý", "transcript_path": t})
        self.assertIsNone(out)

    def test_missing_transcript_is_harmless(self):
        _, out = run_hook({"prompt": "napiš mi email učiteli", "transcript_path": "/nope/x.jsonl"})
        self.assertIsNotNone(out)

    def test_mode_off_via_user_config(self):
        home = tempfile.mkdtemp()
        os.makedirs(os.path.join(home, ".claude"))
        with open(os.path.join(home, ".claude", "prompt-upgrader.json"), "w") as fh:
            json.dump({"mode": "off"}, fh)
        _, out = run_hook({"prompt": "napiš mi email učiteli"}, home=home)
        self.assertIsNone(out)

    def test_project_config_overrides_user_config(self):
        home = tempfile.mkdtemp()
        os.makedirs(os.path.join(home, ".claude"))
        with open(os.path.join(home, ".claude", "prompt-upgrader.json"), "w") as fh:
            json.dump({"mode": "off"}, fh)
        proj = tempfile.mkdtemp()
        os.makedirs(os.path.join(proj, ".claude"))
        with open(os.path.join(proj, ".claude", "prompt-upgrader.json"), "w") as fh:
            json.dump({"mode": "confirm"}, fh)
        _, out = run_hook({"prompt": "napiš mi email učiteli", "cwd": proj}, home=home)
        self.assertIn("Carry it out only after the user confirms", ctx(out))

    def test_env_overrides_and_coach(self):
        _, out = run_hook({"prompt": "napiš mi email učiteli"},
                          env_extra={"PROMPT_UPGRADER_MODE": "confirm", "PROMPT_UPGRADER_COACH": "on"})
        self.assertIn("Carry it out only after the user confirms", ctx(out))
        self.assertIn("Tip:", ctx(out))

    def test_invalid_config_falls_back_to_defaults(self):
        home = tempfile.mkdtemp()
        os.makedirs(os.path.join(home, ".claude"))
        with open(os.path.join(home, ".claude", "prompt-upgrader.json"), "w") as fh:
            fh.write("{broken")
        _, out = run_hook({"prompt": "napiš mi email učiteli"}, home=home)
        self.assertIn("carry it out immediately", ctx(out))
        self.assertNotIn("Tip:", ctx(out))


if __name__ == "__main__":
    unittest.main()
