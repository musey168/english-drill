# AX — 智能体体验

> 拆解：Agent experience（智能体体验）｜和 DX 相对

**一句话**：环境为 Agent 准备得有多到位，让它能在一个代码库里把活干好。

## 展开

同一个 Agent 在 A 仓库干得好、在 B 仓库干得烂——同样的模型、同样的外壳——差别通常就是 AX。本能反应是怪模型或者重写提示词，但修的地方往往在仓库里。

好的 AX 有三个维度：

| 维度 | 好的 AX 长什么样 |
| --- | --- |
| 自动化检查 | 快、确定的自动化检查——类型、测试、lint——Agent 不用找人就靠自己纠错 |
| 架构 | Agent 不用读完所有代码就能导航：结构可预期、大量行为藏在小的接口后面、名字说清它做什么 |
| 免费的上下文 | AGENTS.md、skills、工具都保持精简，让上下文窗口大部分空着留给任务，Agent 待在聪明区而不是淹死 |

AX 和 DX 有重叠——好的检查和干净的架构对两类受众都有用——但它们会分叉。人能容忍口口相传的知识、慢的 CI、「问 Sarah 账单模块」；Agent 不能。Agent 也从 IDE 悬浮提示和漂亮看板里得不到任何好处；它需要的是以文本形式出现在工具结果里的失败信息。一个代码库可以 DX 好而 AX 差。

## 避坑

别把 AX 当 DX 的同义词——两类受众需要投入的东西不一样。

## 用起来是什么样

> "The agent writes great code in the API repo and garbage in the frontend."
>
> agent 在 API 仓库写得很好，在前端写的是垃圾。

> "The API repo has strict types and a fast test suite; the frontend has neither and forty always-loaded skills. That's an AX gap, not a model problem."
>
> API 仓库类型严格、测试快；前端两样都没有，还常驻加载四十个 skill。这是 AX 的缺口，不是模型的问题。

