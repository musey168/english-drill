# AGENTS.md — 项目常驻说明

> 拆解：AGENTS.md（文件名的字面意思）｜Claude Code 的对应物是 CLAUDE.md

**一句话**：环境里的一个文件，外壳在会话启动时加载进上下文窗口——给 Agent 的项目长期说明书。

## 展开

跨外壳的通用约定，有些外壳还有自己的变体（Claude Code 用 CLAUDE.md）。

因为它自动加载，它是**避免重复交代**的一个办法。模型无状态——你这次会话里纠正过的事，下个会话就没了，你于是每个新会话都要重新告诉它：项目用 pnpm、测试要用某个 flag、某个目录是生成的别碰。**当你为同一件事纠正过 Agent 两次，那条纠正就是 AGENTS.md 的候选行。**

适合放的是 Agent **没法从代码里推出来**的东西：构建和测试命令、代码库本身不明显体现的约定、硬约束（「永远不要改生成的 client」）。要短、要祈使——**它是简报，不是文档**。

代价是：里面的一切都是常驻加载的。指令越积越多，其中大部分跟当前任务无关，一份长的 AGENTS.md 既费 token 又稀释自己——**上下文里的指令越多，模型对其中任何一条的遵循就越不可靠**。

## 避坑

别把需要「按需展开」的内容塞进 AGENTS.md——里面每一样东西每一轮、每个会话都付 token 钱，不管这次用不用得上。风格指南可以放进 skill 或上下文指针后面；**AGENTS.md 只留处处都适用的那几行**。

## 用起来是什么样

> "Why is every session starting with 4k tokens already burned?"
>
> 为什么每个会话一开始就烧掉 4k token？

> "Check AGENTS.md — someone pasted the entire style guide in there instead of putting it behind a skill."
>
> 查 AGENTS.md——有人把整份风格指南贴进去了，而不是放到 skill 后面。

