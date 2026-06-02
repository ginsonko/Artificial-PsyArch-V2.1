# APV2.1 P1-J-21 不注意抢占连续证据播放器落地报告

日期: 2026-05-30

## 结果

P1-J-21 已将 P1-J-20 的真实连续 tick 结果蒸馏成一个可播放证据页。

页面路径:

```text
experiments\p1j21_attention_capture_evidence_player\APV21_attention_capture_evidence_player.html
```

它展示的是:

- 稳定熟悉输入下 alpha 思路仍可见;
- capture 阶段 gaze 进入 left 与 right 异常区域;
- quiet 阶段通过 `unfinished_soft_recovery` 接回 alpha;
- `move_gaze_to` 是带视觉参数的行动, 参数反馈可见;
- 播放器只读实验产物, `cognition_feedback=none`。

## 关键指标

```json
{
  "stable_move_drive": 1.0418,
  "capture_move_drive": 1.4023,
  "stable_motion": 0.0,
  "capture_motion": 0.7618,
  "stable_valid_move_distance": 0.34,
  "capture_valid_move_distance": 0.9807,
  "capture_zones": [
    "center",
    "left",
    "right"
  ],
  "quiet_recall_modes": [
    "unfinished_soft_recovery"
  ],
  "parameter_feedback_ticks": [
    1,
    2,
    3,
    4,
    5,
    6,
    7,
    8,
    9,
    10,
    11,
    12,
    13
  ]
}
```

## 验收条件

| 条件 | 结果 |
| --- | --- |
| `source_p1j20_passed` | 通过 |
| `frame_count_matches_ticks` | 通过 |
| `phase_sequence_visible` | 通过 |
| `gaze_path_shows_capture` | 通过 |
| `alpha_recovery_visible` | 通过 |
| `parameter_feedback_visible` | 通过 |
| `observatory_read_only` | 通过 |
| `distilled_frames_have_visual_objects` | 通过 |
| `audio_sources_are_state_pool` | 通过 |
| `html_player_created` | 通过 |

## 边界

播放器没有新跑认知、没有把观测台画面写回状态池, 只是读取 P1-J-20 的结果和 render_model 做可视化。
