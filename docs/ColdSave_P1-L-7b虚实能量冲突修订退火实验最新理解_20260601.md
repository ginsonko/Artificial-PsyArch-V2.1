# P1-L-7b 虚实能量冲突修订退火实验最新理解

日期: 2026-06-01

## 1. 当前短期目标

短期目标是补完 P1-L-7 暴露出的短板:

```text
teacher off 后，AP 遇到新的局部手滑/错配，仍不能稳定独立回读、修订、再提交。
```

P1-L-7b 要把这个短板推进成一个更完整的教育退火实验:

```text
强辅助
-> 弱辅助
-> 只奖惩
-> 教师关闭
-> 新错例独立修订
-> 反例中避免乱改
```

目标不是证明开放世界语言能力已经成熟，而是证明:

```text
AP 可以在受控草稿场景中学习“回读后的虚实冲突图景 -> 修订行动 -> 更好反馈”的通用雏形。
```

## 2. 最新理论理解

### 2.1 开放世界没有固定标准答案

开放世界中，AP 不应依赖外部标准答案来决定文本是否正确。更合理的判断对象是:

```text
当前这样提交，预测后果如何？
如果先修成认知场里更强、更顺、更低违和的候选，再提交，预测后果是否更好？
```

这让修订从“答案匹配”变成“行动后果比较”。

### 2.2 不是高虚能量直接替换实能量

高虚能量只代表某个预测/想象候选在当前预算内获得了更强支持。它不能单独成为修改命令。

修改倾向应由整个认知场共同决定:

```text
当前是否刚刚查看/回读文本框
+ 当前文本框真实内容的实能量
+ C* / 历史召回形成的虚能量候选
+ 局部虚实冲突强度
+ 违和感、惊、低把握感、正确感、压力
+ 过去类似图景下修改/提交的奖惩后果
+ 当前行动器疲劳和短期上下文
```

因此，只有“回读文本框 + 局部冲突 + 认知感受 + 后果预测”共同出现时，修改行动才应获得高 drive。

### 2.3 泛化来自认知过程隐变量

P1-L-7b 的泛化不应主要来自具体字词，而应来自跨内容稳定存在的隐变量图景:

```text
看到当前文本
发现现实对象和预测候选不统一
产生违和/惊/低把握
回忆起类似情况下回读/替换能降低违和
执行带参数 replace
得到更好反馈
```

这使 AP 将来有机会在没见过的新错字、新句子、新位置上触发类似修订，而不是只记住“换 -> 欢”。

## 3. 现有系统是否足够承载

第一版不需要新增外置纠错系统。现有系统已经具备主要承载能力:

```text
state_field_items: Bn 主召回视图，允许文本、行动、感受、反馈一等进入认知场。
prediction_payload_items: C* 后继 payload，表达预测强度/把握/期待压力。
ActionOutcomeMemory: 奖惩后果塑形后续 action drive。
ActionParameterMemory: 已有 gaze 参数学习雏形，可扩展到 text_replace 参数。
SkillScaffoldController: 外部教师 soft bias / params / feedback 接口。
TextActionActuator: 已能产生 draft_state、reread、replace、commit 等事件。
```

需要补的是桥接和可见信息，不是新系统。

## 4. 当前实现缺口

### 4.1 mismatch 识别缺口

`TextActionActuator` 已能在 draft_state 中识别:

```text
token != expected_token
```

但 `ActionConsequencePlanner._output_mismatch_context` 主要只认 `write_mismatch`。这会导致 AP 自己的 `text_insert` 手滑没有稳定进入 output mismatch 压力链。

### 4.2 text_replace 参数学习缺口

`ActionParameterMemory` 目前主要支持 gaze 动作参数。它还没有学习:

```text
action::text_replace
span
new_text
from_token
expected/candidate token
replace 后反馈
```

因此它还不能学“在这种局部冲突状态下，这类 span/new_text 的修改更可能带来好后果”。

### 4.3 反馈粒度缺口

现有 ActionOutcomeMemory 主要以 action_id 聚合奖惩。它能学“commit 常常好 / reread 常常好 / replace 常常好”，但不够表达:

```text
在刚回读且 mismatch 未解决时，commit 风险更高；
在局部冲突清晰且 replace 后违和下降时，replace 更好。
```

第一版可以通过参数记忆和训练数据补足，不急着新建复杂上下文后果系统。

## 5. 需要暴露到状态池/trace 的信息

为让 Bn/Cn 和行动后果学习有材料，P1-L-7b 至少要暴露:

```text
text_action::draft_state
text_action::reread::<visible_text>
text_action::replace::<new_text>
text_action::commit::<visible_text>
```

以及局部冲突锚点:

```text
conflict_index
actual_token
candidate_token
actual_real_energy
candidate_virtual_energy
conflict_strength
source: reread_text_field / cstar_candidate / remembered_successor
```

认知感受:

```text
feeling::dissonance
feeling::surprise
feeling::low_grasp
feeling::correctness_drop
feeling::pressure
```

行动反馈:

```text
replace_resolved_conflict
replace_made_worse
commit_with_unresolved_conflict
commit_after_conflict_resolved
```

## 6. 教学标准

教学内容必须覆盖“过程”，不能只覆盖答案。

### 6.1 正例

教 AP:

```text
回读文本框
-> 发现局部冲突
-> 先不要急着提交
-> 尝试局部 replace
-> 违和下降后再 commit
```

### 6.2 泛化例

要变换:

```text
错字位置
错字 token
候选 token
句子模板
回读时机
```

避免 AP 只学会固定位置或固定字。

### 6.3 反例

必须加入:

```text
新词/专有名词/陌生组合但不应修改
没有回读文本框时不应修改
候选不明显时应继续回读或提交，而不是乱 replace
```

否则 AP 会学成“只要低把握就乱改”。

## 7. 落地边界

允许:

```text
扩展 mismatch 识别，让 insert 且 token != expected_token 也进入 output mismatch。
扩展 ActionParameterMemory，让 text_replace 的参数和反馈可被学习。
在实验中生成 conflict state_items 和 feedback items。
让教师通过现有接口给 soft bias、params 示范、奖惩。
```

不允许:

```text
新增 spell_checker / grammar_checker。
写 if text == 某错误 then 改成某答案。
让教师绕过 AP planner/actuator 直接改文本。
teacher off 后残留隐藏答案提示。
把高虚能量单独当成修改命令。
```

## 8. 验收结论边界

如果 P1-L-7b 通过，可以说:

```text
APV2.1 在受控草稿任务中初步证明了教育退火后的独立局部修订能力；
其修订倾向来自回读文本框后的虚实冲突、认知感受、行动后果学习和参数化修改经验。
```

不能说:

```text
AP 已经具备开放世界完整语言纠错能力；
AP 已经能无教师泛化到所有文本错误；
AP 已经超过 Transformer；
```

本轮是为后续桌宠/软沙箱真实草稿回复打基础。
