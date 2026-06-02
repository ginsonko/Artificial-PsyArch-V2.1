# APV2.1 P1-J-22 长场景不注意与注意抢占梯度实验落地报告

日期: 2026-05-30

## 结果

P1-J-22 已生成 300 tick 长场景证据，约 30.0 秒。这个实验不是测试单 tick 反射，而是按 APV2.1 的拟人时间尺度观察阶段窗口趋势。

HTML 播放器:

```text
experiments\p1j22_long_attention_gradient\APV21_long_attention_gradient_player.html
```

## 验收条件

| 条件 | 结果 |
| --- | --- |
| `long_scene_tick_count` | 通过 |
| `humanlike_duration_seconds` | 通过 |
| `stable_not_overcaptured` | 通过 |
| `anomaly_gradient_present` | 通过 |
| `strong_capture_visible` | 通过 |
| `quiet_recovery_visible` | 通过 |
| `parameter_feedback_accumulates` | 通过 |
| `player_created` | 通过 |
| `observatory_read_only` | 通过 |
| `sampled_frames_created` | 通过 |

## 阶段统计

```json
{
  "build": {
    "tick_count": 20,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 0.2482,
    "max_move_drive": 1.0424,
    "avg_motion": 0.0,
    "max_motion": 0.0,
    "valid_move_distance": 0.0354,
    "side_gaze_rate": 0.0,
    "recall_modes": [
      "no_param_recent_context",
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 20
  },
  "stable_long": {
    "tick_count": 60,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 0.0,
    "max_move_drive": 0.0,
    "avg_motion": 0.0,
    "max_motion": 0.0,
    "valid_move_distance": 0.0,
    "side_gaze_rate": 0.0,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 60
  },
  "weak_anomaly": {
    "tick_count": 40,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 1.2934,
    "max_move_drive": 1.8,
    "avg_motion": 0.018,
    "max_motion": 0.0812,
    "valid_move_distance": 8.5316,
    "side_gaze_rate": 0.675,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 53
  },
  "quiet_after_weak": {
    "tick_count": 30,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 0.1009,
    "max_move_drive": 1.8,
    "avg_motion": 0.0004,
    "max_motion": 0.0126,
    "valid_move_distance": 0.2934,
    "side_gaze_rate": 0.0333,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 31
  },
  "medium_anomaly": {
    "tick_count": 50,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 1.5034,
    "max_move_drive": 1.8,
    "avg_motion": 0.0107,
    "max_motion": 0.0126,
    "valid_move_distance": 9.3875,
    "side_gaze_rate": 0.68,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 66
  },
  "quiet_after_medium": {
    "tick_count": 30,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 0.06,
    "max_move_drive": 1.8,
    "avg_motion": 0.0004,
    "max_motion": 0.0124,
    "valid_move_distance": 0.3012,
    "side_gaze_rate": 0.0,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 31
  },
  "strong_anomaly": {
    "tick_count": 40,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 1.6951,
    "max_move_drive": 1.8,
    "avg_motion": 0.0421,
    "max_motion": 0.1562,
    "valid_move_distance": 17.0869,
    "side_gaze_rate": 0.675,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 53
  },
  "final_quiet": {
    "tick_count": 30,
    "alpha_visible_rate": 1.0,
    "avg_move_drive": 0.06,
    "max_move_drive": 1.8,
    "avg_motion": 0.0013,
    "max_motion": 0.0376,
    "valid_move_distance": 0.4035,
    "side_gaze_rate": 0.0,
    "recall_modes": [
      "unfinished_soft_recovery"
    ],
    "parameter_feedback_total": 30
  }
}
```

## 理论边界

播放器只读取实验产物，`cognition_feedback=none`。它不会把观察结果写回 AP runtime、状态池、记忆或行动器，所以证据展示不会反向污染认知过程。
