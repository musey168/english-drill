# Progressive disclosure — 渐进披露

> 拆解：progressive（渐进的）+ disclosure（披露）

**一句话**：只加载 Agent 现在需要的上下文，其余的用上下文指针指着。这个词借自界面设计。

## 展开

界面设计里的意思是：只给用户看跟当前任务相关的控件，其余的藏在一个点击后面。

这个技术存在，是因为**上下文要付两次钱**。预先加载的每个 token，每一轮都按输入 token 计费；而且不管 Agent 需不需要，每个 token 都在花注意力预算。

一个塞满完整风格指南、部署手册、数据库规范的 AGENTS.md，会让它在**所有**这些方面都变差——当前任务真正要的那些指令，被不相关的指令稀释了。

识别信号是：**Agent 忽略了你知道在它上下文里的规则**——它们在里面，只是被埋了。

渐进披露把这件事反过来：常驻的那层保持精简——每个主题一句话，加一个指向详细内容的指针。写组件时才读风格指南，部署时才读部署手册，修测试时两个都不读。**Skill 就是外壳里内置的这种模式**：一段描述每次会话都加载，完整指令只在被触发时才加载。

## 避坑

别把「写进 AGENTS.md 就等于被读到」当真。常驻层每轮都付钱，内容要精简到值得付这个钱。

## 用起来是什么样

> "Should I dump the entire style guide into AGENTS.md?"
>
> 我要把整份风格指南塞进 AGENTS.md 吗？

> "No — progressive disclosure. Reference the style guide as a skill the agent loads when it actually needs to write a component. AGENTS.md pays the token cost every turn."
>
> 别——用渐进披露。把风格指南做成一个 skill，Agent 真要写组件时才加载。AGENTS.md 是每一轮都要付 token 钱的。

