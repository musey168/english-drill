# Next-token prediction — 下一个 token 预测

> 拆解：next-token（下一个 token）+ prediction（预测）

**一句话**：模型真正在做的事。给定上下文，采样出一个下一个 token，追加进去，再跑一遍。

## 展开

它只有这一种工作模式。任何输出——一句话、一次工具调用、一千行文件——都是一次一个 token 垒出来的。

每一步都这样：上下文窗口里的 token 穿过参数，为词表里的每个 token 算出一个概率——这个很可能接下一个，那个没那么可能。然后从这些概率里采样一个，追加进去，带着稍微长了一点的上下文再跑一遍。

**这个采样步骤就是同样的提示在不同次运行里给出不同输出的原因**：不确定性是机制自带的，不是叠在上面的 bug。

抓住这个机制，很多行为就不奇怪了。模型在吐出 token 前**从不检查它是不是真的**，只检查它是不是**可能的**——这就是幻觉的根源。它边走边把每个 token 落定，所以一句听起来很自信的开头，能把后面整个答案带歪。而输出 token 严格一次一个地产生，所以生成速度给任何 Agent 的工作速度设了下限。

## 避坑

别用「它决定调用工具」这种拟人说法。它只是在写 token。

## 用起来是什么样

> "How does the agent 'decide' to call a tool?"
>
> agent 是怎么「决定」调用工具的？

> "It doesn't — it's next-token prediction all the way down. The tool call is just a structured string the [harness] parses out of the output stream."
>
> 它没有「决定」——一路都是下一个 token 预测。那次工具调用只是输出流里一段结构化文本，外壳把它解析出来而已。

