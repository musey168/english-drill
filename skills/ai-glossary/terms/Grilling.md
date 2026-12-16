# Grilling — 拷问

> 拆解：grilling（拷问、追问）｜借自苏格拉底式提问

**一句话**：一种建立设计概念的技术——Agent 像苏格拉底那样一次追问一个决策点，并且每次都给出自己的推荐答案。

## 展开

它刻意放慢「急着给出完整方案」的节奏——在概念稳定下来之前，不写任何交接文档。

这个技术存在，是因为 Agent 会**默默地填空**。你给两行提示让它写规格，它不会停在你还没决定的那些点上——它自己挑默认值，然后把这些猜测原样写进去。成品看上去很完整，而且猜测和真正的选择长得一模一样，所以你发现它们的时候已经很晚了：可能是在审阅时，也可能是在做出来的功能用一种你从没选过的方式处理了某个边界情况时。

拷问把这个顺序倒过来：Agent 不许猜，它必须问。

这是一门人在回路中的技术——你的回答就是它的输入。当某个问题在对话里没法回答（你得先看到实物），就切换到原型。

## 避坑

别在概念还没成型时就急着写规格——那只是把「没对齐」固化成了更耐久的资产。

## 用起来是什么样

> "It went straight to writing the spec and got the cancellation logic wrong."
>
> 它直接开始写规格，把取消逻辑搞错了。

> "Grill it first — make it ask you about partial cancels, refunds, and timing before it commits anything to the doc. Cheaper to resolve in conversation than in code."
>
> 先拷问它——让它在往文档里写任何东西之前，先问你部分取消、退款和时机。在对话里解决比在代码里解决便宜。

