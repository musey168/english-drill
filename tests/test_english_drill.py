#!/usr/bin/env python3
"""喂真实 hook payload，看输出对不对。"""

import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest


SCRIPT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "scripts",
    "english_drill.py",
)


def load_module(data_dir):
    os.environ["PLUGIN_DATA"] = data_dir
    spec = importlib.util.spec_from_file_location("english_drill", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DrillTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.module = load_module(self.tmp.name)

    def payload(self, event, **extra):
        base = {"hook_event_name": event, "session_id": "s1"}
        base.update(extra)
        return base

    def prompt(self, text, session_id="s1"):
        state = self.module.load_state()
        with contextlib.redirect_stdout(io.StringIO()):
            self.module.handle_prompt(
                self.payload("UserPromptSubmit", prompt=text, session_id=session_id),
                state,
            )

    def pre_tool(self, session_id="s1"):
        state = self.module.load_state()
        with contextlib.redirect_stdout(io.StringIO()):
            self.module.handle_pre_tool(
                self.payload("PreToolUse", tool_name="shell", session_id=session_id),
                state,
            )

    def state_of(self, session_id="s1"):
        return self.module.load_state()["sessions"].get(session_id, {})

    # ---------------------------------------------------------- 默认不练

    def test_default_off_ignores_chinese(self):
        self.prompt("帮我把 dev 分支合到 main")
        self.assertEqual(self.state_of(), {})

    def test_default_off_ignores_english(self):
        self.prompt("Please merge dev into main.")
        self.assertEqual(self.state_of(), {})

    # ---------------------------------------------------------- 开关

    def test_on_turn_confirms_and_records(self):
        self.prompt("english-drill on")
        self.assertTrue(self.state_of().get("learn"))

    def test_on_is_case_insensitive_and_tolerates_space(self):
        self.prompt("  English-Drill   ON  ")
        self.assertTrue(self.state_of().get("learn"))

    def test_off_turn_closes(self):
        self.prompt("english-drill on")
        self.prompt("english-drill off")
        self.assertFalse(self.state_of().get("learn"))

    def test_switch_only_matches_whole_message(self):
        self.prompt("顺手 english-drill on 一下")
        self.assertEqual(self.state_of(), {})

    def test_switch_ignores_mention_inside_sentence(self):
        self.prompt("刚才 english-drill on 那个命令怎么用")
        self.assertEqual(self.state_of(), {})

    # ---------------------------------------------------------- 斜杠命令

    def test_slash_command_form_opens(self):
        self.prompt("/english-drill:on")
        self.assertTrue(self.state_of().get("learn"))

    def test_command_name_with_colon_opens(self):
        self.prompt("english-drill:on")
        self.assertTrue(self.state_of().get("learn"))

    def test_slash_command_form_closes(self):
        self.prompt("/english-drill:on")
        self.prompt("/english-drill:off")
        self.assertFalse(self.state_of().get("learn"))

    def test_expanded_command_body_with_frontmatter_opens(self):
        body = (
            "---\n"
            "description: 打开英语表达练习，只影响当前会话\n"
            "argument-hint: \"\"\n"
            "---\n"
            "\n"
            "english-drill on\n"
            "\n"
            "（这是英语表达教练插件的开关指令。）\n"
        )
        self.prompt(body)
        self.assertTrue(self.state_of().get("learn"))

    def test_expanded_command_body_without_frontmatter_opens(self):
        self.prompt("english-drill on\n\n（这是英语表达教练插件的开关指令。）")
        self.assertTrue(self.state_of().get("learn"))

    def test_skill_mention_opens(self):
        self.prompt("$english-drill:on")
        self.assertTrue(self.state_of().get("learn"))

    def test_skill_mention_closes(self):
        self.prompt("$english-drill:on")
        self.prompt("$english-drill:off")
        self.assertFalse(self.state_of().get("learn"))

    def test_skill_name_form_opens(self):
        self.prompt("english-drill-on")
        self.assertTrue(self.state_of().get("learn"))

    def test_shipped_skill_files_are_valid_switches(self):
        skills = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "skills"
        )
        for name, expected in (("on", True), ("off", False)):
            with open(os.path.join(skills, name, "SKILL.md")) as handle:
                body = handle.read()
            self.prompt("english-drill on")
            self.prompt(body)
            self.assertEqual(bool(self.state_of().get("learn")), expected, name)


    # ---------------------------------------------------------- 练习中

    def test_teach_context_ends_with_new_closing_line(self):
        context = self.module.teach_context()
        self.assertIn("请用英文重发一遍，我开始帮你", context)

    def test_teach_context_is_american_english(self):
        context = self.module.teach_context()
        self.assertIn("美式英语", context)
        self.assertIn("American English", context)

    def test_teach_context_puts_table_before_sentences(self):
        context = self.module.teach_context()
        self.assertLess(context.index("对照表"), context.index("第二块，英语"))

    def test_teach_context_requires_block_separated_english(self):
        context = self.module.teach_context()
        self.assertIn("只给这一句", context)
        self.assertIn("不要给备选", context)
        self.assertIn("不要用“Or a bit more specific:”", context)
        self.assertIn("句前加 >", context)

    def test_teach_context_has_four_blocks_in_order(self):
        context = self.module.teach_context()
        self.assertIn("对照表 → 英语 → 中文标准翻译 → 中文清晰化我的需求", context)
        self.assertLess(context.index("对照表 → 英语"), context.index("第三块，中文标准翻译"))
        self.assertLess(context.index("第三块，中文标准翻译"), context.index("第四块，中文清晰化我的需求"))

    def test_teach_context_fixes_table_header(self):
        context = self.module.teach_context()
        self.assertIn("| 你的说法 | 美式说法（中文意思） |", context)

    def test_teach_context_fixes_table_row_count(self):
        context = self.module.teach_context()
        self.assertIn("固定 5 行", context)
        self.assertIn("不要输出超过 5 行或少于 5 行", context)

    def test_teach_context_table_dissects_correct_sentence(self):
        context = self.module.teach_context()
        self.assertIn("第二块那句正确英文的拆解", context)
        self.assertIn("拼起来就是那句英文本身", context)
        self.assertIn("check my computer（检查我的电脑）", context)

    def test_teach_context_forbids_unspoken_content(self):
        context = self.module.teach_context()
        self.assertIn("不许替他加新的要求", context)
        self.assertIn("他没说过的意思不许出现在右列", context)
        self.assertIn("不要单独成行", context)

    def test_teach_context_requires_all_four_block_titles(self):
        context = self.module.teach_context()
        self.assertIn("一个都不能省", context)
        self.assertIn("第一块标题写“对照表”", context)
        self.assertIn("第二块标题写“英语：”", context)
        self.assertIn("第三块标题写“中文标准翻译：”", context)
        self.assertIn("第四块标题写“中文清晰化需求：”", context)

    def test_teach_context_forbids_misaligned_table_rows(self):
        context = self.module.teach_context()
        self.assertIn("“有哪些”只能对 which", context)
        self.assertIn("塞进任何一行都算违规", context)
        self.assertIn("Which Codex sessions are running on my computer right now?", context)

    def test_teach_context_clarify_block_uses_first_person(self):
        context = self.module.teach_context()
        self.assertIn("用用户的第一人称口吻", context)
        self.assertIn("我想要…", context)

    def test_teach_context_has_literal_translation_block(self):
        context = self.module.teach_context()
        self.assertIn("第三块，中文标准翻译", context)
        self.assertIn("逐字翻成中文", context)

    def test_teach_context_keeps_english_short(self):
        context = self.module.teach_context()
        self.assertIn("15 个词以内", context)
        self.assertIn("拆成两个短句", context)

    def test_teach_context_forbids_agent_voice_english(self):
        context = self.module.teach_context()
        self.assertIn("用户自己发给 Agent 的话", context)
        self.assertIn("不要“Let me check", context)

    def test_teach_context_asks_to_clarify_in_chinese(self):
        context = self.module.teach_context()
        self.assertIn("中文清晰化我的需求", context)
        self.assertIn("补上他缺的那批词", context)

    def test_no_upgrade_version_anywhere(self):
        context = self.module.teach_context()
        self.assertNotIn("升级版", context)
        self.assertNotIn("升级版", self.module.english_turn_context())

    def test_english_turn_context_has_no_teaching(self):
        context = self.module.english_turn_context()
        self.assertIn("正常干活", context)
        self.assertNotIn("对照表", context)

    def test_chinese_message_needs_english(self):
        self.prompt("english-drill on")
        self.prompt("帮我把 dev 分支合到 main，不要影响其他服务")
        entry = self.state_of()
        self.assertTrue(entry.get("learn"))
        self.assertTrue(entry.get("need"))

    def test_english_message_clears_need(self):
        self.prompt("english-drill on")
        self.prompt("帮我把 dev 分支合到 main")
        self.prompt("Please merge dev into main without disrupting other services.")
        entry = self.state_of()
        self.assertFalse(entry.get("need"))
        self.assertTrue(entry.get("learn"))

    def test_prompt_text_is_not_stored(self):
        self.prompt("english-drill on")
        self.prompt("我的服务器密码是 hunter2")
        with open(os.path.join(self.tmp.name, "state.json")) as handle:
            raw = handle.read()
        self.assertNotIn("hunter2", raw)

    # ---------------------------------------------------------- 会话隔离

    def test_sessions_are_independent(self):
        self.prompt("english-drill on", session_id="a")
        self.prompt("帮我看下这个 bug", session_id="b")
        self.assertTrue(self.state_of("a").get("learn"))
        self.assertEqual(self.state_of("b"), {})

    # ---------------------------------------------------------- 拦动手

    def test_tool_blocked_once_per_turn(self):
        self.prompt("english-drill on")
        self.prompt("帮我把 dev 分支合到 main")
        self.pre_tool()
        self.assertTrue(self.state_of().get("blocked"))

    def test_tool_allowed_after_first_block(self):
        self.prompt("english-drill on")
        self.prompt("帮我把 dev 分支合到 main")
        self.pre_tool()
        self.pre_tool()
        self.assertTrue(self.state_of().get("blocked"))

    def test_tool_not_blocked_in_english_turn(self):
        self.prompt("english-drill on")
        self.prompt("Please merge dev into main.")
        self.pre_tool()
        self.assertFalse(self.state_of().get("blocked"))

    def test_tool_not_blocked_when_off(self):
        self.prompt("帮我把 dev 分支合到 main")
        self.pre_tool()
        self.assertFalse(self.state_of().get("blocked"))


if __name__ == "__main__":
    unittest.main()
