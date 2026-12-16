# Agent mode — 智能体模式

> 拆解：agent（智能体）+ mode（模式）｜别名：plan mode / accept-edits / bypass permissions（YOLO mode）

**一句话**：一个预设，把权限模式和一批行为指令打包注入系统提示词，塑造 Agent 运行时怎么干活。可以在会话中途切换。

## 展开

打包这件事，才是「模式」区别于单纯权限设置的地方。权限模式**只是一道闸**：它决定哪些工具调用要过闸。只有闸，会造出一个「想改但改不了」的 Agent——它提出写入，被挡，然后换个法子绕。注入的指令把「想」也去掉了：plan 模式不只是禁止编辑，它告诉 Agent 现在处于规划阶段，于是它去读、去问、去提方案，而不是硬顶那道闸。**闸和方向盘指向同一个方向。**

实际用法是：随着你对它的信任在任务过程中变化，你就换模式。同一个任务可以穿过好几个模式：方案还在成型时用 plan 模式；第一次精细编辑时用会弹窗的默认模式；确认它已经理解这次改动后用 accept-edits；沙箱里跑 AFK 时用 bypass。

换模式不花你任何代价：对话从原地继续，带着新的权限和新的指令。如果你发现自己每个弹窗都不看就点批准，说明模式比你的实际信任更紧；如果你一直在拒绝编辑，说明它比你的信任更松。

厂商叫法：Claude Code 叫「permission modes」，Codex 叫「approval modes」——两者都早于这种「行为打包」的做法。

## 避坑

别把「模式」和「权限档位」当成一回事。权限档位决定哪些调用要问，模式还额外告诉 Agent 它现在该扮演什么角色。

## 用起来是什么样

> "It keeps editing files when I just want a plan."
>
> 我只想要个方案，它老改文件。

> "Switch to plan mode — it'll block writes and stay in research."
>
> 切到 plan 模式——它会禁止写入，留在调研阶段。

> "What about for the AFK run later?"
>
> 那之后 AFK 跑的时候呢？

> "Bypass mode, but only inside the sandbox."
>
> 用 bypass 模式，但只在沙箱里面。

