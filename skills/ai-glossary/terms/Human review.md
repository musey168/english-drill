# Human review — 人工审阅

> 拆解：human review（人工审阅）

**一句话**：人读 Agent 产出的代码并形成判断。读 diff 算，读 Agent 的**转述**不算。

## 展开

读 diff 或者改动过的文件，算人工审阅；读 Agent 对「自己干了什么」的描述，不算——**叙述不是产物**。那份描述是被审方自己写的二手来源，diff 才是一手来源，审阅意味着读 diff。

Agent 把代码产量拉高了，审阅于是变成瓶颈。一个有用的思路是分层用不同策略：自动化检查抓机械性失败，自动审阅抓能被描述出来的那些，人工审阅只留给只有你能判断的事——这个改动是不是该这么改、这个方案适不适合这个代码库、这个东西到底该不该存在。

另外，**越早审越便宜**。开工前读一份计划、或者飞行中读一个小 diff，花几分钟；AFK 跑完以后去考古一个做完的分支，要久得多。把审阅检查点放在哪，是人在回路中的一个决定，不是事后补的。

## 避坑

别单说 "code review"——它分不清是人审的还是机器审的。

## 用起来是什么样

> "I human-reviewed the AFK output."
>
> AFK 的产出我人工审过了。

> "You read the diff or just the summary?"
>
> 你读的是 diff，还是只看总结？

> "Diff. The summary said it deleted dead code — turned out the function was called from a generated file."
>
> 读的 diff。总结说它删了死代码——结果那个函数是被一个生成的文件调用的。

