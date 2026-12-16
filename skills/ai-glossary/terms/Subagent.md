# Subagent — 子智能体

> 拆解：sub-agent（子 Agent）

**一句话**：另一个 Agent 通过一次工具调用派生出来的 Agent。它自己开一个会话跑，最后只回报一条工具结果。不能再生子。

## 展开

它跟交接不同：父 Agent 明确期待一个返回，交接没有回程路。**子 Agent 不能再生子**——这棵树只有一层深。子 Agent 的存在是为了**隔离上下文**，不是为了组层级。

目的是把吵闹的活挡在父 Agent 的上下文之外。一次大范围搜索、一次长时间的文件通读，会产出好几页工具结果，其中大部分只活到「找到答案」那一刻为止。放在父 Agent 里跑，这些东西会占着父 Agent 的上下文直到会话结束；放在子 Agent 里跑，噪音填的是一个一次性的窗口——**只有最终报告落进父 Agent 的上下文**。

这份报告是二手来源：父 Agent 拿到的是子 Agent 对它发现的东西的**转述**，不是原始结果，所以报告里没写的东西，父 Agent 就看不见。

子 Agent 还可以并发跑——父 Agent 可以同时把几件互不相干的活分派出去。

## 避坑

别指望子 Agent 的报告是原文——它是二手来源，细节可能已经丢了。需要精确内容时，让父 Agent自己去读。

## 用起来是什么样

> "The grep results are blowing out my context."
>
> grep 结果把我的上下文撑爆了。

> "Spawn a subagent to do the search — it'll burn its own context window on the noise and report back the two file paths you actually need."
>
> 起个子 agent 去搜——它用自己的上下文窗口烧那些噪音，然后把你真正需要的两个文件路径报回来。

