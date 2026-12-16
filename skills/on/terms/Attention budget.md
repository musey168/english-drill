# Attention budget — 注意力预算

> 拆解：attention（注意力）+ budget（预算）

**一句话**：每个 token 能分给上下文其余部分的影响力是有限的。预算是**按 token 算的**，不会因为上下文变长而增加。

## 展开

在某一个关系上花得多，别的关系上就剩得少。而这个预算不会随上下文增长——这正是长会话会被稀释的原因。

把它想成信号和噪音。你的指令是一个**音量固定**的信号；上下文窗口里的其他每个 token 都是在跟它抢话的噪音。指令本身从没变小——它还在那儿，一个字都没少——但随着上下文增长，周围的房间越来越吵，信噪比在掉。

在 1 万 token 上下文里还是最响的那条指令，到 15 万 token 时已经成了背景嗡嗡声。这就是注意力衰减的机制：**模型不是忘了，是信号被噪音淹了**。

症状读起来像「不听话」：Agent 早先答应过的约束开始飘，它重复问你已经告诉过它的事，它写出无视早先读过的那个文件的代码。病因不在指令，在窗口里跟它竞争的其他一切。

你能控制的是**什么进了上下文**。不服务任务的内容不是中性的——它是压在所有有用内容之上的噪音。保持窗口小，累积的上下文不再划算时清空它，并且**把重要的约束重述一遍**，别指望它早先那句能一直撑住。

## 避坑

别用「再贴一遍指令」来解决。重复贴只是给同一个拥挤的窗口又添一个竞争者。

## 用起来是什么样

> "Why does it keep ignoring the schema I pasted at the top?"
>
> 它为什么老是忽略我贴在最前面的 schema？

> "We're well into the [dumb zone] — every token's attention budget is fixed, but the context kept growing. The signal on the schema is now competing with thousands of newer tokens."
>
> 我们已经进迟钝区了——每个 token 的注意力预算是固定的，可上下文一直在长。schema 上的信号现在在跟几千个更新的 token 抢。

