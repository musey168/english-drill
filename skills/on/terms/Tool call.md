# Tool call — 工具调用

> 拆解：tool call（工具调用）

**一句话**：模型输出的一段文本，点名一个工具并给出参数——只是结构化文本，得靠外壳读了去执行。

## 展开

工具调用的生命周期：

| 步骤 | 谁 | 发生什么 |
| --- | --- | --- |
| 1 | 模型 | 从系统提示词里的描述学到有哪些工具存在 |
| 2 | 模型 | 产出一次调用——工具名加参数，通常是 JSON——然后停下 |
| 3 | 外壳 | 解析这次调用，对照权限模式检查它 |
| 4 | 外壳 | 允许就执行 |
| 5 | 外壳 | 在下一次请求里把执行结果作为工具结果送回 |

一轮 Agent 工作通常是好几个这样的往返串起来的。

因为这次调用和其他一切一样是下一个 token 预测生成的，所以它可能以任何模型输出都可能的方式出错：一个不存在的路径、一个命令没有的参数、貌似合理但不正确的参数值。

**外壳执行的是写出来的那句，不是你心里想的那句**——路径打错不会优雅报错，它会改错文件。

## 避坑

别把「Agent 说它跑了测试」当成「测试跑了」。要看它到底有没有产出一次工具调用，以及外壳有没有执行它。

## 用起来是什么样

> "It said it ran the tests but the file timestamps haven't changed."
>
> 它说它跑了测试，但文件时间戳没变。

> "Look at the transcript — did it actually emit a tool call, or just describe running them? The model produces the call, but if the harness didn't execute it, nothing happened."
>
> 看 transcript——它是真的产出了工具调用，还是只是描述了一下？模型负责产出调用，外壳不执行就什么都没发生。

