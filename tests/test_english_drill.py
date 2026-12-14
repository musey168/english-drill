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


class EnglishRuleTest(unittest.TestCase):
    """判定标准：动作和约束必须是英文，背景描述可以留中文。"""

    def setUp(self):
        self.mod = load_module()

    def test_pure_english_is_english(self):
        self.assertTrue(
            self.mod.is_english("Deploy Penpot to /data/Penpot and don't disrupt other services")
        )

    def test_chinese_action_is_not_english(self):
        self.assertFalse(self.mod.is_english("帮我把 penpot 部署到 /data/Penpot 目录"))

    def test_chinese_constraint_is_not_english(self):
        self.assertFalse(
            self.mod.is_english("Deploy it, and 不要影响其他服务 while it runs")
        )

    def test_english_action_with_chinese_background_passes(self):
        self.assertTrue(
            self.mod.is_english("帮我 deploy penpot 到 /data/Penpot 目录, don't disrupt other services")
        )

    def test_path_tokens_are_not_english(self):
        self.assertFalse(self.mod.is_english("/Users/csb/Desktop/tasks/T-deploy3.md"))

    def test_missing_chunks_are_reported(self):
        text = "帮我把 penpot 部署到 /data/Penpot 目录，并且不要影响其他服务"
        missing = [
            chunk["zh"]
            for chunk in self.mod.matched_chunks(text)
            if chunk["kind"] in ("动作", "约束")
            and not self.mod.chunk_in_english(chunk, self.mod.en_words(text))
        ]
        self.assertIn("部署到", missing)
        self.assertIn("不要影响其他服务", missing)


class ExceptionTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_short_continue_is_exception(self):
        self.assertTrue(self.mod.is_exception("继续"))

    def test_pasted_task_is_exception(self):
        text = "读 /Users/csb/Desktop/tasks/T-deploy3.md 并严格按里面的要求执行"
        self.assertTrue(self.mod.is_exception(text))

    def test_code_only_is_exception(self):
        self.assertTrue(self.mod.is_exception("```bash\nls -la\n```"))

    def test_real_request_is_not_exception(self):
        self.assertFalse(self.mod.is_exception("帮我把 penpot 部署到 /data/Penpot 目录"))


class ChunkTest(unittest.TestCase):
    def setUp(self):
        self.mod = load_module()

    def test_library_is_typed(self):
        chunks = self.mod.load_chunks()
        self.assertGreater(len(chunks), 150)
        kinds = {chunk["kind"] for chunk in chunks}
        self.assertTrue({"动作", "约束", "描述"} <= kinds)

    def test_draft_skips_connectors(self):
        lines = self.mod.draft_lines("帮我把 penpot 部署到 /data/Penpot 目录，并且不要影响其他服务")
        self.assertTrue(any("Deploy it to" in line for line in lines))
        self.assertFalse(any(line.startswith("- 并且") for line in lines))

    def test_constraint_is_flagged(self):
        lines = self.mod.draft_lines("不要影响其他服务")
        self.assertTrue(any("约束" in line for line in lines))


class HookRunner:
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


class HookEndToEndTest(HookRunner, unittest.TestCase):
    def test_chinese_request_gets_teaching_context(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s1",
                "prompt": "帮我把 penpot 部署到 /data/Penpot 目录，并且不要影响其他服务",
            }
        )
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("不要执行任何操作", context)
        self.assertIn("Deploy it to", context)
        self.assertNotIn("decision", out)

    def test_english_request_gets_upgrade_context(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s2",
                "prompt": "Please deploy Penpot into the /data/Penpot directory on the test server.",
            }
        )
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("地道英文升级版", context)

    def test_escape_hatch(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s3",
                "prompt": "/noskill 帮我继续干",
            }
        )
        self.assertEqual(out, {})

    def test_give_up_phrases_are_escapes(self):
        for phrase in (
            "不用，你老老实实继续做你的项目，你不用管我，我在弄其他的配置",
            "不用了，直接改代码吧",
            "别练了",
            "中文就行",
        ):
            out = self.run_hook(
                {
                    "hook_event_name": "UserPromptSubmit",
                    "session_id": "s3c",
                    "prompt": phrase,
                }
            )
            self.assertEqual(out, {}, phrase)

    def test_escape_opens_the_tool_gate(self):
        data_dir = tempfile.mkdtemp()
        self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s3d",
                "prompt": "不用管我，你继续做你的项目",
            },
            data_dir=data_dir,
        )
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s3d",
                "tool_name": "Bash",
                "tool_input": {"command": "ls"},
            },
            data_dir=data_dir,
        )
        self.assertEqual(out, {})

    def test_short_continuation_is_not_intervened(self):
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
                "tool_input": {},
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


class QuietModeTest(HookRunner, unittest.TestCase):
    """免打扰模式：整个 Agent 自动跑，不教不拦。"""

    def setUp(self):
        self.data_dir = tempfile.mkdtemp()
        env = dict(os.environ)
        env["PLUGIN_DATA"] = self.data_dir
        result = subprocess.run(
            ["/usr/bin/python3", SCRIPT, "mode", "off"],
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_chinese_request_is_not_intervened(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "q1",
                "prompt": "帮我把 penpot 部署到 /data/Penpot 目录",
            },
            data_dir=self.data_dir,
        )
        self.assertEqual(out, {})

    def test_tools_are_allowed(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "q1",
                "tool_name": "Bash",
                "tool_input": {"command": "ls"},
            },
            data_dir=self.data_dir,
        )
        self.assertEqual(out, {})

    def test_session_start_is_silent(self):
        out = self.run_hook(
            {"hook_event_name": "SessionStart", "session_id": "q1"},
            data_dir=self.data_dir,
        )
        self.assertEqual(out, {})

    def test_slash_en_still_drills(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "q2",
                "prompt": "/en 帮我把 penpot 部署到 /data/Penpot 目录",
            },
            data_dir=self.data_dir,
        )
        context = out.get("hookSpecificOutput", {}).get("additionalContext", "")
        self.assertIn("不要执行任何操作", context)


class OrchestratorTest(HookRunner, unittest.TestCase):
    """编排器自动派活、验收的会话不能被英语教练打扰。"""

    def test_machine_injected_message_is_skipped(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "o1",
                "prompt": "<ao-report-delivery id=\"report-batch:rpt_1\"> Reports since your previous turn: [done] 合并收口",
            }
        )
        self.assertEqual(out, {})

    def test_orchestrator_workdir_is_not_intervened(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "o2",
                "cwd": "/Users/csb/.ao/data/worktrees/museloop/museloop-79",
                "prompt": "继续处理任务 4-7，前端收敛，做完报进度",
            }
        )
        self.assertEqual(out, {})

    def test_tools_are_allowed_in_orchestrator(self):
        out = self.run_hook(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "o2",
                "cwd": "/Users/csb/.ao/data/worktrees/museloop/museloop-79",
                "tool_name": "Bash",
                "tool_input": {"command": "git status"},
            }
        )
        self.assertEqual(out, {})

    def test_normal_workdir_is_still_taught(self):
        out = self.run_hook(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "o3",
                "cwd": "/Users/csb/Desktop/english-drill",
                "prompt": "帮我把 penpot 部署到 /data/Penpot 目录",
            }
        )
        self.assertIn("hookSpecificOutput", out)


class LanguageConfigTest(unittest.TestCase):
    def test_language_switch(self):
        data_dir = tempfile.mkdtemp()
        env = dict(os.environ)
        env["PLUGIN_DATA"] = data_dir
        for language in ("en", "mixed", "zh"):
            result = subprocess.run(
                ["/usr/bin/python3", SCRIPT, "lang", language],
                capture_output=True,
                text=True,
                env=env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        with open(os.path.join(data_dir, "config.json")) as handle:
            config = json.load(handle)
        self.assertEqual(config["lang"], "zh")

    def test_invalid_language_is_rejected(self):
        env = dict(os.environ)
        env["PLUGIN_DATA"] = tempfile.mkdtemp()
        result = subprocess.run(
            ["/usr/bin/python3", SCRIPT, "lang", "klingon"],
            capture_output=True,
            text=True,
            env=env,
        )
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
