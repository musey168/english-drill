# Input tokens — 输入 token

> 拆解：input（输入）+ tokens（token）

**一句话**：外壳在每次模型请求里发出去的 token。计费比输出 token 便宜。

## 展开

包括系统提示词、对话历史、工具结果——模型动笔之前读到的所有东西。因为处理它们比生成输出便宜，所以单价更低。

做 AI 编程时，**输入 token 构成了账单的大部分**。模型是无状态的，所以每一轮都要把整个会话当输入重发：你的第一条消息、每一次回复、这期间每一条工具结果。第五十轮的输入里装着前四十九轮。

一次模型请求可能只产出几百个输出 token，却重发了十万个累积历史的输入 token。

前缀缓存能降这部分成本：跟之前请求完全一样的历史，按便宜的缓存 token 计费而不是全价输入。要是输入成本还是疼，解法是**缩小每次重发的内容**——任务之间清空或者压缩。

## 避坑

别以为「Agent 几乎不写字」就说明不花钱。它可能在重发。

## 用起来是什么样

> "Bill's high but the [agent]'s barely writing anything."
>
> 账单很高，可 agent 几乎没写什么。

> "It's the input tokens — every turn re-sends the whole session. Without the prefix cache you re-pay for the history each request."
>
> 是输入 token——每一轮都重发整个会话。没有前缀缓存，你每次请求都要重新付一遍历史的钱。

