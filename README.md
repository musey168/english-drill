# English Drill

与你的 Agent 对话强制用英语沟通需求，直到你认为你很强再卸载它。

给中文母语的工程师。你脑子里那个具体、细的想法，说成英文之后，别人不用再追问。

不背单词，不上课，不出题，不做统计。就在你每天跟 AI 干活的真实对话里，把"英文怎么说"逼出来。

## 它怎么工作

开关在你手上，就一个命令。在你想练的会话里发：

```
english-drill on
```

这个会话从此进入练习。往后的规矩只有三条：

| 你发的 | Agent 做的 |
| --- | --- |
| 一条中文需求 | 这一轮不干活，先给你 1–2 句母语者会怎么写的完整英文，再给一张"口语 → 精确术语"对照表，然后请你用英文重发 |
| 你要动手但还没用英文表达 | 工具调用被拦一次，理由告诉你先给英文版 |
| 你用英文重发了 | 正常干活，同时给你那句的地道英文升级版 |

不练了，在同一个会话里发：

```
english-drill off
```

开关是**按会话**记的：这个会话开着，别处照旧；换了个新会话默认是关的，要练再发一次 `english-drill on`。插件装上之后默认什么都不做，不装也不影响任何会话。

## 它不猜

这个插件不猜你是谁、在哪干活、想干什么。它只认两件事：

- **这个会话开没开**（你说的 `english-drill on`）；
- **你这条消息里有没有中文字符**。

所以它不会去看你从哪个目录启动、在不在什么自动化流水线里、你这句话像不像粘贴的任务书。粘贴的任务书、代码、日志直接照做——这是模型自己判断的，插件里没有一行识别粘贴的规则。

也不要全局开关、没有安静目录名单、没有词表。开关只有你手上这一个。

## 30 秒上手

1. 装插件（下面两行命令）。
2. 重启智能体，在 CLI 里敲 `/hooks`，选 Review hooks → Trust all。
3. 在你想练的那个会话里发 `english-drill on`。
4. 下一条需求照常用中文打，它会拦下来给你英文版，照着重发就行。

## 安装

```bash
codex plugin marketplace add https://github.com/musey168/english-drill.git
codex plugin add english-drill@english-drill
```

Claude Code 和别的智能体用同一个 hook 配置：仓库里的 `hooks/hooks.json` 就是标准插件 hook 结构，命令里的 `${PLUGIN_ROOT}` / `${CLAUDE_PLUGIN_ROOT}` 两个环境变量都兼容。

### 更新

```bash
codex plugin marketplace upgrade english-drill
codex plugin remove english-drill@english-drill
codex plugin add english-drill@english-drill
```

### 卸载

```bash
codex plugin remove english-drill@english-drill
codex plugin marketplace remove english-drill
```

插件的数据目录留着也无妨（里面只有每个会话的开关状态），想彻底删就一并删掉 `~/.codex/plugins/data/english-drill-english-drill`。

## 目标上限（不吹牛）

30 天能到的是工作场景英语可用：能用英文提需求、写方案、做汇报、读技术文档。

到不了母语级和学术写作级。按常见学习时长估算，专业英语从 B2 到 C1 大致需要 600 到 1000 小时集中投入；每天 2 小时、30 天约 60 小时只覆盖其中一小段。所以这个插件只解决"不敢说、说不清"这件事，剩下的靠你自己练。

---

MIT © musey
