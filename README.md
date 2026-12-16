# English Drill

不背单词，不上课，不出题，不做统计。就在你每天跟 AI 干活的真实对话里，把"英文怎么说"逼出来。

顺带把 AI 编程领域的术语一起学了。

## 它怎么工作

开关在你手上。在你想练的会话里发技能命令（Codex 里敲 `$` 就能选）：

```
$english-drill:on
```

这个会话从此进入练习。往后的规矩只有三条：

| 你发的 | Agent 做的 |
| --- | --- |
| 一条中文需求 | 这一轮不干活，分四块：一句你直接能发给 Agent 的美式英文的固定 5 行拆解表（`\| 你的说法 \| 美式说法（中文意思） \|`，右列拼起来就是那句英文）→ 那句英文 → 中文标准翻译 → 用你第一人称口吻重写的"我的目标是什么、我在解决什么问题"。最后一句是"请用英文重发一遍，我开始帮你…"（写明要替你做什么） |
| 你要动手但还没用英文表达 | 工具调用被拦一次，理由告诉你先给英文版 |
| 你用英文重发了 | 正常干活，把事做完，不再有别的教学输出 |

只教美式英语（American English）：拼写用 color / organize / center / analyze（不加 u），垃圾文件说 junk files 或 trash，硬盘说 disk，清空间说 clean up / free up space。

给你的那句英文一定是**你自己发给 Agent 的话**，不是 Agent 的动作，不会出现 "Let me check…" 这种口气。

那句英文控制在 15 个词以内，装不下就拆成两个短句，方便你记住和复述。

那句英文只表达你说过的意思，不替你加新要求；对照表每行左右对得上，不会出现你没说过的内容。

不练了，在同一个会话里发：

```
$english-drill:off
```

不想用技能命令，直接打纯文本也一样认：

```
english-drill on
english-drill off
```

开关是**按会话**记的：这个会话开着，别处照旧；换了个新会话默认是关的，要练再开一次。插件装上之后默认什么都不做，不装也不影响任何会话。

## 顺便学 AI 编程术语

插件带一个 `ai-glossary` 技能：**72 条 AI 编程术语的中英对照**，上游是 Matt Pocock 的
[mattpocock/dictionary-of-ai-coding](https://github.com/mattpocock/dictionary-of-ai-coding)。

开着练习的时候，每轮的四块之后会多跟一块「术语：」，最多 3 条，每条含**拆解**（词根怎么拼）、
**定义**、**避坑**——学的是「怎么用」，不是背单词。

也可以单独问：

```
compaction 到底干嘛的
这段英文里的 AI 术语是什么意思
```

回答会给出英文词 + 中文、词根拆解、机制展开、避坑，以及上游 Usage 里的真人对话中英对照。

术语表结构：

| 文件 | 内容 |
| --- | --- |
| `skills/ai-glossary/glossary.zh.md` | 索引：72 条，每条一行 + 高频句型表 |
| `skills/ai-glossary/terms/<文件名>.md` | 单条详解（文件名和上游一致） |
| `skills/ai-glossary/scripts/fetch.sh` | 按需拉上游英文原文到 `.cache/` |

英文原文不随插件分发（上游仓库没有明确的 LICENSE 文件），要读原文自己拉：

```bash
bash skills/ai-glossary/scripts/fetch.sh
```

## 30 秒上手

1. 装插件（下面两行命令）。
2. 重启智能体，在 CLI 里敲 `/hooks`，选 Review hooks → Trust all。
3. 在你想练的那个会话里发 `$english-drill:on`。
4. 下一条需求照常用中文打，它会拦下来给你英文版，照着重发就行。

## 安装

```bash
codex plugin marketplace add https://github.com/musey168/english-drill.git
codex plugin add english-drill@english-drill
```

插件按 Codex 官方结构组织：清单在 `.codex-plugin/plugin.json`，技能在 `skills/<名字>/SKILL.md`，钩子在 `hooks/hooks.json`。钩子命令里的 `${PLUGIN_ROOT}` / `${CLAUDE_PLUGIN_ROOT}` 两个环境变量都兼容，Claude Code 用同一份配置。

### 更新

```bash
codex plugin marketplace upgrade english-drill
codex plugin remove english-drill@english-drill
codex plugin add english-drill@english-drill
```

更新后钩子内容变了，Codex 会提示钩子需要审核，选 Trust all 再继续。

### 卸载

```bash
codex plugin remove english-drill@english-drill
codex plugin marketplace remove english-drill
```

---

MIT © musey
