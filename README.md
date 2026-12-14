# English Drill

与你的 Agent 对话强制用英语沟通需求，直到你认为你很强再卸载它。

给中文母语的工程师的强制训练插件。你脑子里那个具体、细的想法，说成英文之后，别人不用再追问。

不背单词，不上课，不出题，不做统计。就在你每天跟 AI 干活的真实对话里，把"英文怎么说"逼出来。

## 它怎么工作

| 环节 | 时机 | 行为 |
| --- | --- | --- |
| 教学 | 你发中文时 | 这一轮不干活，先给你 1–2 句母语者会怎么写的英文，再给一张"口语 → 精确术语"对照表，然后请你用英文重发 |
| 强制 | 你要动手时 | 这一轮还没用英文表达过，工具调用被拒，理由里附上对照 |
| 验收 | 你用英文重发后 | 正常干活，同时给你那句的地道英文升级版 |

判定标准只有一条：**动作和约束必须是英文**。

"部署"得是 deploy，"别影响其他服务"得是 don't disrupt any other running service。路径、端口、版本号本来就是英文，不算你的表达。背景说明可以留中文——真实工作里的英语本来就是中英混着说的。

例外：短推进词（"继续"）、粘贴的任务单、纯代码和日志——不教不拦。

逃生口：消息里写 `/noskill`，或者直接说"不用管我""别练了"，这一轮放行不教。

## 30 秒上手

1. 装插件（下面两行命令）。
2. 重启智能体，在 CLI 里敲 `/hooks`，选 Review hooks → Trust all。
3. 下一条需求用英文写。中文的会被拦下来给你英文版，照着重发就行。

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

手动安装只做合并，不覆盖你已有的 hook 配置，并且会装一条 `english-drill` 命令到 `~/.local/bin`（切换回答语言用它）。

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

## 不打扰自动化流程

编排器自动派活、验收的会话，插件不介入：机器投递的消息（`<ao-report-delivery …>` 这类）、worktree 和编排器目录下的会话，一律放过。

默认安静目录：`~/.ao`、`~/.codex/worktrees`、`/tmp`、`/private/tmp`；路径里带 orchestrator / worktree / .herdr 的也算。你自己的自动化在别处，加一条：

```bash
english-drill quiet /Users/csb/my-automation
english-drill status      # 看当前模式、语言、安静目录
```

## 免打扰模式（自动化工作用）

要一整段自动化流程跑到底、一步都别被问"要不要用英文重发"，把它关掉：

```bash
english-drill mode off    # 不教、不拦，这个 Agent 全自动干活
english-drill mode on     # 打开
english-drill status      # 看当前模式和回答语言
```

关着的时候想临时练一句，消息开头写 `/en`，那条照练。

## 回答用什么语言

默认中文——你读代码、日志、中文报错不耽误事。切换：

```bash
english-drill lang zh      # 中文正文 + 英文升级版（默认）
english-drill lang mixed   # 中文正文，术语和句子标英文
english-drill lang en      # 全英文
```

## 意块库

`skills/english-drill/references/意块库.md` 里是 200 多条按场景分组的现成说法，覆盖日常动作、排查诊断、调研评估、决策取舍、部署环境、代码提交、进度汇报、协作沟通、约束否定、提问澄清，每条标了类型：动作、约束、描述。

教学和拦截用的都是它，所以它长的是**你自己的用词**，不是通用教材英语。你用出库里没有的新说法时，模型会把它记进插件数据目录，下次直接生效。

## 目标上限（不吹牛）

30 天能到的是工作场景英语可用：能用英文提需求、写方案、做汇报、读技术文档。

到不了母语级和学术写作级。按常见学习时长估算，专业英语从 B2 到 C1 大致需要 600 到 1000 小时集中投入；每天 2 小时、30 天约 60 小时只覆盖其中一小段。所以这个插件只解决"不敢说、说不清"这件事，剩下的靠你自己练。

---

MIT © musey
