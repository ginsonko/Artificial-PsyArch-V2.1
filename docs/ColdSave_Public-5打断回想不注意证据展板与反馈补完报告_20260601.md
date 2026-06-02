# ColdSave: Public-5 打断回想、不注意稳定与提交闭合证据展板补完报告

日期: 2026-06-01

性质: 设计 -> 审查完善 -> 落地 -> 验收测试 -> 最终汇总报告

## 1. 背景

用户指出 P1-L-12 / P1-L-13 虽然已有实验页、JSON、Markdown、PNG 和测试结果, 但这次不像之前 Public / LongRun 那样形成足够面向小白的展示页与详细反馈文件。

复查结论: 用户判断是正确的。P1-L-12 / P1-L-13 的基础页面更偏工程 trace, 能看验证结果, 但没有把以下问题用公共展示方式讲清楚:

- bot 最终提交了什么。
- 中间有哪些拟人细节。
- 熟悉背景为什么看得到但不抢注意。
- teacher-off 到底关闭了什么。
- commit 为什么要清空文本框。
- 这和 Transformer / 普通 LLM 有什么能力形态差异。
- 当前证据能证明什么, 又不能证明什么。

因此补做 Public-5, 作为 P1-L-12 / P1-L-13 的只读证据展板。

## 2. 设计

Public-5 的定位是展示/反馈层, 不是新的 AP 认知模块。

输入证据:

- `experiments/p1l12_interruption_recall_teacher_off/p1l12_interruption_recall_teacher_off_latest.json`
- `experiments/p1l13_multitask_inattention_stability/p1l13_multitask_inattention_stability_latest.json`

输出产物:

- HTML 展示页。
- Markdown 展示报告。
- 结构化 JSON 摘要。
- 1280x720 PNG 摘要图。

核心展示问题:

```text
AP 能不能像人一样:
写到一半被打断
-> 处理眼前突发事件
-> 熟悉背景不抢注意
-> 安静后无参回想刚才没写完的事
-> 回读草稿
-> 修正手滑
-> 最后只提交一次
-> 提交后文本框清空, 已发送内容进入短期记忆
```

## 3. 哲学审查

Public-5 不改变 AP 主链:

- 不运行 AP。
- 不写入状态池。
- 不产生 Bn/Cn/C*。
- 不添加教师 action_bias。
- 不添加教师 state_items。
- 不添加教师 feedback。
- 不修改 P1-L-12 / P1-L-13 的实验逻辑。

Public-5 只读取已通过的 JSON 结果, 做人类可读的证据整理。因此它不会损伤以下哲学基线:

- 所有 SA 仍是一等公民。
- 未完成想法仍是短期记忆软偏置, 不是隐藏任务队列。
- teacher-off 必须没有实时教师扶持。
- 熟悉背景不是被屏蔽, 而是低认知压输入在竞争中自然变弱。
- commit 清空不是硬 veto, 而是行动后果改变外界可见状态。
- `text_commit` 仍是内部草稿闭合 trace, 不是现实网络发送。

## 4. 落地内容

新增文件:

- `experiments/public5_apv21_interruption_inattention_showcase.py`
- `scripts/run_public5_apv21_interruption_inattention_showcase.py`
- `tests/test_public5_apv21_interruption_inattention_showcase.py`
- `docs/ColdSave_Public-5打断回想不注意证据展板与反馈补完报告_20260601.md`

生成文件:

- `experiments/public5_apv21_interruption_inattention_showcase/public5_apv21_interruption_inattention_showcase_latest.json`
- `experiments/public5_apv21_interruption_inattention_showcase/APV21_Public5_interruption_inattention_showcase.html`
- `experiments/public5_apv21_interruption_inattention_showcase/APV21_Public5_interruption_inattention_showcase.md`
- `experiments/public5_apv21_interruption_inattention_showcase/APV21_Public5_summary.png`

Public-5 展示的六类核心证据:

1. 写到一半被打断, 安静后能想回来。
2. 熟悉背景看得到, 但不抢注意。
3. teacher-off 阶段没有老师扶着走。
4. 出现手滑后, 通过回读和局部替换修正。
5. 提交后文本框清空, 已发送内容进短期记忆。
6. 审计阻止“先错发再重写”的假通过。

## 5. 验收结果

生成命令:

```powershell
python scripts\run_public5_apv21_interruption_inattention_showcase.py
```

结果:

- `passed: true`
- P1-L-12 最终提交: `黄色香蕉在右边`, commit tick `[45]`
- P1-L-13 最终提交: `黄色香蕉在右边`, commit tick `[54]`
- P1-L-13 熟悉背景抢注意 tick: `[]`
- P1-L-13 突发注意 tick: `[6..33]`
- P1-L-13 回想 tick: `[35..54]`
- P1-L-12 / P1-L-13 过早提交 tick 均为 `[]`
- commit event 中 `visible_text_after=""`, `clear_after_commit=true`

编译命令:

```powershell
python -m py_compile experiments\public5_apv21_interruption_inattention_showcase.py tests\test_public5_apv21_interruption_inattention_showcase.py scripts\run_public5_apv21_interruption_inattention_showcase.py
```

结果: 通过。

测试命令:

```powershell
python -m pytest -q tests\test_public5_apv21_interruption_inattention_showcase.py
```

结果:

```text
4 passed, 1 warning
```

warning 来源仍是 legacy `audioop` deprecation, 与本次展示补完无关。

## 6. 证据解释

对小白可以这样解释:

AP 不是只给出一句答案。这个实验展示的是一个连续过程: 它正在写一句话, 旁边熟悉背景没有抢走注意, 突发警示出现时注意力被拉走; 事情安静后, 它通过短期记忆想起刚才没写完, 回去继续写; 写错一处后, 它回读并局部替换; 最后草稿闭合才提交一次。提交后输入框清空, 已发送内容进入短期记忆。

对研究者可以这样解释:

P1-L-12 / P1-L-13 把 P1-J 注意抢占与不注意、短期记忆无参回想、P1-L teacher-off 修订、P1-G 草稿闭合满意度和 text actuator 行动后果语义连在一起。它证明的是受控实验中的“连续状态-行动-反馈闭环”雏形, 而不是开放世界通用智能。

## 7. 诚实边界

- 这仍是受控实验, 不是开放世界桌宠实测。
- `commit` 是内部草稿闭合 trace, 不是现实网络发送。
- 当前修订机会仍有受控 C* 代理成分, 后续需要更长更开放的数据验证。
- 不能宣称已经超过 Transformer; 更严谨的说法是 AP 与 Transformer 能力形态不同, AP 当前强在持续状态/行动/反馈白箱闭环。
- 还不能证明所有错法都能自动修好。

## 8. 下一步建议

短期最自然的下一步是 P1-L-14:

```text
更长多任务交错与多个未完成想法
-> 多个主线任务
-> 多次熟悉背景输入
-> 多次突发打断
-> 安静后根据短期记忆和状态场软偏置恢复合适主线
-> teacher-off 下仍能回读、修订、闭合
```

原因:

- P1-L-13 已经证明“一次主线被打断后恢复”。
- 桌宠/软沙箱开放世界中更常见的是多个任务来回交错。
- P1-L-14 可以继续检验未完成想法是不是软偏置, 而不是隐藏任务队列。

并行的后续方向:

- P1-L-15: 多种错法开放草稿修订长测, 覆盖少字、多字、顺序错、语义近似但不够好、多处局部冲突。
- P1-M-0: 桌宠软沙箱前置设计, 规划截图视觉、听觉、键鼠软沙箱、LLM 教师和安全边界。
