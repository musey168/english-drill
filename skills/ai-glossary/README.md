# AI 编程术语表（ai-glossary）

72 条 AI 编程术语的中文解读。**上游是英文原文**，作者 Matt Pocock，仓库
[mattpocock/dictionary-of-ai-coding](https://github.com/mattpocock/dictionary-of-ai-coding)。
本目录是**中文解读**，不是原文翻译；英文原文不随本仓库分发，需要时自己拉：

```bash
bash scripts/fetch.sh   # 拉到 .cache/dictionary/（72 条）
```

## 结构

| 路径 | 内容 |
| --- | --- |
| `SKILL.md` | 技能说明：两种用法（与 english-drill 联动 / 直接查词） |
| `glossary.zh.md` | 索引：72 条，每条一行（英文词 — 中文：一句话）+ 高频句型表 |
| `terms/<文件名>.md` | 单条详解：拆解 / 展开 / 避坑 / 真人对话中英对照 / 速查表 |
| `scripts/fetch.sh` | 按需拉上游英文原文到 `.cache/`（幂等） |

`terms/` 里的文件名和上游 `.cache/dictionary/` 完全一致，所以查词条不用做映射。

## 用法

- 单独用：直接问「compaction 到底干嘛的」。
- 配合 `$english-drill:on`：练英文的同时，每轮多给一块「术语：」，顺带学 1~3 个词。

规则细节见 `SKILL.md`。
