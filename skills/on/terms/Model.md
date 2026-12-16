# Model — 模型

> 拆解：model（模型）

**一句话**：模型就是那堆参数。它无状态，只做下一个 token 预测，单独什么都干不了。

## 展开

"Claude Opus 4.x"、"GPT-5.x" 都是模型。模型自己不会读文件、不会跑命令、不会浏览网页、不会记得昨天——它只吃 token、吐 token，每次模型请求来一遍。

凡是让你觉得「Agent 在干活」的东西——选工具、读结果、循环到任务完成——全是**外壳在编排一连串预测**。

模型服务商按档位出模型：大的最聪明但慢而贵，小的快而便宜但能力弱。选档位是个真实决定——规划和难调试用重的，机械性改动用轻的——外壳通常允许你在会话中途切换。

把「模型」这个词用严格，有助诊断。"这个模型不行"是个具体断言——同一个模型换个外壳、或者换个上下文，表现往往完全不同。怪模型之前先看它拿到了什么：**大多数让人失望的输出，根源是上下文或外壳，不是参数**。

## 避坑

别用「模型不行」当万能解释句。先查上下文和外壳。

## 用起来是什么样

> "Should we switch the model from Sonnet to Opus for the planning step?"
>
> 规划那一步要不要从 Sonnet 换成 Opus？

> "Try it — but the harness is doing most of the lifting on this task. The model swap won't help if the [system prompt] and tools are wrong."
>
> 可以试——但这个任务里大头是外壳在扛。如果系统提示词和工具是错的，换模型没用。

