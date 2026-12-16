# Sandbox — 沙箱

> 拆解：sandbox（沙箱）｜别名：sandboxing

**一句话**：Agent 跑在里面的隔离环境——容器、虚拟机、临时文件系统、或者受限权限的 shell。用来限制 Agent 动作的影响半径。

## 展开

哪怕 Agent 跑了破坏性命令、或者抓回了什么恶意东西，损害也被圈在里面。这是让 AFK 变得可行的安全底座。

沙箱和权限模式**从相反两端解决同一个问题**。权限是在动作执行前问你；沙箱是限制动作真跑起来时能触及的东西。权限需要你人在回路中——每个弹窗都是一次打断——一个不停弹窗的会话几乎谈不上自主。沙箱花的是基础设施而不是注意力：**隔离越强，需要问的就越少**。

隔离是有等级的：

| 等级 | 是什么 | 能圈住什么 |
| --- | --- | --- |
| 受限 shell | 每条命令外围的操作系统级约束 | 写到项目之外、网络访问 |
| 容器 | 全新文件系统，不挂载凭据，用完丢弃 | Agent 对自己这台机器做的一切 |
| 虚拟机 / 云 | 完全独立的另一台机器，通常由外壳提供 | 一切，包括内核级逃逸 |

**沙箱圈不住的是正当地离开它的动作**：有你的 git 凭据就能 push，有网络就能调生产 API。先决定什么可以跨过边界，再决定边界要做多厚。

## 避坑

别以为进了沙箱就万无一失。凭据和网络是两条最常见的逃逸路径。

## 用起来是什么样

> "I want to let it run [bypass-permissions] overnight but I'm not ready for that."
>
> 我想让它今晚用跳过权限模式跑，但我还没准备好。

> "Put it in a sandbox — fresh container, no credentials mounted, no network out. Worst case it nukes its own filesystem and you discard the container."
>
> 把它放进沙箱——全新容器，不挂凭据，不出网络。最坏情况它 nuke 自己的文件系统，你把容器丢掉就行。

