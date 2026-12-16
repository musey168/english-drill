# System prompt — 系统提示词

> 拆解：system（系统）+ prompt（提示）

**一句话**：外壳每次请求都拼在最前面的那段指令——Agent 的常驻说明：它是谁、该怎么表现、能调哪些工具、要遵守什么惯例。

## 展开

它由外壳厂商写，不是你写的；在编码外壳里它很大——动辄几万 token 的行为规则、工具描述、边界情况处理，每一轮都按输入 token 付费。

你自己的常驻指令是搭车一起进去的：AGENTS.md 这类文件在会话开始时被加载到系统提示词旁边，所以模型在看到你的消息之前，**先把厂商的说明和你的说明一起读了**。

因为每次请求它都一模一样，所以它构成前缀缓存的开头——这也是外壳们宁愿整个会话固定它、也不边跑边改的原因之一。

模型是被训练成「优先听系统提示词」的。所以当 Agent 坚持某个你从没要求过的惯例、或者用一种你甩不掉的方式输出格式时，它通常是在服从系统提示词——**而你的消息在这场争论里输了**。有些外壳是开放自定义的：你能完整看到系统提示词，就能读出 Agent 到底被告诉了些什么，并改掉它。

## 避坑

别指望把自己的指令写得更重就能压过系统提示词。位置决定优先级——这条优先级是训练出来的。

## 用起来是什么样

> "Two harnesses, same model, totally different behavior on the same prompt."
>
> 两个外壳、同一个模型、同一句提示，行为天差地别。

> "Different system prompts. One's tuned for terse code edits, the other for explaining — that's where the divergence lives, before your message even arrives."
>
> 系统提示词不同。一个调成简洁改代码，另一个调成解释型——差异就出在这儿，你的消息还没送到就已经分道扬镳了。

