# Memory system — 记忆系统

> 拆解：memory system（记忆系统）

**一句话**：通过把内容持久化到环境、会话启动时再加载，让 Agent 跨会话保持状态的机制。

## 展开

这样 Agent 就能在你清空会话之后继续保持连续性。

记忆系统有两半。**写路径**：会话进行中，Agent 把它学到的东西记下来——你说过的偏好、项目里的一个事实——写成环境里的文件。**读路径**：会话启动时，外壳把这些文件（或者它们的索引）加载回上下文窗口。

很多外壳自带记忆系统（Claude Code 的 `/memory` 就是一个），你也可以自己搭：一个笔记目录，加上 AGENTS.md 里一条「去查它」的指令。

常驻内容的那些老问题这里同样适用：**记忆会越积越多**，所以多数系统只加载一行索引，把正文留在上下文指针后面，而不是全部内联。

而且记忆是**二手来源，所以会漂移**：三月记下的一件事，六月照样会被同样自信地加载进来——而项目早就变了。**记忆系统需要定期修剪，就像 AGENTS.md 需要修剪一样。**

## 避坑

别把记忆当永久正确的事实库。它是会过期的二手来源，得定期清理。

## 用起来是什么样

> "I keep having to re-tell it I'm on Postgres, not MySQL."
>
> 我老是得重新告诉它我们用的是 Postgres 不是 MySQL。

> "Wire up a memory system — write what it learns to the [filesystem] on the first [turn], reload it at session start. The [model] itself is [stateless]; the memory layer fakes continuity."
>
> 搭一个记忆系统——第一轮就把学到的东西写到文件系统上，会话启动时再加载。模型本身是无状态的，记忆层只是伪造了连续性。

