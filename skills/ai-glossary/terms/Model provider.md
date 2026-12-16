# Model provider — 模型服务商

> 拆解：model（模型）+ provider（提供方）

**一句话**：负责为推理提供模型的一方。通常是远程服务，也可以是本地跑的。

## 展开

多数是远程的（Anthropic、OpenAI、Google），也可以是本地的——Ollama、LM Studio、跑在你自己机器上的 llama.cpp。**外壳自己不跑模型**，它是向服务商要。

服务商拥有那套机器：参数住在它的硬件上，每次模型请求都是外壳把 token 通过网络发过去、把预测收回来。这让服务商成为**一整类会被错误归因到模型或外壳的问题的源头**——限流、容量下降、服务中断都在这儿。

所以当 Agent 在会话中途卡住、或者每一轮都报错，**先看服务商的状态页**，再考虑别的。

服务商还定商业条款：输入输出 token 的单价、前缀缓存折扣、以及到底有哪些模型可用。注意服务商和模型的作者可以是两家公司——Bedrock、Vertex、OpenRouter 都提供别人的模型。

本地服务商是用能力换控制：能塞进你自己硬件的模型比前沿模型小得多，但数据一点不出机器，也没有按 token 计的账单。

## 避坑

别把「服务商挂了」误诊成「模型不行」或者「提示词写错了」。先看状态页。

## 用起来是什么样

> "Can we run this offline for the air-gapped client?"
>
> 那个隔离网络的客户能离线跑这个吗？

> "Swap the model provider to a local one — Ollama or llama.cpp on their box. The harness doesn't care, it just hits a different endpoint."
>
> 把模型服务商换成本地的——在他们机器上跑 Ollama 或 llama.cpp。外壳不关心，它只是换了个地址打。

