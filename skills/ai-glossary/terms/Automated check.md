# Automated check — 自动化检查

> 拆解：automated（自动化的）+ check（检查）

**一句话**：在环境里跑的确定性验证——测试、类型检查、lint、构建、pre-commit 钩子。只分通过和不通过，不做主观判断。

## 展开

这是 Agent 不用牵扯任何人就能自己纠错的信号来源。一个 flaky test（时好时坏的测试）不是「不算检查」，而是**坏掉的检查**——自动化检查按设计就是确定性的。

自我纠正是个闭环：Agent 改一处代码，把检查作为一次工具调用跑起来，失败输出落进它的上下文窗口——一个带文件名和行号的类型错误，一条带期望值和实际值的断言失败。够它自己把问题修好再跑一遍，来回直到通过，全程没有人在场。

确定性是这个闭环值得信赖的原因：同一份代码永远给同一个结论，所以「通过」才有意义。一个 flaky 的检查会毒掉这个闭环——Agent 会去「修」本来没问题的代码，或者把真实的失败重试过去。

所以好的检查是代码库智能体体验（AX）里很大的一块。在一个类型严格、测试快、有 lint 的仓库里，Agent 大部分自己的错误在给你看之前就抓到了；在一个什么都没有的仓库里，它交出来的就是它产出的样子。这差别在 AFK 场景里最要命——跑的过程中，检查是唯一的验证。

但检查只能抓它断言过的东西。全绿只说明**被断言的性质成立**，不等于代码是对的。剩下的那些需要判断的缺口，是自动审阅和人工审阅该干的活。

## 避坑

别叫 "feedback loop" 或 "backpressure"，这两个都把检查和审阅混成一团。也别笼统叫 "test"——测试是自动化检查的一种，不是全部。

## 用起来是什么样

> "The agent keeps shipping broken code in the AFK runs."
>
> AFK 跑的会话里，agent 老交出坏代码。

> "What automated checks are wired into the [sandbox]?"
>
> 沙箱里接了哪些自动化检查？

> "Just the unit tests."
>
> 只有单元测试。

> "Add typecheck and lint — it'll self-correct from those before the PR ever lands."
>
> 把类型检查和 lint 也加上——PR 落地之前它就能靠这些自己纠错。

