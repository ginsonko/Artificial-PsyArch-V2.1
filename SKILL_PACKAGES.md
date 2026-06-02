# Skill Experience Packages

APV2.1 skill packages are not pretrained neural weights and not answer tables. They are explicit experience bundles containing process traces, feedback, revision evidence, and mastery summaries.

The latest included package is:

`experiments/math20_two_digit_divisor_random_retention/math20_skill_experience_package_v20.json`

## What A Skill Package Contains

A math package may contain:

- practice events,
- vertical-step events,
- trial-adjust events,
- multiply-back events,
- partial-subtraction events,
- reverse-check events,
- remainder-boundary events,
- local recompute events,
- revision events,
- reward and punishment feedback,
- process-stability samples,
- retention round summaries,
- and a mastery summary.

It should not contain:

- a problem-answer lookup table,
- hidden final-answer payloads,
- a teacher answer injection map,
- or a domain solver disguised as memory.

## Current Math Skill Chain

| Stage | Skill |
| --- | --- |
| Math-0 | digit / quantity / sequence blocks |
| Math-1 | single-digit add/sub persistence |
| Math-2 | random feedback, revision, cumulative experience |
| Math-3 | ten-within random retention |
| Math-4 | carry and borrow bridge |
| Math-5 | two-digit vertical add/sub |
| Math-6 | two-digit vertical random retention |
| Math-7 | multi-digit vertical add/sub |
| Math-8 | multi-digit random retention |
| Math-9 | multiplication table and multiplication bricks |
| Math-10 | two-digit vertical multiplication |
| Math-11 | two-digit multiplication random retention |
| Math-12 | three-by-two vertical multiplication |
| Math-13 | three-by-two multiplication random retention |
| Math-14 | division prebricks |
| Math-15 | one-digit divisor vertical division |
| Math-16 | one-digit division random retention |
| Math-17 | zero-quotient long division |
| Math-18 | two-digit divisor trial adjustment |
| Math-19 | two-digit divisor vertical division |
| Math-20 | two-digit divisor random retention |

## How To Inspect

Open:

`experiments/math20_two_digit_divisor_random_retention/APV21_Math20_two_digit_divisor_random_retention.html`

Then inspect:

`experiments/math20_two_digit_divisor_random_retention/math20_skill_experience_package_v20.json`

Search for:

- `math20_vertical_retention_practice_events`,
- `math20_trial_adjust_events`,
- `math20_reverse_check_events`,
- `math20_feedback_events`,
- `math20_retention_round_summaries`,
- `soft_two_digit_divisor_vertical_retention_weight_not_hard_rule`.

## Why This Matters

If a future AP instance can load a skill package, it should not be receiving a list of answers. It should be receiving a set of reusable cognitive/action traces. In principle, different AP instances could exchange skill packages the way humans exchange worked examples, practice memory, and procedural habits.

This is still a prototype. The package format is expected to evolve as the open-world agent layer develops.

