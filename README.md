# English Drill

与你的 Agent 对话强制用英语沟通需求，直到你认为你很强再卸载它。

给中文母语的工程师的强制训练插件。你脑子里那个具体、细的想法，说成英文之后，别人不用再追问。

不背单词，不上课，不出题，不做统计。就在你每天跟 AI 干活的真实对话里，逼你把需求用英文说清楚。

## 它做了什么

| 环节 | 时机 | 行为 |
| --- | --- | --- |
| 改写闸 | 你提交中文需求时 | 这一轮不执行任何操作，只给你一版英文改写：这句话用英文该怎么输入 |
| 工具闸 | 你要动手之前 | 本轮还没用英文表达过，工具调用被拒，理由里附上英文骨架 |
| 英文轮 | 你用英文重发后 | 正常干活，同时给你这句话的地道英文升级版 |

标准只有一档，就是最高那档：英文词数不能少于中文字数，回答也跟着走英文。

改写闸给的英文，来自你自己那套高频说法（意块库），不是临时编的生词。

不达标的出口只有一个：在消息里写 `/noskill` 放行。

## 30 秒上手

1. 装插件（下面两行命令）。
2. 重启智能体，在 CLI 里敲 `/hooks`，选 Review hooks → Trust all。
3. 下一条需求用英文写。中文的会被拦下来，换成英文才放行。

## 安装

### Codex

```bash
codex plugin marketplace add https://github.com/musey168/english-drill.git
codex plugin add english-drill@english-drill
```

### Claude Code

```bash
git clone https://github.com/musey168/english-drill.git
cd english-drill
./install.sh claude
```

### 其他智能体（手动装）

```bash
./install.sh codex    # 装到 ~/.codex，合并 ~/.codex/hooks.json
./install.sh claude   # 装到 ~/.claude，合并 ~/.claude/settings.json
./install.sh all      # 两个都装
```

手动安装只做合并，不覆盖你已有的 hook 配置。

### 更新

```bash
codex plugin marketplace upgrade english-drill
codex plugin remove english-drill@english-drill
codex plugin add english-drill@english-drill
```

手动安装的更新：`git pull` 之后重跑 `./install.sh`。

### 卸载

```bash
codex plugin remove english-drill@english-drill
codex plugin marketplace remove english-drill
```

## 意块库

`skills/english-drill/references/意块库.md` 里是 130 多条按场景分组的现成说法，覆盖日常动作、排查诊断、调研评估、决策取舍、部署环境、代码提交、进度汇报、协作沟通、约束否定、提问澄清。

插件就是拿它把中文拼成英文骨架，你再照着自己顺一遍。

## 目标上限（不吹牛）

30 天能到的是工作场景英语可用：能用英文提需求、写方案、做汇报、读技术文档。

到不了母语级和学术写作级。按常见学习时长估算，专业英语从 B2 到 C1 大致需要 600 到 1000 小时集中投入；每天 2 小时、30 天约 60 小时只覆盖其中一小段。所以这个插件只解决"不敢说、说不清"这件事，剩下的靠你自己练。

---

MIT © musey
