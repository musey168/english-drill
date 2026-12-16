# Token — token（词元）

> 拆解：token（令牌、词元）

**一句话**：模型读写的最小单位。大致一个词，但不是。上下文长度、成本、延迟全按它算。

## 展开

常见词是一个 token，罕见或长的词会被切成好几个。

文本通过**分词器**变成 token：一个训练前就学好、包含几万个片段的固定词表，把任何输入切成一段词表条目。模型从来看不到字符或词——每段文本进来时被转成 token，出去时下一个 token 预测一次吐一个。

经验值：一个 token 约等于四分之三个英文单词，所以一千 token 大概是 750 个词。**代码不好预测**：常见关键字和惯用法切得很紧凑，而生成的标识符、哈希、base64 串、压缩后的产物，每个「词」会切成很多 token。

规律是：**在分词器源材料里出现频繁的文本，编码短而高效；没出现过的，被切成许多碎片。** 像 `a3f9c2e1` 这样的哈希哪儿都没出现过，所以切成很多 token；而 `function` 是一个。**这就是为什么一个看着不大、但塞满奇怪字符串的文件，能占掉上下文窗口里可观的一块。**

token 是其他一切被度量的单位：成本按 token（输入和输出分开计价）；速度是每秒 token（因为输出一次一个地生成）；上下文窗口是固定数量的 token，所以你的文件有多少 token，决定了能塞进去多少。

## 避坑

别用 "word" 代替——token 边界和词边界对不上，真正有意义的是「每秒多少 token」「每美元多少 token」。

## 用起来是什么样

> "How big is this prompt going to be?"
>
> 这个提示会有多大？

> "Run it through the tokenizer — the schema's compact but the JSON keys are weird, so they'll split into more tokens than you think."
>
> 拿分词器跑一遍——schema 本身很紧凑，但那些 JSON 键很怪，会比你以为的切成更多 token。

