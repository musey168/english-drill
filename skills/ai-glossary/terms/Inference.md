# Inference — 推理

> 拆解：inference（推理）

**一句话**：跑一个训练好的模型来生成输出——每次模型请求都在发生。参数保持不变。

## 展开

相对训练很便宜，但它按 token 计费，是用模型的主要成本来源。

模型的生涯分成两个阶段：

| 阶段 | 什么时候发生 | 做什么 | 参数 |
| --- | --- | --- | --- |
| 训练 | 发布前，一次 | 从训练语料里生成参数 | 正在写入 |
| 推理 | 每次有人用模型 | 把冻住的参数跑在你的上下文上，生成 token | 只读 |

推理时你做的任何事都**不会写回参数**——这正是你今天纠正过一次、明天它照样犯同一个错的原因。下个会话它在你耐心解释过修正之后还犯同样的错，不是无视你，是它**没有能力**从这次交流里学到东西。模型无状态，连续性必须来自它外部：来自上下文窗口，或者来自记忆系统。

这个机制也解释了账单怎么来的。每次请求都要把模型跑一遍完整上下文，所以成本随输入 token 和输出 token 增长；一个调了几十次工具的 Agent，每个来回都在付推理费。所以上下文大小既是质量问题，也是成本问题。

## 避坑

别指望「这次纠正能记住」。纠正只在这一次会话的上下文里有效。

## 用起来是什么样

> "Why does the bill scale with usage instead of being a flat license?"
>
> 为什么账单按用量走，不是买断？

> "You're paying for inference — every model provider request runs the model on the provider's hardware. Training already happened, but inference costs accrue per request, and a single [turn] can expand into many requests when tools are called."
>
> 你付的是推理费——每一次模型请求都在服务商的硬件上跑一遍模型。训练早就发生过了，但推理是按次累积的；调工具的时候一轮可以膨胀成很多次请求。

