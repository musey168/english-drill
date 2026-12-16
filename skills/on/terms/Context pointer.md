# Context pointer — 上下文指针

> 拆解：context（上下文）+ pointer（指针）

**一句话**：一份文档里指向另一份的提及，让 Agent 只在任务需要时把它拉进上下文。渐进披露就是用它搭起来的。

## 展开

用指针（而不是把内容内联）的理由是**成本**：指针在上下文窗口里是一行。它背后那份文档可能几千 token，但**在 Agent 真的跟着指针走之前，那些 token 一分钱不花**。

把一份 2000 token 的部署手册内联进 AGENTS.md，每个会话都要为它付钱；换成「部署流程：见 `internal/deploy.md`」，只有真正要部署的会话才会加载它。Agent 在任务对得上时，用一次工具调用跟着指针走。

**指针要能起作用需要两样东西：一个稳定的路径，和足够的描述让 Agent 知道跟着它走值不值。** 光一个路径是 Agent 没理由跟的指针；「见 `internal/deploy.md`」而不说里面有什么，会被真正需要它的会话跳过。

所以那行字要按任务出现的样子来写：「发布、部署或回滚——先读 `internal/deploy.md`」。

一旦你开始找，会发现指针到处都是：AGENTS.md 里的行、skill 的描述（外壳加载描述，skill 正文在描述后面等着）、目录列表里的文件名、文档之间的链接、主仓库 AGENTS.md 里指向其他各仓库的那些行。

指针还能把二手来源系回它的一手来源——压缩总结里点名原始记录、文档里点名它描述的那个源文件。这让二手来源的有损变得可恢复：发现总结不够用时，Agent 顺着指针去读原文，而不是接着用总结里保留的那点东西凑合。

## 避坑

别叫它 "reference"——太干，没表达出「跟着它会拉进更多上下文」这层意思。也别叫 "portal"——太花。

## 用起来是什么样

> "AGENTS.md is getting huge."
>
> AGENTS.md 越来越大了。

> "Most of it should be context pointers, not content. Keep the always-on rules inline; turn the deploy runbook and the style guide into skills and leave a context pointer behind."
>
> 它大部分应该是上下文指针，不是内容。永远生效的规则留在正文里；部署手册和风格指南做成 skill，只留一个指针。

