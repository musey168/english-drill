# Skill — 技能

> 拆解：skill（技能）

**一句话**：打包成一份的可教学能力——把一件事做好的说明和资源放在一起，默认不进上下文窗口，等任务需要时被上下文指针拉进来。

## 展开

外壳里渐进披露的基本单位。

**Skill 是个开放标准**，定义在 agentskills.io——最初由 Anthropic 开发，现在大多数主流外壳都采用，所以**写一次就能跨外壳用**。

格式是一个文件夹，包含：

- 一个 `SKILL.md`——元信息（至少有名字和描述）加上正文说明
- 可选：Agent 能跑的脚本
- 可选：说明里指向的模板和参考资料

**默认只有名字和描述进上下文。** 任务对上号时，它才加载其余部分。在那之前，这个 skill 几乎不占地方——一两个 token 的句子，不管它完整的说明有多长。

这就是它和 AGENTS.md 的区别：AGENTS.md 每个会话都加载，不管任务是什么；**skill 是某类活儿出现时才被读**——发版、搭新服务、写迁移——其余时候被忽略。

## 避坑

别叫它 "tool"——**tool 是被调用的，skill 是被阅读的**。

## 用起来是什么样

> "Where should I put the deploy runbook?"
>
> 部署手册该放哪儿？

> "As a skill — the agent loads it only when the task involves deploys. In AGENTS.md it'd burn tokens on every [turn] for something we use weekly."
>
> 做成 skill——Agent 只在任务涉及部署时才加载。放进 AGENTS.md 的话，为了一个一周用一次的东西，每一轮都要烧 token。

