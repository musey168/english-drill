# MCP — 模型上下文协议

> 拆解：MCP（Model Context Protocol，模型上下文协议）

**一句话**：一个把外部工具服务接进外壳的协议——Agent 怎么用到外壳自带的那些工具之外的东西。

## 展开

Agent 其实从不「调用 MCP」；它调用的是工具，而那个工具恰好是外壳从一个 MCP server 那里拿来的。协议还提供 resources（只读数据）和 prompts（可复用模板），但**主要用途是提供工具**。

这个协议解决的是一个集成问题。没有标准的话，每个外壳都要有自己的 Linear 集成、自己的 Slack 集成、自己的数据库集成——各写各的、各自维护。有了 MCP，集成只写一次、做成一个 server，任何兼容 MCP 的外壳都能用：外壳连上 server，server 声明自己提供哪些工具，这些工具就变成 Agent 可用的，和内置工具并列。

成本是**按上下文付的**。server 声明的每个工具都会以定义的形式到达——名字、描述、参数 schema——而模型只能调用它知道的工具。最笨的做法是**把所有定义预先全塞进上下文窗口**：装几个大方的 server，一个会话在你还没打字之前就已经带着几千 token 的工具 schema 开场，把注意力预算花在这个任务永远不会用到的工具上。

现在很多外壳用 **tool search** 来缓解：上下文里只留一个指向可用工具的上下文指针，Agent 按名字或用途搜索，需要时才加载定义。如果你的外壳不支持这个，预置成本依然存在——那就只给项目真正需要的 server 开。

## 避坑

别把「装 MCP server」当成零成本。每个 server 声明的工具都在吃上下文预算。

## 用起来是什么样

> "The agent needs to read tickets from Linear."
>
> agent 需要从 Linear 读任务单。

> "Configure the harness to use the Linear MCP server — it exposes the Linear API as tools the agent can call. Saves you writing custom tool wrappers."
>
> 配置外壳用 Linear 的 MCP server——它把 Linear API 暴露成 agent 能调的工具。省得你自己写工具封装。

