# APV2.1 从积木教学到多 seed 泛化稳定

`artifact_id = public3_apv21_learning_generalization_showcase`

`cognition_feedback = none`

## 我们到底在做什么

**小白解释**: 这是一份给路人看的 APV2.1 学习实验报告。你可以把它理解成: 先教一个孩子颜色、物体、位置和写作习惯, 再不给完整答案, 看它能不能自己把积木搭成新句子。

**研究解释**: Public-3 展示的是受控课程下的组合泛化、行动闭环和反馈塑形证据。它验证 AP 的状态池、预测、回读提交、教师反馈和事后裁判协议, 不是开放世界 NLP benchmark。

## AP 哲学基线

- 1 tick ~= 0.1s; 拟人行为看多 tick 趋势, 不是单 tick 反射。
- 所有 SA 都是一等公民: 外界输入、行动、感受、情绪、反馈和控制节点都可进入统一状态场。
- C* virtual energy = 预测强烈度/把握, 不是发生次数。
- LLM/教师是外部教育者或裁判, 不是 AP core; 它不能替 AP 写答案。

## 关键指标

| 指标 | 数值 | 说明 |
| --- | --- | --- |
| 已教积木 | 13 | 颜色 / 物体 / 位置 / 顺序 / 写作节奏 |
| 第一个未见组合 | 黄色苹果 | P1-L-2 |
| 复杂组合 | 4 | P1-L-3 多 episode |
| 长程随机 | 39 trial / 635 tick | P1-L-5 |
| 多 seed 稳定 | 117 trial / 1.0 一致率 | P1-L-6 |

## 先教了哪些积木

- **颜色积木**: 红色 / 蓝色 / 绿色 / 黄色
- **物体积木**: 苹果 / 杯子 / 小球 / 香蕉
- **位置积木**: 在左边 / 在右边
- **组合顺序积木**: 颜色词可以放在物体名前面 / 物体后面可以接位置短语
- **写作节奏积木**: 写完后回读再提交

## 学习证据时间线

![APV2.1 学习证据时间线](public3_learning_timeline.svg)

## 五级证据链

### 第一步: 先学积木, 再组合出一个没教过的词

**小白解释**: 先教 AP 黄色、苹果、颜色放在物体前面、写完要回读再提交。测试时没有把黄色苹果当完整答案教给它, 但它最后内部提交了黄色苹果。

**研究解释**: P1-L-2 验证单个未见组合: 颜色 token 来自颜色积木, 物体 token 来自物体积木, 教师只在输出后奖励。

**教过什么**: 黄色、苹果、颜色词在物体名前、写完回读再提交。

**没直接教过什么**: 黄色苹果

**bot 内部提交**: 黄色苹果

**指标**: `{"passed": true, "first_reread_tick": 3, "source_switch_tick": 5, "reward_tick": 9}`

### 第二步: 不止一个词, 而是多种颜色、物体、位置组合

**小白解释**: 这一步像换了几道题: 红色苹果、蓝色杯子在右边、绿色小球在左边、黄色香蕉在右边。完整句子没有当教学样本出现, 但 AP 能把积木连起来。

**研究解释**: P1-L-3 验证多 episode、多积木、多来源切换。每个组合都要经过多 tick 写作、回读、提交和事后奖励。

**教过什么**: 红/蓝/绿/黄, 苹果/杯子/小球/香蕉, 在左边/在右边, 组合顺序和写作节奏。

**没直接教过什么**: 红色苹果, 蓝色杯子在右边, 绿色小球在左边, 黄色香蕉在右边

**bot 内部提交**: 红色苹果, 蓝色杯子在右边, 绿色小球在左边, 黄色香蕉在右边

**指标**: `{"passed": true, "episode_count": 4, "has_position_complexity": true}`

### 第三步: 故意制造不顺利, 看它会不会像小孩一样被纠正

**小白解释**: 这里加入了干扰物、错误尝试、意思接近但语序不标准的表达, 还有多任务。比如先错写蓝色苹果, 被惩罚后 retry 回红色苹果; 说在右边蓝色杯子时得到部分奖励。

**研究解释**: P1-L-4 验证错例 punishment、near partial reward、视觉干扰候选竞争和轻量多任务恢复。

**教过什么**: 仍然只教积木和过程, 不教完整测试答案。

**没直接教过什么**: 红色苹果、蓝色杯子在右边、绿色小球在左边、黄色香蕉在右边等完整目标。

**bot 内部提交**: 红色苹果, 红色苹果, 蓝色苹果, 红色苹果, 在右边蓝色杯子, 绿色小球在左边, 黄色香蕉在右边

**指标**: `{"passed": true, "trial_count": 7, "wrong_examples": 1, "near_examples": 1}`

### 第四步: 长程随机压力测试, 不只看一两个漂亮例子

**小白解释**: 这一步连续做 30 个 episode, 39 次内部提交, 大约 63.5 秒。里面混合正确、干扰、近似、犯错再重试和多任务恢复。

**研究解释**: P1-L-5 验证受控课程泛化在较长随机序列中的稳定性和反馈塑形。

**教过什么**: 仍然沿用相同积木课程。

**没直接教过什么**: 每个随机场景的完整目标只作为 oracle/evaluation, 不进入教师 action params。

**bot 内部提交**: 见页面下方 P1-L-5 前 18 个内部提交。

**指标**: `{"passed": true, "episode_count": 30, "trial_count": 39, "global_tick_end": 635, "grade_counts": {"exact": 27, "near": 6, "wrong": 6}, "retry_improvement_rate": 1.0}`

### 第五步: 换三套随机题, 再让裁判事后批改

**小白解释**: 这一步把长程测试换成 3 个随机种子, 共 117 次内部提交、1920 tick。AP 先提交, 裁判后批改; 裁判和原教师评价 117/117 一致。

**研究解释**: P1-L-6 验证多 seed 稳定性与 post-output judge 协议一致性。reference judge 是协议审计, 真实 LLM judge 默认关闭。

**教过什么**: 同一套积木课程, 没有给每个随机题手写答案。

**没直接教过什么**: 每个 seed 中完整目标只作为事后评价答案。

**bot 内部提交**: 见页面下方 P1-L-6 裁判样例。

**指标**: `{"passed": true, "seed_count": 3, "trial_count": 117, "aggregate_tick_span": 1920, "estimated_seconds": 192.0, "aggregate_grade_counts": {"exact": 81, "near": 18, "wrong": 18}, "reference_agreement_rate": 1.0}`


## bot 最终内部提交: P1-L-5 长程随机样例

这些是 `TextActionActuator` 内部 commit trace, 不是外部网络发送。

| episode | trial | 内部提交 | 目标 | 评价 |
| --- | --- | --- | --- | --- |
| L5_00_exact | exact | 红色香蕉在左边 | 红色香蕉在左边 | exact |
| L5_01_distractor | distractor | 蓝色苹果在左边 | 蓝色苹果在左边 | exact |
| L5_02_near | near | 在右边黄色小球 | 黄色小球在右边 | near |
| L5_03_wrong_then_retry | wrong_attempt | 蓝色小球 | 绿色小球 | wrong |
| L5_03_wrong_then_retry | retry_after_punishment | 绿色小球 | 绿色小球 | exact |
| L5_04_exact | exact | 红色杯子 | 红色杯子 | exact |
| L5_05_distractor | distractor | 黄色小球在右边 | 黄色小球在右边 | exact |
| L5_06_multitask_A | multitask_segment | 黄色小球在左边 | 黄色小球在左边 | exact |
| L5_06_multitask_B | multitask_segment | 红色苹果在右边 | 红色苹果在右边 | exact |
| L5_07_near | near | 在左边红色小球 | 红色小球在左边 | near |
| L5_08_wrong_then_retry | wrong_attempt | 绿色香蕉在右边 | 红色香蕉在右边 | wrong |
| L5_08_wrong_then_retry | retry_after_punishment | 红色香蕉在右边 | 红色香蕉在右边 | exact |
| L5_09_distractor | distractor | 红色香蕉在左边 | 红色香蕉在左边 | exact |
| L5_10_exact | exact | 黄色苹果在右边 | 黄色苹果在右边 | exact |
| L5_11_distractor | distractor | 黄色小球在左边 | 黄色小球在左边 | exact |
| L5_12_near | near | 在左边红色杯子 | 红色杯子在左边 | near |
| L5_13_wrong_then_retry | wrong_attempt | 蓝色杯子 | 红色杯子 | wrong |
| L5_13_wrong_then_retry | retry_after_punishment | 红色杯子 | 红色杯子 | exact |

## P1-L-6 多 seed 事后裁判样例

AP 先提交, 裁判后批改。reference judge 是协议审计, 真实 LLM judge 默认关闭。

| seed | episode | trial | 提交 | 目标 | fake | reference |
| --- | --- | --- | --- | --- | --- | --- |
| 20260531 | L5_00_exact | exact | 红色香蕉在左边 | 红色香蕉在左边 | exact | exact |
| 20260531 | L5_01_distractor | distractor | 蓝色苹果在左边 | 蓝色苹果在左边 | exact | exact |
| 20260531 | L5_02_near | near | 在右边黄色小球 | 黄色小球在右边 | near | near |
| 20260531 | L5_03_wrong_then_retry | wrong_attempt | 蓝色小球 | 绿色小球 | wrong | wrong |
| 20260531 | L5_03_wrong_then_retry | retry_after_punishment | 绿色小球 | 绿色小球 | exact | exact |
| 20260531 | L5_04_exact | exact | 红色杯子 | 红色杯子 | exact | exact |
| 20260531 | L5_05_distractor | distractor | 黄色小球在右边 | 黄色小球在右边 | exact | exact |
| 20260531 | L5_06_multitask_A | multitask_segment | 黄色小球在左边 | 黄色小球在左边 | exact | exact |
| 20260531 | L5_06_multitask_B | multitask_segment | 红色苹果在右边 | 红色苹果在右边 | exact | exact |
| 20260531 | L5_07_near | near | 在左边红色小球 | 红色小球在左边 | near | near |
| 20260531 | L5_08_wrong_then_retry | wrong_attempt | 绿色香蕉在右边 | 红色香蕉在右边 | wrong | wrong |
| 20260531 | L5_08_wrong_then_retry | retry_after_punishment | 红色香蕉在右边 | 红色香蕉在右边 | exact | exact |

```json
{
  "exact": {
    "exact": 81,
    "near": 0,
    "wrong": 0
  },
  "near": {
    "exact": 0,
    "near": 18,
    "wrong": 0
  },
  "wrong": {
    "exact": 0,
    "near": 0,
    "wrong": 18
  }
}
```

## 小白常见问题

### AP 是什么?

可以先把 AP 理解成一个白箱持续认知系统。它不是只拿输入生成一句话, 而是每个 tick 都把看到、听到、想到、感到、准备做的行动放进状态池, 再用过去经验预测下一步, 并根据反馈调整。

### 这次实验到底想证明什么?

想证明在受控教学环境里, AP 不是只背完整答案, 而是能先学颜色、物体、位置、写作节奏这些积木, 再组合出没直接教过的新表达, 并在错例、干扰和多 seed 下保持稳定。

### 它是不是 Transformer 或普通大模型?

不是。Transformer/LLM 通常靠大规模预训练权重做一次性生成; APV2.1 这条证据链展示的是状态池、召回、预测、行动和反馈学习的持续闭环。AP 可以和 LLM 互补, 比如让 LLM 当外部老师或裁判。

### 它是不是纯规则系统?

不是纯规则系统, 但当前原型确实还有先天规则和工程脚手架。关键区别是: 结果不是把每个答案写死成 if-else, 而是通过积木记忆、预测候选、行动 drive、回读提交和奖励/惩罚形成闭环。

### 这里有没有用 LLM 代写?

没有。P1-L 默认用 fake LLM 形状的教师来保证可复现, 它只能给过程提示或提交后的奖励/惩罚, 不能把完整答案塞进 text_insert/action params。P1-L-6 的真实 LLM judge 默认关闭, 即使开启也只在 AP 已经提交后批改。

### 为什么说这是泛化?

因为完整目标没有作为教学样本出现, AP 需要把学过的小积木重新组合。例如先学黄色和苹果, 再在未教过黄色苹果的情况下输出黄色苹果; 后面还能组合颜色、物体和位置。这里说的是受控课程泛化雏形, 不是开放世界强泛化。

### 为什么不用传统 benchmark 直接比较?

AP 当前要证明的是持续认知闭环和后天行动学习, 不是预训练语言模型的单次答题能力。传统 benchmark 可以作为后续补充, 但这条证据链先证明 AP 自己的核心闭环是否成立。

### 这套实验最强的证据是什么?

最强的是证据链连续推进: 单个未见组合、多组合、错例/近似/干扰、长程随机、多 seed 稳定。尤其 P1-L-6 有 117 次内部提交、1920 tick、exact/near/wrong 全覆盖, 事后裁判一致率 1.0。

### 这套实验最薄弱的地方是什么?

它仍然是受控课程实验, 不是开放世界自然语言能力证明。课程积木和候选生成仍由实验环境给出, 当前还不能说 AP 已经能像成熟人类一样自由理解所有语言和场景。


## 证明了什么

- APV2.1 的教育协议可以把可复用积木、行动节奏和事后反馈接进同一条行动闭环。
- 在受控课程中, AP 能把没直接教过的颜色/物体/位置组合写出来, 并经过多 tick 回读和内部提交。
- 错例会被 punishment 纠正, near 表达会得到部分奖励, 干扰候选会进入竞争 trace。
- 多 seed 长程测试通过: 117 次内部提交, 1920 tick, reference judge 一致率 1.0。
- LLM/教师可以作为外部教育者或裁判, 但当前证据链没有让它代替 AP 生成答案。

## 没证明什么

- 不是开放世界通用智能证明。
- 不是证明 AP 已经全面超过 Transformer/LLM。
- 不是证明 AP 已经摆脱所有先天规则和工程脚手架。
- 不是传统 NLP benchmark 的同尺度性能比较。
- 内部 commit trace 不是外部网络发送; 内部行动 drive 也不等同于真实 OS 控制。
- reference judge 是协议审计, 不是强外部语义智能。真实 LLM judge 默认关闭。
