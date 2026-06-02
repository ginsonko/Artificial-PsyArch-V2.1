# APV2.1 P1-L-20 不确定性克制与补证据 replay 小白展示设计

日期: 2026-06-01

## 目标

P1-L-20 的目标不是再改变 AP 的认知主链, 而是把 P1-L-19 已经通过的 teacher-off 过程整理成更适合小白观看的 replay:

- 看到证据足够时, AP 会写作、回读、内部提交。
- 看到/听到的信息冲突时, AP 会等待、回读、请求审计或补采样, 而不是把半确定草稿提交。
- 缺少关键模态证据时, AP 会尝试扩展采样, 而不是靠熟悉积木硬凑答案。
- 先冲突、后补证据的场景里, AP 前段克制, 新证据进入状态池后恢复写作、回读、提交。

## 哲学边界

P1-L-20 必须是只读展示层:

- 读取 P1-L-19 的真实 trace/frame。
- 不向 AP 写回状态池、奖惩、行动驱动力、教师提示或记忆。
- 不把展示页面里的情绪标签当成新的 AP 模块。
- 不新增任何会改变 P1-L-19 行为的硬规则。

页面里展示的 "犹豫"、"谨慎"、"安心"、"闭合感" 等词, 只是对已有认知感受通道组合的可视化解释:

- uncertainty/evidence_gap 高, grasp 低: 小白解释为犹豫、补证据倾向。
- dissonance/pressure 高: 小白解释为违和、紧张或不放心。
- grasp/correctness 高, uncertainty 低: 小白解释为把握提高、可以闭合。
- surprise 高: 小白解释为新证据进入或眼前状态发生变化。

这些解释不会参与 AP 下一 tick 的行动竞争。

## 展示结构

P1-L-20 输出一个综合页面:

1. 顶部结论卡: PASS、teacher-off 边界、清楚例提交、模糊例未提交、缺证据例未提交、补证据后提交。
2. 小白版实验说明: 解释这不是让 AP 永远保守, 而是证明 "把握不足时不提交" 也是开放世界能力。
3. 四个故事章节:
   - 清楚证据: 黄色苹果在左边。
   - 视觉/听觉冲突: 黄色苹果 vs 黄色香蕉。
   - 缺音频证据: 只有遮挡视觉。
   - 冲突后解决: 绿色苹果在右边。
4. 连续 tick replay:
   - 左侧展示当前草稿、选中行动、为什么这个 tick 没有或已经提交。
   - 中间展示状态场/能量条。
   - 右侧展示情绪与认知感受面板, 包括 uncertainty、grasp、dissonance、pressure、surprise、evidence_gap。
5. 关键帧索引:
   - 证据清楚开始写。
   - 清楚例 commit。
   - 模糊冲突开始克制。
   - 缺音频开始补采样。
   - 冲突后新证据进入。
   - 解决后 commit。
6. 诚实边界:
   - 这仍是受控实验, 不是证明真实摄像头/麦克风/桌面控制已完成。
   - llm_think 是行动候选/接口占位, 不是把答案从 LLM 写回 AP。
   - 小白情绪标签是展示解释, 不是独立认知模块。

## 验收标准

- P1-L-20 source artifact 必须来自 P1-L-19, 且 P1-L-19 summary.passed 为 true。
- P1-L-20 标记 display_only=true, cognition_feedback=none。
- teacher-off counts 必须仍为 action_bias=0, state_items=0, feedback=0。
- replay frames 必须覆盖四类证据:
  - clear_commit
  - ambiguous_restraint
  - missing_evidence_restraint
  - evidence_request_or_resample
  - resolved_after_restraint
  - final_commit
- 情绪/认知感受面板必须包含 uncertainty、grasp、dissonance、pressure、surprise、evidence_gap。
- 输出 HTML/Markdown/JSON/PNG/最终报告, 且无 API key、无乱码替换符、无已知坏编码标记。

## 和长期开放世界目标的关系

P1-L-20 不证明 AP 已经能处理真实开放世界, 但它把一个关键能力讲清楚:

当证据不够时, AP 不只是 "答错" 或 "停机", 而是可以把不确定性、违和感、把握感、压力、补证据行动放在同一个状态场里竞争。这样的设计更接近开放世界桌宠/软沙箱应用中需要的行为: 能做就做, 不确定时先看、先听、先回读、先请求审计, 而不是强行发送。
