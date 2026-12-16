# Knowledge cutoff — 知识截止日期

> 拆解：knowledge（知识）+ cutoff（截止线）

**一句话**：模型没有参数化知识的那条日期线。截止线之后的库和 API，除非把文档加载进来，否则都是**编造陷阱**。

## 展开

每个模型版本发布时都带着自己的截止日期。

截止日期之所以存在，是因为模型就是这么造出来的：训练把某个时间点的文本快照烤进参数，之后参数冻住。**模型并不知道自己的知识有边界**——问它截止线之后的事，它不会拒绝，它会从它知道的最接近的东西**外推**。

这就是陷阱安静的原因：照着旧版本库写的代码看起来很合理，常常还能编译，只在变了的那部分上失败。

解法永远是同一个：**把当前信息弄进上下文**。加载 changelog、指向已安装版本的类型定义、或者让 Agent 从网上读文档。上下文里的东西，永远压过参数里没有的东西。

## 避坑

别指望模型自己知道「这个版本已经过时了」。它没有这个感知。

## 用起来是什么样

> "It keeps writing the v3 SDK syntax — we're on v5."
>
> 它老写 v3 SDK 的语法——我们用的是 v5。

> "v5 shipped after the knowledge cutoff. Load the v5 changelog as contextual knowledge, otherwise it'll keep fabricating from the older parametric version."
>
> v5 是知识截止之后发布的。把 v5 的 changelog 当上下文知识加载进去，否则它会一直照着旧的参数化版本编。

