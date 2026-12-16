# Attention relationship — 注意力关系

> 拆解：attention relationship（注意力关系）

**一句话**：两个 token 之间的配对——有意义的配对互相影响得更多。N 个 token 的上下文里大约有 N² 个这样的关系。

## 展开

模型在预测每个 token 时，会把上下文里其他所有 token 都算进来——有的算得多，有的几乎不算。两个 token 之间的这种配对就是注意力关系：「her」和「Sarah」之间，一个 `getUser()` 调用和它的 `function getUser` 定义之间，有意义的配对影响更大。N 个 token 的上下文大约有 N² 个关系。

**这些配对就是模型「看起来懂了」的地方。** 它能解析代词，是因为「her」和「Sarah」之间的注意力关系足够强。它能用对的参数调函数，是调用点和先前读过的定义之间的关系在起作用。这些东西没有一张表可查——每一次模型请求、每一对，都在现算。

N² 这个数字值得停下来看一眼，因为它涨得比直觉快：

| 上下文大小 | 配对数（约 N²） |
| --- | --- |
| 1,000 token | 约 100 万 |
| 10,000 token | 约 1 亿 |
| 100,000 token | 约 100 亿 |

每个配对还不止算一次。模型有多颗注意力头——前沿模型的确切数量没公开，五十到一百颗算合理估计——每颗头都会算自己版本的关系。所以上表里的每个配对都按头数被复制了一遍。

而对任何一个具体任务来说，重要的关系只有少数几个。你的指令和它管的那段代码之间的关系，是算数的少数几个之一；池子里其余几乎全是噪音。**而且两者增速不同**：重要的关系大致恒定，总池子却随上下文平方级增长。1000 token 时你在意的那个配对是百万分之一；10 万 token 时是百亿分之一。

这就是注意力预算底下的算术，而注意力衰减就是「重要的关系分到的份额太薄」时的体感。

## 避坑

别用「上下文还塞得下」来安慰自己。塞得下和关系够强是两回事。

## 用起来是什么样

> "It keeps confusing the two `user` symbols across the diff — sounds like we're in the [dumb zone]."
>
> 它老是把 diff 里两个 `user` 符号搞混——听起来我们已经在迟钝区了。

> "Yeah, the attention relationship between each call site and its declaration is fighting the other one — same token shape, different bindings. Rename one and the pairings sharpen."
>
> 对，每个调用点和它声明之间的关系在跟另一个抢——token 形状一样，绑定不同。改一个名字，配对就清楚了。

