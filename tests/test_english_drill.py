import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "scripts",
    "english_drill.py",
)


def load_module():
    spec = importlib.util.spec_from_file_location("english_drill", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ClassifyTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_real_intent_is_detected(self):
        text = "我现在有点迷糊了，你帮我输出我的全部需求和整套方案"
        self.assertEqual(self.mod.classify_intent(text), "soft")

    def test_continuation_is_off(self):
        self.assertEqual(self.mod.classify_intent("继续"), "off")

    def test_pasted_task_is_off(self):
        text = "读 /Users/csb/Desktop/museloop-tasks/T-deploy3.md 并严格按里面的要求执行"
        self.assertEqual(self.mod.classify_intent(text), "off")

    def test_explicit_drill_is_strong(self):
        self.assertEqual(self.mod.classify_intent("来练一下英语"), "strong")


class EnglishDetectTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_level_thresholds(self):
        short = "Deploy it to the server."
        self.assertFalse(self.mod.is_english(short, 1))
        long = "Please deploy Penpot with Docker Compose into the target directory."
        self.assertTrue(self.mod.is_english(long, 1))
        self.assertTrue(self.mod.is_english(long, 2))

    def test_chinese_is_not_english(self):
        text = "帮我把 penpot 部署到 /data/Penpot 目录"
        for level in (1, 2, 3, 4):
            self.assertFalse(self.mod.is_english(text, level))

    def test_english_sentence(self):
        text = (
            "Please deploy Penpot with Docker Compose into the /data/Penpot "
            "directory on the test server."
        )
        for level in (1, 2, 3, 4):
            self.assertTrue(self.mod.is_english(text, level))

    def test_path_tokens_do_not_count(self):
        text = "/Users/csb/Desktop/museloop-tasks/T-deploy3.md"
        self.assertFalse(self.mod.is_english(text, 1))


class WriteHintTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_write_commands_detected(self):
        for command in (
            "rm -rf /tmp/foo",
            "git commit -m 'x'",
            "docker compose up -d",
            "mkdir -p /data/Penpot",
            "ssh user@host 'ls'",
            "echo hi > /tmp/out.txt",
        ):
            self.assertTrue(self.mod.WRITE_HINTS.search(command), command)

    def test_read_commands_not_detected(self):
        for command in (
            "ls -la /Users/csb",
            "cat /tmp/foo.log",
            "git status --short",
            "rg -n TODO /Users/csb/x",
            "codex features list",
        ):
            self.assertFalse(self.mod.WRITE_HINTS.search(command), command)


class LevelTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_levels(self):
        self.assertEqual(self.mod.level_for(1), 1)
        self.assertEqual(self.mod.level_for(7), 1)
        self.assertEqual(self.mod.level_for(8), 2)
        self.assertEqual(self.mod.level_for(14), 2)
        self.assertEqual(self.mod.level_for(15), 3)
        self.assertEqual(self.mod.level_for(21), 3)
        self.assertEqual(self.mod.level_for(22), 4)


class HookEndToEndTest(unittest.TestCase):
    def run_hook(self, payload):
        env = dict(os.environ)
        env["PLUGIN_DATA"] = tempfile.mkdtemp()
        result = subprocess.run(
            ["/usr/bin/python3", SCRIPT],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def test_chinese_requirement_is_blocked(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s1",
                "prompt": "我现在有点迷糊了，你帮我输出我的全部需求和整套方案",
            }
        )
        self.assertEqual(out.get("decision"), "block")

    def test_english_requirement_passes_with_context(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s2",
                "prompt": "Please deploy Penpot into the /data/Penpot directory on the test server.",
            }
        )
        self.assertIn("hookSpecificOutput", out)

    def test_escape_hatch(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s3",
                "prompt": "/noskill 帮我继续干",
            }
        )
        self.assertEqual(out, {})

    def test_write_tool_denied_without_english(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s4",
                "tool_name": "Bash",
                "tool_input": {"command": "docker compose up -d"},
            }
        )
        self.assertEqual(
            out.get("hookSpecificOutput", {}).get("permissionDecision"), "deny"
        )

    def test_read_tool_allowed(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s4",
                "tool_name": "Bash",
                "tool_input": {"command": "ls -la"},
            }
        )
        self.assertEqual(out, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
