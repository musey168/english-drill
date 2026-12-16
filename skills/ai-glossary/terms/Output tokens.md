# Output tokens — 输出 token

> 拆解：output（输出）+ tokens（token）

**一句话**：模型生成回来的 token。计费比输入贵——通常是五倍左右——因为生成更费算力。

## 展开

模型写下的每样东西都算：你读的散文、它写的代码、工具调用、以及它在回答前做的任何扩展思考。

最后这一项最容易让人意外——**推理 token 按输出计费，即使外壳根本不给你看**；把思考档位调高，花的就是它们。

输出 token 还决定会话的节奏。模型读输入很快，但输出是一个 token 一个 token 生成的，所以一轮对话感觉慢，几乎总是因为在写输出，而不是在读输入。**等得久通常意味着答案会长。**

## 避坑

别让 Agent 整个重写文件来代替打补丁——那是五倍价位的重写。

## 用起来是什么样

> "The refactor session is burning through credit even though the inputs are small."
>
> 输入明明很小，这个重构会话却在疯狂烧额度。

> "Agent's rewriting whole files instead of patching. Output tokens cost roughly five times the input rate — get it emitting edits and the bill drops."
>
> agent 在整个重写文件，而不是打补丁。输出 token 大约是输入的五倍价——让它只吐编辑，账单就下来了。

