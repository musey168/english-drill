# Home Repo — 主仓库

> 拆解：home repo（家仓库）

**一句话**：一个统一放你的 skills、AGENTS.md 和共享文档、并且指向其他各仓库的仓库。你从它启动 Agent。

## 展开

你在主仓库里启动 Agent，它按任务需要打开或克隆其他仓库。

**当一个项目横跨多个仓库时，在其中某个仓库里启动的 Agent 只能看见那个仓库。** 于是每个仓库都长出自己的一份 skills 和 Agent 配置，副本慢慢漂移，跨仓库的功能在缺少全局视角的情况下被讨论、被推进。

主仓库让共享材料只有一份，会话也从那里开始，而不是从某个具体仓库里开始。

| 放在主仓库 | 留在各仓库 |
| --- | --- |
| 跨仓库通用的 skills | 仓库自己的代码 |
| AGENTS.md，里面一个指针指向每个仓库 | 它自己的 AGENTS.md、构建和测试命令 |
| 共享文档：编码规范、术语表、全局决策 | 只关于那个仓库的文档 |
| 工具，比如一个把 Agent 连到外部服务的 CLI | |

每个指针都是一个上下文指针：一行说明这个仓库是什么、在磁盘哪儿、缺了从哪儿克隆。这样搞二十个仓库完全够用。

到几百个仓库，一个仓库一个指针就多到 Agent 选不过来了，这时改成**每个业务域一个文件**，在那个文件里列出该域下的各仓库（这也是渐进披露）。到几千个仓库，skills 的消费者已经多到用 skills 市场更合适。

**当你不能有 monorepo 时，主仓库就是 monorepo 的替代品**：比如你混着公开和私有仓库，或者团队不肯接受 monorepo。对团队来说，主仓库就是大家共享的那个东西。在软件工厂里，主仓库会被放进沙箱，需要时再克隆其他仓库。

## 避坑

别叫它 "agent repo" 或 "meta-repo"，那是旧名。

## 用起来是什么样

> "I keep copying the same skills into every repo, and the copies have drifted."
>
> 我一直在往每个仓库里复制同样的 skills，副本已经漂了。

> "Move them into a Home Repo. One copy of the skills, AGENTS.md points at each repo, and you start your sessions there."
>
> 把它们挪进一个主仓库。skills 只有一份，AGENTS.md 指向各个仓库，你的会话从那儿开始。

