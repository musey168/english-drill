#!/usr/bin/env python3
"""检查 on 技能内置的术语表结构完整性。

术语条目必须齐全、索引必须覆盖每一条、每一条都要有规定的段落，
以及 english-drill 的 on 技能要挂上「术语：」这一块。
"""

import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(ROOT, "skills", "on")
TERMS = os.path.join(SKILL, "terms")
INDEX = os.path.join(SKILL, "glossary.zh.md")
EXPECTED = 72

REQUIRED = ["## 展开", "## 避坑", "## 用起来是什么样"]


def term_files():
    if not os.path.isdir(TERMS):
        return []
    return sorted(f for f in os.listdir(TERMS) if f.endswith(".md"))


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as handle:
        return handle.read()


class TestGlossaryStructure(unittest.TestCase):
    def test_term_count(self):
        self.assertEqual(len(term_files()), EXPECTED)

    def test_index_covers_every_term(self):
        index = read(INDEX)
        listed = set(re.findall(r"^- \*\*(.+?)\*\* —", index, re.M))
        on_disk = {f[:-3] for f in term_files()}
        self.assertEqual(on_disk - listed, set())
        self.assertEqual(len(listed), EXPECTED)

    def test_each_term_has_required_sections(self):
        for name in term_files():
            body = read(TERMS, name)
            for section in REQUIRED:
                self.assertIn(section, body, f"{name} 缺少 {section}")
            self.assertIn("**一句话**", body, f"{name} 缺少一句话定义")
            self.assertIn("> 拆解：", body, f"{name} 缺少拆解")

    def test_no_replacement_characters(self):
        for name in term_files():
            body = read(TERMS, name)
            self.assertNotIn("\ufffd", body, f"{name} 里有乱码")

    def test_skill_declares_all_sections(self):
        skill = read(SKILL, "SKILL.md")
        for section in ["一、打开练习", "二、练习进行中", "三、查术语"]:
            self.assertIn(section, skill)
        self.assertIn("术语：", skill)

    def test_ai_glossary_skill_is_gone(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "skills", "ai-glossary")))

    def test_on_skill_hooks_in_the_term_block(self):
        on_skill = read(ROOT, "skills", "on", "SKILL.md")
        self.assertIn("术语：", on_skill)
        self.assertIn("skills/on/terms", on_skill)

    def test_plugin_manifest_version(self):
        manifest = json.loads(read(ROOT, ".codex-plugin", "plugin.json"))
        self.assertTrue(manifest["version"].startswith("0.4"))
        self.assertTrue(os.path.isdir(SKILL))


if __name__ == "__main__":
    unittest.main()
