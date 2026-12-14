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

    def test_action_request_is_detected(self):
        text = "帮我把 penpot 部署到 /data/Penpot 目录，并且不要影响其他服务"
        self.assertEqual(self.mod.classify_intent(text), "soft")

    def test_continuation_is_off(self):
        self.assertEqual(self.mod.classify_intent("继续"), "off")

    def test_pasted_task_is_off(self):
        text = "读 /Users/csb/Desktop/museloop-tasks/T-deploy3.md 并严格按里面的要求执行"
        self.assertEqual(self.mod.classify_intent(text), "off")

    def test_explicit_drill_is_strong(self):
        self.assertEqual(self.mod.classify_intent("来练一下英语"), "strong")

    def test_question_is_soft(self):
        self.assertEqual(
            self.mod.classify_intent("这个方案和另一个方案有什么区别，哪个更好？"), "soft"
        )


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


class DraftTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_known_chunks_become_english(self):
        skeleton, missing = self.mod.build_draft("帮我把 penpot 部署到 /data/Penpot 目录")
        self.assertIn("Help me", skeleton)
        self.assertIn("Deploy it to", skeleton)
        self.assertIn("/data/Penpot", skeleton)
        self.assertIn("directory", skeleton)

    def test_unknown_chinese_is_reported(self):
        skeleton, missing = self.mod.build_draft("帮我把这个不存在的动作做一下")
        self.assertTrue(missing)
        self.assertTrue(skeleton)

    def test_punctuation_is_english(self):
        skeleton, _ = self.mod.build_draft("帮我看一下这个目录，然后告诉我结果")
        self.assertNotIn("，", skeleton)

    def test_draft_text_has_both_parts(self):
        text = self.mod.draft_text("帮我把 penpot 部署到 /data/Penpot 目录")
        self.assertIn("英文骨架", text)
        self.assertIn("没覆盖", text)


class HookEndToEndTest(unittest.TestCase):
    def run_hook(self, payload, data_dir=None):
        env = dict(os.environ)
        env["PLUGIN_DATA"] = data_dir or tempfile.mkdtemp()
        result = subprocess.run(
            ["/usr/bin/python3", SCRIPT],
            input=json.dumps(payload, ensure_ascii=False),
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout) if result.stdout.strip() else {}

    def test_chinese_requirement_gets_english_rewrite(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s1",
                "prompt": "帮我把 penpot 部署到 /data/Penpot 目录，并且不要影响其他服务",
            }
        )
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("不要执行任何操作", context)
        self.assertIn("英文骨架", context)
        self.assertNotIn("decision", out)

    def test_english_requirement_passes_with_context(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s2",
                "prompt": "Please deploy Penpot into the /data/Penpot directory on the test server.",
            }
        )
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("地道英文升级版", context)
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

    def test_continuation_is_not_intervened(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s3b",
                "prompt": "继续",
            }
        )
        self.assertEqual(out, {})

    def test_tool_denied_without_english(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s4",
                "tool_name": "Bash",
                "tool_input": {"command": "ls -la"},
            }
        )
        self.assertEqual(
            out.get("hookSpecificOutput", {}).get("permissionDecision"), "deny"
        )

    def test_tool_allowed_after_english_prompt(self):
        data_dir = tempfile.mkdtemp()
        self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s5",
                "prompt": "Please deploy Penpot into the /data/Penpot directory on the test server.",
            },
            data_dir=data_dir,
        )
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s5",
                "tool_name": "Bash",
                "tool_input": {"command": "docker compose up -d"},
            },
            data_dir=data_dir,
        )
        self.assertEqual(out, {})

    def test_denied_tool_reason_contains_draft(self):
        data_dir = tempfile.mkdtemp()
        self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s6",
                "prompt": "帮我把 penpot 部署到 /data/Penpot 目录",
            },
            data_dir=data_dir,
        )
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s6",
                "tool_name": "apply_patch",
                "tool_input": {"command": "apply patch"},
            },
            data_dir=data_dir,
        )
        reason = out.get("hookSpecificOutput", {}).get("permissionDecisionReason", "")
        self.assertIn("Deploy it to", reason)

    def test_update_plan_is_allowed(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s7",
                "tool_name": "update_plan",
                "tool_input": {},
            }
        )
        self.assertEqual(out, {})

    def test_session_start_injects_rule(self):
        out = self.run_hook({"hook_event_name": "SessionStart", "session_id": "s8"})
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("英文", context)


if __name__ == "__main__":
    unittest.main(verbosity=2)
