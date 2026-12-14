# English Drill

给中文母语的工程师用的英语训练插件：逼你在干活的时候用英文把需求说清楚。

不是背单词，不是上语法课。目标很具体——你脑子里那个具体、细的想法，说成英文之后，别人不用再追问。

智能体无关：核心是 hook + skill 的标准能力，Codex、Claude Code 都能装，Cursor 之类能读 skill 的也能用。

## 它做了什么

三道闸门，全部走智能体的 hook 能力：

| 闸门 | 时机 | 行为 |
| --- | --- | --- |
| 准入闸 | 你提交消息时 | 需求类消息里没有英文成分，整条消息被拦下，要求你用英文重说一遍 |
| 工具闸 | 准备改文件、跑部署、提交之前 | 本轮还没用英文表达过，写操作被拒，先说清楚再动手 |
| 记录 | 每轮结束 | 写进当天日志，作为训练证据 |

强度按日期自动升级，四周四个档：

| 天数 | 强度 | 要求 |
| --- | --- | --- |
| D1–D7 | L1 | 至少 6 个英文词，中文可保留 |
| D8–D14 | L2 | 至少 10 个英文词，动作、对象、约束齐全 |
| D15–D21 | L3 | 英文词数至少是中文的两倍，回答主体转英文 |
| D22–D30 | L4 | 全英文表达需求，回答全英文 |

紧急情况可以在消息里写 `/noskill` 放行，会记进当日日志（破戒率是验收指标之一）。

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

Claude Code 的插件目录约定（`.claude-plugin/plugin.json` + `hooks/hooks.json` + `skills/`）与本仓库一致，也可以作为 marketplace 源接入。

### 手动安装（任意智能体）

```bash
./install.sh codex    # 装到 ~/.codex，合并 ~/.codex/hooks.json
./install.sh claude   # 装到 ~/.claude，合并 ~/.claude/settings.json
./install.sh all      # 两个都装
```

手动安装不会覆盖你已有的 hook，只做合并。

### 装完都要做的一步

重启智能体。首次运行 hook 会提示需要审查，在 CLI 里敲：

```text
/hooks
```

选 Review hooks，再选 Trust all。之后就不再提示。

## 训练内容

- 意块库（`skills/english-drill/references/意块库.md`）：130 多条按场景分组的现成说法，覆盖日常动作、排查诊断、调研评估、决策取舍、部署环境、代码提交、进度汇报、协作沟通、约束否定、提问澄清。
- 30 天计划（`references/30天训练计划.md`）：每天一个主题、8 个必会意块、一个任务、一个产出物。
- 验收标准（`references/验收标准.md`）：每日、每周、第 30 天的判定指标和判定命令。

## 数据放在哪

| 内容 | 插件安装 | 手动安装 |
| --- | --- | --- |
| 状态、日志、句库 | 智能体给的数据目录（`PLUGIN_DATA` / `CLAUDE_PLUGIN_DATA`） | `~/.english-drill/` |

```text
~/.english-drill/
├── state.json        # 训练天数、拦截次数、各会话状态
├── logs/YYYY-MM-DD.md
└── phrasebook.md     # 你说对的句子
```

## 关于目标上限（不吹牛）

30 天能到的是工作场景英语可用：能用英文提需求、写方案、做汇报、读技术文档。

到不了母语级和学术写作级。按常见学习时长估算，专业英语从 B2 到 C1 大致需要 600 到 1000 小时集中投入；每天 2 小时、30 天约 60 小时只覆盖其中一小段。所以本项目的验收标准卡在工作沟通可用，顶级是 6 到 12 个月的事。

## 仓库结构

```text
english-drill/
├── plugin.json                    # 可移植清单
├── .codex-plugin/plugin.json      # Codex 清单
├── .claude-plugin/marketplace.json # Claude marketplace 清单
├── .agents/plugins/marketplace.json # Codex marketplace 清单
├── hooks/hooks.json               # 三道闸的 hook 定义（官方默认发现路径）
├── scripts/english_drill.py       # 判定逻辑与状态机
├── skills/english-drill/
│   ├── SKILL.md
│   └── references/                # 意块库、30 天计划、验收标准
├── tests/test_english_drill.py
├── install.sh
└── README.md
```

## 开发

```bash
/usr/bin/python3 -m unittest discover -s tests -v
```

改完 `scripts/english_drill.py` 跑一遍测试，再同步到本机安装位置：

```bash
./install.sh
```

## 参考

- Agent Skills 开放标准：https://agentskills.io
- Codex hooks：https://learn.chatgpt.com/codex/hooks
- Codex 插件结构：https://developers.openai.com/codex/plugins/build
- Claude Code 插件清单：https://code.claude.com/docs/en/plugins/manifest-reference
