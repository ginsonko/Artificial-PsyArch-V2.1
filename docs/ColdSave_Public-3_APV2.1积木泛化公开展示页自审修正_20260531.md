# Public-3 APV2.1 积木泛化公开展示页自审修正

日期: 2026-05-31

## 1. 风险: 写成宣传页, 夸大证明

风险成立。Public-3 面向路人, 很容易把“受控课程泛化雏形”写成“已经开放世界泛化”。

修正:

- 页面必须单独列“证明了什么”和“没证明什么”;
- 每个证据等级都写边界;
- 标注“受控课程泛化, 不是开放世界强语言能力”;
- 标注“内部 commit trace, 不是外部网络发送”;
- 标注“真实 LLM judge 默认关闭, 没有参与生成”。

## 2. 风险: 把教师/LLM 描述成 AP 的大脑

风险成立。P1-L 使用 fake LLM teacher 和可选真实 LLM judge, 路人可能误解为 LLM 在背后代写。

修正:

- FAQ 必须包含“这里有没有用 LLM 代写?”;
- 答案明确: 教师只做过程提示/事后评价, 不能把完整答案放进 action params;
- 展示 P1-L-2/3/4/5 的 `target not in teacher params` 类验收;
- P1-L-6 强调 judge 只在 AP commit 后评价。

## 3. 风险: 只讲故事, 不够经得住研究审查

风险成立。小白页不能牺牲证据结构。

修正:

- 每一段故事后放具体指标;
- 显示源 JSON/HTML artifact 链接;
- 显示多 seed 总数、tick 数、grade 分布、confusion matrix;
- 源数据来自已通过 JSON, Public-3 不重新计算 AP 行为;
- 测试必须检查关键数字和关键边界文本。

## 4. 风险: 页面太技术, 路人看不懂

风险成立。AP 术语多。

修正:

- 每段先“小白解释”, 再“研究解释”;
- 第一屏只讲“教小孩积木”的类比;
- AP/Bn/Cn/C* 等术语放在 FAQ 或研究解释里;
- 标题和卡片用自然语言。

## 5. 风险: 只读报告却无意影响 AP

Public-3 只读读取 JSON 并生成静态资产。必须保留:

`cognition_feedback = none`

测试检查:

- payload 顶层 `cognition_feedback` 为 `none`;
- 每个源产物如果有 `cognition_feedback`, 也必须为 `none` 或不存在;
- Public-3 不调用任何 AP runtime/planner/actuator。

## 6. 通过结论

设计通过。可以落地。

落地时要同时满足:

- 路人可读;
- 研究可审;
- 不夸大;
- 不损伤 AP 设计哲学;
- 不把 LLM 说成 AP core;
- 不泄露 key。

