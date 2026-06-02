# Public-3 APV2.1 积木泛化公开展示页设计

日期: 2026-05-31

## 1. 本轮目标

Public-2 已经把 LongRun-2/3/4/5 的拟人认知证据整理成“APV2.1 拟人认知证据总展板”。但最近 P1-L-2 到 P1-L-6 又补出了一条非常适合面向路人讲清楚的证据链:

1. 先教可复用“积木”;
2. 测试从未直接教过的组合;
3. 加入视觉干扰、错例、近似语义、多任务;
4. 做长程随机压力测试;
5. 做多 seed 稳定性和事后裁判一致性。

Public-3 的目标是把这条链讲成一份“没有任何 AP 背景的人也能看懂”的公开展示页:

- 我们在干什么;
- 为什么要这样设计实验;
- 它到底学过什么;
- 它没有被直接教过什么;
- bot 最终发了什么;
- 中间有哪些像人细节;
- 结果证明了什么;
- 结果没有证明什么;
- 这和 Transformer / LLM / 纯规则系统有什么关系。

## 2. 设计哲学

### 2.1 Public-3 是只读报告, 不反馈 AP

Public-3 只能读取 P1-L-2/3/4/5/6 已生成 JSON, 生成 HTML / Markdown / PNG / SVG 报告。它不写回:

- AP runtime;
- 状态池;
- 记忆;
- 行动器;
- 教师系统;
- planner;
- LLM teacher。

产物中必须记录:

`cognition_feedback = none`

### 2.2 不损伤 AP 设计哲学

报告必须保留以下基线:

- `1 tick ~= 0.1s`, 拟人行为看多 tick 趋势, 不看单 tick 反射;
- 所有 SA 都是一等公民;
- 行动、感受、反馈、外界输入、内源想法都可以进入统一状态场;
- C* virtual energy 表示预测强烈度/把握, 不是发生次数;
- LLM/教师在 P1-L 中是外部教育者/裁判, 不是 AP core;
- 教师可以提示、演示、奖励、惩罚, 但不能替 AP 写答案;
- 真实 LLM judge 默认关闭, 只作为可选 post-output 裁判。

### 2.3 面向路人的叙事

Public-3 不能一上来讲大量术语。它应先用生活类比:

- “像教小孩认颜色、物体、位置”;
- “先教红色、苹果、在左边, 再看它能不能组合出红色苹果在左边”;
- “老师不能提前告诉完整答案, 只能在孩子答完后批改”;
- “有时候答得不标准但意思接近, 给部分奖励”;
- “答错会被惩罚, retry 能改回来”;
- “换几套随机题还稳定, 说明不是单个漂亮样本”。

然后再给研究解释:

- 这不是开放世界语言模型;
- 这是受控课程下的组合泛化与反馈塑形证据;
- 核心证明对象是 AP 的行动闭环和后天学习协议, 不是 LLM 的语言能力。

## 3. 页面结构

### 3.1 第一屏

标题:

`APV2.1 从积木教学到多 seed 泛化稳定`

副标题:

`一份给路人看的白箱学习实验报告`

关键指标卡:

- 已教积木数量;
- P1-L-2 未见组合: `黄色苹果`;
- P1-L-3 复杂组合数: 4;
- P1-L-5 长程 trial: 39 / 635 tick;
- P1-L-6 多 seed trial: 117 / 1920 tick / 一致率 1.0。

### 3.2 我们到底在做什么

小白解释:

AP 不是先背完整答案, 而是先学颜色、物体、位置和写作节奏这些积木。测试时不给完整答案, 看它能否在连续 tick 里写、停、回读、提交, 再从奖励/惩罚中调整。

研究解释:

这是对 AP 教育协议、状态场、行动闭环、反馈塑形和组合泛化雏形的受控实验, 不等同于开放世界 NLP benchmark。

### 3.3 学习阶梯

五级证据:

1. P1-L-2: 单个未见组合;
2. P1-L-3: 多积木、多 episode;
3. P1-L-4: 错例、近似语义、视觉干扰、多任务;
4. P1-L-5: 长程随机压力测试;
5. P1-L-6: 多 seed 稳定性与事后裁判。

每级都要写:

- 目的;
- 教过什么;
- 没教过什么;
- bot 提交了什么;
- 像人细节;
- 结果;
- 边界。

### 3.4 证据时间线

生成一张 SVG:

`教积木 -> 未见组合 -> 干扰/犯错 -> 长程随机 -> 多 seed 裁判`

要求:

- 纯展示资产;
- 不参与 AP cognition;
- 中文不乱码;
- 能在 HTML/Markdown 中直接打开。

### 3.5 bot 最终发送内容

展示:

- P1-L-2: `黄色苹果`;
- P1-L-3: `红色苹果`, `蓝色杯子在右边`, `绿色小球在左边`, `黄色香蕉在右边`;
- P1-L-4: 错例 `蓝色苹果` -> retry `红色苹果`, near `在右边蓝色杯子`;
- P1-L-5: 前 18 个内部提交;
- P1-L-6: 多 seed 聚合分布与前 12 个裁判样例。

必须标注:

这些是 `TextActionActuator` 内部 commit trace, 不是外部网络发送。

### 3.6 FAQ

问题必须包含:

- AP 是什么?
- 它是不是 Transformer?
- 它是不是纯规则系统?
- 这里有没有用 LLM 代写?
- 为什么说有泛化?
- 为什么这不是最终 AGI 证明?
- 为什么不用传统 benchmark 直接比较?
- 这套实验最强的证据是什么?
- 这套实验最薄弱的地方是什么?

## 4. 验收条件

Public-3 通过条件:

- P1-L-2 到 P1-L-6 源 JSON 都存在且 passed;
- `cognition_feedback = none`;
- 输出 JSON/HTML/Markdown/SVG/PNG;
- HTML 和 Markdown 包含“小白解释”“研究解释”“证明了什么”“没证明什么”“不是 Transformer”“不是纯规则系统”“LLM 没有代写”“受控课程泛化”;
- 展示 bot 最终内部提交;
- 展示 P1-L-6 多 seed 117 trial / 1920 tick / 一致率 1.0;
- 不包含 `sk-` 或用户给过的 key 前缀;
- 无乱码标记;
- PNG 为 1280x720 RGB;
- 不修改 P1-L 源实验。

## 5. 预期文件

新增:

- `experiments/public3_apv21_learning_generalization_showcase.py`
- `scripts/run_public3_apv21_learning_generalization_showcase.py`
- `tests/test_public3_apv21_learning_generalization_showcase.py`
- `experiments/public3_apv21_learning_generalization_showcase/APV21_Public3_learning_generalization_showcase.html`
- `experiments/public3_apv21_learning_generalization_showcase/APV21_Public3_learning_generalization_showcase.md`
- `experiments/public3_apv21_learning_generalization_showcase/public3_learning_timeline.svg`
- `experiments/public3_apv21_learning_generalization_showcase/APV21_Public3_summary.png`
- `experiments/public3_apv21_learning_generalization_showcase/public3_apv21_learning_generalization_latest.json`

