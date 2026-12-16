# Harness — 外壳 / 编排层

> 拆解：harness（马具、挽具——套在马身上让它拉车的那套装备）

**一句话**：模型周围的一切，把模型变成 Agent 的东西：工具、系统提示词、上下文窗口管理、权限、钩子。

## 展开

Claude.ai 和 Claude Code 跑在同一个模型上，行为却不一样——因为外壳不一样。

模型自己只做一件事：文本进，文本出。它不能读文件、不能跑命令、不能记住上一轮。这些全是外壳提供的。外壳为每一次模型请求组装上下文、执行模型要求的工具调用、把工具结果喂回去、存会话历史、在危险动作前问你要权限、决定什么时候压缩。

「Agent 循环」——模型提议，外壳执行，再来一遍——就是外壳在跑。

这件事在排查问题时很关键。两个产品之间、或昨天和今天之间行为不一样时，**变的往往不是模型，而是外壳**。系统提示词不同、工具集不同、权限默认值变了、上下文管理策略换了——模型一点没动，行为就变了。

这同时说明：你的大部分配置都住在外壳里。AGENTS.md 文件、权限设置、钩子，全都是给外壳的指令，不是给模型的。

例子：Claude Code、Cursor、Codex CLI——还有 Claude.ai，它是个聊天外壳而不是编码外壳。

## 避坑

别把「外壳」和「模型」混着说。两个产品表现不同的时候，先怀疑外壳，再怀疑模型。

## 用起来是什么样

> "Same model, why is Claude Code editing files and Claude.ai just answering questions?"
>
> 同一个模型，为什么 Claude Code 在改文件，Claude.ai 只会回答问题？

> "Different harnesses — Claude Code has [filesystem] tools, a different system prompt, and a permission layer. The model isn't the variable here."
>
> 外壳不一样——Claude Code 有文件系统工具、不同的系统提示词、还有权限层。这里的变量不是模型。

