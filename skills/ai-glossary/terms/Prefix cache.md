# Prefix cache — 前缀缓存

> 拆解：prefix（前缀）+ cache（缓存）

**一句话**：服务商侧的一个存储，让连续请求跳过对共享前缀的重复处理，那部分 token 按更低的价计费。

## 展开

当一个请求的开头和最近某个请求的开头一致——同样的系统提示词、同样的一截历史——服务商就复用之前的工作，把那些 token 按缓存 token 计费。

缓存之所以划算，是因为**会话只往后追加**。每次请求都把整段历史当输入重发，而在正常会话里历史只在末尾变——每个请求都是上一个请求加几条新消息。服务商把长长的公共开头处理一次、存下来、从前缀结束处接着算。

没有缓存的话，一个 50 轮的会话要为第一轮付 50 次处理费。

缓存也会过期。一个条目能保持温热多久各家不同，通常是几分钟而不是几小时。会话闲置超过窗口后，下一次请求会先按全价重建一次前缀，然后缓存才恢复。这主要是外壳构建者要操心的事；对使用者来说，体感就是**长暂停之后的请求比之前的贵**。

## 避坑

别往系统提示词里注入会变的东西（当前时间、随机 ID）。第一个变了的 token 就会让前缀断掉。

## 用起来是什么样

> "Why did the bill spike halfway through the session?"
>
> 为什么会话到一半账单突然飙升？

> "Harness started injecting the current time into the system prompt every turn. Prefix cache breaks at the first changed token, so every request after that billed at full rate."
>
> 外壳开始每轮把当前时间注入系统提示词。前缀缓存在第一个变化的 token 处就断了，之后每次请求都按全价计费。

