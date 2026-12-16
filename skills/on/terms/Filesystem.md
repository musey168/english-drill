# Filesystem — 文件系统

> 拆解：file system（文件系统）

**一句话**：Agent 读、写、执行所在的那棵文件和目录树——编码 Agent 默认的环境。

## 展开

AGENTS.md、skills、源代码、构建脚本、工具配置，全都住在文件系统里。外壳说「在你的项目里启动」，指的就是把 Agent 指向一棵文件系统。

Agent 只通过工具调用碰它——读一个文件、写一个文件、跑一条 shell 命令。**磁盘上的任何东西在有工具调用把它加载进来之前，都不在上下文窗口里**——这正是 Agent 能在比窗口大得多的仓库里干活的原因：文件系统装着全部，上下文只装着当前任务读过的部分。有些外壳默认会把当前目录下的文件名（不是内容，只是那棵树）加载进上下文，它们起的是上下文指针的作用：Agent 看得见有什么存在，然后去读它需要的文件。

而且它跟你共享。Agent 改的文件，就是你在编辑器里打开、在 git 里看 diff 的那些文件——文件系统是那个共同的工作台，你在那儿审阅 Agent 干了什么。

## 避坑

别以为 Agent 「知道」项目里有哪些文件。它通常只知道目录树，不知道内容，除非被工具调用明确读过。

## 用起来是什么样

> "Why isn't it picking up my AGENTS.md?"
>
> 它怎么没读我的 AGENTS.md？

> "It's running against a different filesystem — the [sandbox] mounted the parent dir, not the project root. Repoint the harness."
>
> 它跑在另一棵文件系统上——沙箱挂的是父目录，不是项目根。重新指一下外壳。

