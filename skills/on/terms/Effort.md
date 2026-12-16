# Effort — 思考档位

> 拆解：effort（投入量）｜别名：reasoning effort / thinking effort

**一句话**：控制模型在回答前想多少的一个旋钮。档位越高，花的输出 token 越多，难题上的一次机会越好。

## 展开

按每次模型请求设置，它控制模型在开始写你看到的响应之前，思考过程有多长。这段思考和其他一切一样是在推理时生成的；外壳通常把它藏起来，但那是实打实的工作量。

档位高=更贵更慢。推理以 token 形式吐出、**即使你根本看不到也按输出 token 计费**，而且是一个 token 一个 token 生成的——所以把档位调高，既拉长等待，又拉长账单。这是拿更多思辨换速度和成本。

大多数外壳把 effort 做成一小段阶梯：

| 档位 | 适合什么 |
| --- | --- |
| 低 | 机械性改动、查东西、路径明确只有一条的改动 |
| 中 | 日常编码——通常的默认档 |
| 高 | 棘手的 bug、设计决策、多步计划 |
| 最高 | 最难的问题，答错的代价很高时 |

调错的症状两头都疼。难题上档位太低，你得到一个自信但浅的答案——它跳过了这题需要的推理，**读起来没问题，错得让你后面付账**。给一个改个名字的小活开最高档，你就是坐着等一次漫长的思考，而它产出不了最低档给不出的东西。

按**任务**配档位，不是按会话配。真正难推理的那部分调高，周围的体力活调低。

## 避坑

别全程开高档。思考 token 是隐藏账单。

## 用起来是什么样

> "It keeps botching this concurrency fix — I've re-explained it three times."
>
> 它老是把这个并发修复搞砸——我已经解释三遍了。

> "Bump the effort up. That's a reasoning-heavy bug, and on the default setting it's not thinking long enough before it commits to an approach."
>
> 把档位调高。这是个推理量很大的 bug，默认档在选定方案前没想够。

