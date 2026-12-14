import importlib.util
import json
import os
import subprocess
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

    def test_question_is_soft(self):
        self.assertEqual(self.mod.classify_intent("这个方案和另一个方案有什么区别，哪个更好？"), "soft")


class EnglishDetectTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_chinese_is_not_english(self):
        text = "帮我把 penpot 部署到 /data/Penpot 目录"
        self.assertFalse(self.mod.is_english(text))

    def test_english_requirement_passes(self):
        text = (
            "Please deploy Penpot with Docker Compose into the /data/Penpot "
            "directory on the test server, then verify the health check."
        )
        self.assertTrue(self.mod.is_english(text))

    def test_short_english_fails(self):
        self.assertFalse(self.mod.is_english("Deploy it."))

    def test_path_tokens_do_not_count(self):
        text = "/Users/csb/Desktop/museloop-tasks/T-deploy3.md"
        self.assertFalse(self.mod.is_english(text))

    def test_english_must_outnumber_chinese(self):
        text = (
            "帮我把 Penpot 部署到 test server 上，然后检查一下 health check，"
            "最后确认服务已经正常起来"
        )
        self.assertFalse(self.mod.is_english(text))

    def test_technical_words_alone_are_not_english(self):
        text = "docker compose penpot penpot shuning data deploy"
        self.assertFalse(self.mod.is_english(text))


class WriteCommandTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_write_commands_detected(self):
        for command in (
            "rm -rf /tmp/foo",
            "git commit -m 'x'",
            "docker compose up -d",
            "mkdir -p /data/Penpot",
            "echo hi > /tmp/out.txt",
            "ssh user@host 'rm -rf /tmp/foo'",
            "npm run build",
        ):
            self.assertTrue(self.mod.is_write_command(command), command)

    def test_read_commands_not_detected(self):
        for command in (
            "ls -la /Users/csb",
            "cat /tmp/foo.log",
            "git status --short",
            "git diff --stat",
            "rg -n TODO /Users/csb/x",
            "docker ps",
            "docker compose ps",
            "kubectl get pods",
            "ssh user@host 'ls /tmp'",
        ):
            self.assertFalse(self.mod.is_write_command(command), command)

    def test_segments_split_on_pipe(self):
        self.assertEqual(
            self.mod.split_segments("ls -la | rm -rf /tmp"),
            ["ls -la", "rm -rf /tmp"],
        )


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
        self.assertNotIn("decision", out)

    def test_escape_hatch(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s3",
                "prompt": "/noskill 帮我继续干",
            }
        )
        self.assertEqual(out, {})

    def test_continuation_is_not_blocked(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s3b",
                "prompt": "继续",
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

    def test_edit_tool_denied_without_english(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s4b",
                "tool_name": "Edit",
                "tool_input": {"file_path": "/tmp/x.py"},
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

    def test_write_tool_allowed_after_english_prompt(self):
        env = dict(os.environ)
        env["PLUGIN_DATA"] = tempfile.mkdtemp()
        payload = {
            "hook_event_name": "UserPromptSubmit",
            "session_id": "s5",
            "prompt": "Please deploy Penpot into the /data/Penpot directory on the test server.",
        }
        subprocess.run(
            ["/usr/bin/python3", SCRIPT],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            env=env,
        )
        result = subprocess.run(
            ["/usr/bin/python3", SCRIPT],
            input=json.dumps(
                {
                    "hook_event_name": "PreToolUse",
                    "session_id": "s5",
                    "tool_name": "Bash",
                    "tool_input": {"command": "docker compose up -d"},
                },
                ensure_ascii=False,
            ),
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "")

    def test_session_start_injects_rule(self):
        out = self.run_hook({"hook_event_name": "SessionStart", "session_id": "s6"})
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("用英文", context)


if __name__ == "__main__":
    unittest.main(verbosity=2)
