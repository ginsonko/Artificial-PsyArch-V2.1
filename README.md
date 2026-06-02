# Artificial PsyArch V2.1 / APV2.1

APV2.1 is a research prototype for a full-stack cognitive architecture. This repository is a temporary review package prepared for technical friends, embodied-AI engineers, and AI-assisted code reviewers who need to understand the current development state quickly.

This project is **not open source**. The repository is shared only for private review, local testing, and technical discussion under the temporary review license in [LICENSE](LICENSE).

## One-Sentence Summary

APV2.1 explores **Endogenous Cognitivism**: cognitive ability can emerge from an internal information-flow structure instead of depending only on neural-network parameter training or hand-written symbolic rules.

AP is not a Transformer, not a neural network, not an expert system, and not a pure if-else rule engine. It is a white-box cognitive runtime built around state fields, attention, memory, cognitive feelings, action selection, and reward/punishment feedback.

## What To Open First

The fastest way to inspect the current state is to open these local HTML reports after cloning:

1. Beginner public overview:
   `experiments/public4_apv21_beginner_evidence_showcase/APV21_Public4_beginner_evidence_showcase.html`

2. Interruption, inattention, and recovery:
   `experiments/public5_apv21_interruption_inattention_showcase/APV21_Public5_interruption_inattention_showcase.html`

3. Long replay with state-field panels:
   `experiments/p1l18_long_evidence_replay_showcase/APV21_P1L18_long_evidence_replay_showcase.html`

4. Uncertainty restraint and evidence-seeking replay:
   `experiments/p1l20_uncertainty_restraint_replay_showcase/APV21_P1L20_uncertainty_restraint_replay_showcase.html`

5. Latest elementary-math retention evidence:
   `experiments/math20_two_digit_divisor_random_retention/APV21_Math20_two_digit_divisor_random_retention.html`

6. Long attention-capture gradient:
   `experiments/p1j22_long_attention_gradient/APV21_long_attention_gradient_player.html`

7. Humanlike evidence showcase:
   `experiments/public2_apv21_humanlike_evidence_showcase/APV21_Public2_humanlike_evidence_showcase.html`

More entry points are listed in [EXPERIMENT_INDEX.md](EXPERIMENT_INDEX.md).

## Current Capability Snapshot

APV2.1 currently demonstrates these prototype abilities in controlled experiments:

- Visual focus movement and attention selection.
- Inattention to familiar background input and capture by surprising or highly incongruent input.
- State-pool based "imagined" or reconstructed visual/audio panels.
- Short-term echo, unfinished-thought bias, interruption recovery, and task continuation.
- Multimodal building-block generalization, including color/object/text combinations such as learning red apple and yellow banana style materials, then composing unseen combinations.
- Draft writing, rereading, local revision, satisfaction/commit logic, and teacher-off retention.
- External education protocol with strong scaffold, weak scaffold, feedback-only, teacher-off, and cold-retest phases.
- Open uncertainty restraint: when evidence is insufficient, AP can wait, reread, recall, or request more evidence instead of forcing a commit.
- Elementary mathematics learning experiments from digit/quantity/sequence blocks through addition, subtraction, multiplication, and long division.
- Skill experience packages that accumulate process traces, feedback curves, and reusable skill evidence without turning into answer tables.

The strongest recent math result is Math-20: two-digit-divisor long-division random retention. It uses Math-19 experience, then runs a 120-question random stream. The latest local report recorded final correctness for all 120 questions, improving first-correct rate across rounds while reducing revisions. This should be read as controlled prototype evidence, not as a claim that all school math is solved.

## Why This Is Not A Pure Rule System

APV2.1 does use code, thresholds, and experiment scripts. That is normal for any prototype. The important distinction is where task behavior comes from.

In a pure rule system, the system says: "if this exact input appears, execute this exact answer."

APV2.1 instead tries to expose information as first-class state-field material:

- sensory items,
- text items,
- action candidates,
- action parameters,
- action feedback,
- rewards and punishments,
- cognitive feelings,
- emotional modulation,
- short-term memory traces,
- successor expectations,
- imagined/virtual evidence,
- and teacher-provided hints when teaching is enabled.

These items compete in a shared cognitive field. Actions are selected through soft drive, predicted consequence, recent fatigue, learned feedback, and current state-field pressure. Teacher signals are designed as temporary bias, not as direct execution.

The important tests are therefore not "did the script compute an answer?" but:

- Does the same mechanism transfer to new prompts?
- Does performance improve with experience?
- Can the teacher be weakened and switched off?
- Does AP revise before commit when its own process feels inconsistent?
- Does post-feedback punishment trigger rerun without handing over the answer?
- Can the state-field explanation show what evidence caused the decision?

If an automated reviewer concludes "this is only a rule sandbox or feedback toy", read section 16 of [APV21_FULL_PROJECT_GUIDE_FOR_AI.md](APV21_FULL_PROJECT_GUIDE_FOR_AI.md). It explains which parts of that criticism are fair, and why action primitives, feature channels, and feedback-shaped memory are not the same as a hard-coded answer table.

## Why This Is Not A Neural Network

APV2.1 does not train a large parameter matrix. It does not rely on backpropagation, gradient descent, Transformer attention weights, or internet-scale corpora.

Instead, it uses explicit runtime objects and event traces:

- symbolic atoms or SA-like state items,
- dual real/virtual energy,
- B/C style recall and successor prediction,
- state-pool competition,
- temporal applicability weighting,
- short-term working-memory bias,
- action consequence memory,
- education interventions,
- and feedback-shaped skill packages.

That is why a small controlled skill can be taught with very little data. A Transformer often needs many examples in pretraining or fine-tuning to learn robust vertical arithmetic. APV2.1 tries to teach reusable process bricks: digit recognition, quantity sense, carry/borrow, place value, partial product, quotient trial, remainder boundary, reread, reverse check, and commit. Once these bricks are available, longer procedures can be assembled through process traces and feedback rather than memorizing every problem-answer pair.

## Endogenous Cognitivism

The project currently uses the term **Endogenous Cognitivism** / **内生认知主义** for its theoretical direction.

The claim is not "rules are unnecessary" and not "data is unnecessary." The claim is:

> Cognitive ability does not have to be fully injected from outside as neural-network parameters or symbolic rules. A large part of cognition can emerge endogenously from the structure of information flow: perception, state-field competition, expectation, feeling, action, feedback, memory, and self-revision.

In APV2.1, a teacher may provide examples, rewards, punishments, and soft action hints. But the teacher is outside the AP core. The AP core still has to consume the hints as ordinary state-field material, select actions through its own drive system, observe feedback, and preserve useful experience.

## Architecture At A Glance

Important source areas:

- `channels/`: modality and cognitive-feeling channels.
- `core/state_pool/`: real/virtual energy state pool and views.
- `core/attention/`: attention selection.
- `core/action/`: action registry, planner, parameter memory, consequence evaluation, text/focus actuators, safety gate.
- `core/emotion/`: emotional state and modulation.
- `core/runtime/`: runtime engine and budget control.
- `memory/`: memory store, short-term memory, echo, focus successor bias, persistence, retrieval.
- `education/`: external teacher and skill scaffold protocol.
- `sensors/`: current and legacy sensor bridges.
- `observatory/`: render model and white-box observation surfaces.
- `experiments/`: controlled experiments and generated report assets.
- `tests/`: regression tests.

Legacy code in `legacy_apv2/` is preserved as a compatibility/reference layer. It is not the semantic center of APV2.1.

## Education And Skill Scaffolding

The education system is intentionally external. It can provide:

- state items,
- soft action-bias deltas,
- reward/punishment/correctness feedback,
- and sometimes parameterized action hints.

It should not directly rewrite AP memory as an answer table, directly execute actions, or secretly pass final answers in teacher-off tests.

The standard fade path is:

```text
demonstrate
-> strong scaffold
-> weak scaffold
-> feedback only
-> teacher off
-> cold retest
```

The key APV2.1 claim is not that a teacher can force an answer. The key claim is that after enough building blocks are learned, AP can often continue with the teacher off by recalling process traces, cognitive feelings, and action consequences.

See [EDUCATION_PROTOCOL.md](EDUCATION_PROTOCOL.md) for protocol details and examples.

## Elementary Math Evidence

The math chain currently includes:

- Math-0: digit, quantity, sequence blocks.
- Math-1 to Math-3: single-digit and ten-within addition/subtraction with persistence.
- Math-4 to Math-8: carry/borrow and multi-digit vertical addition/subtraction.
- Math-9 to Math-13: multiplication table bricks, partial products, place-value shift, and two-/three-digit multiplication.
- Math-14 to Math-20: division prebricks, one-digit divisor long division, zero quotient, trial adjustment, two-digit divisors, and random retention.

The latest experience package is:

`experiments/math20_two_digit_divisor_random_retention/math20_skill_experience_package_v20.json`

It is not an answer table. It stores process events, feedback events, revision evidence, and summary curves. See [SKILL_PACKAGES.md](SKILL_PACKAGES.md).

## Run A Quick Check

From the repository root:

```powershell
python scripts\run_math20_two_digit_divisor_random_retention.py
python -m pytest -q tests\test_math20_two_digit_divisor_random_retention.py
python scripts\verify_release_package.py
```

For a broader math regression:

```powershell
python -m pytest -q tests\test_math0_digit_quantity_sequence_blocks.py tests\test_math1_single_digit_add_sub_persistence.py tests\test_math2_random_feedback_revision_accumulation.py tests\test_math3_ten_within_random_retention.py tests\test_math4_carry_borrow_process_bridge.py tests\test_math5_vertical_two_digit_add_sub.py tests\test_math6_two_digit_vertical_random_retention.py tests\test_math7_multi_digit_vertical_add_sub.py tests\test_math8_multi_digit_random_retention.py tests\test_math9_multiplication_bricks.py tests\test_math10_two_digit_vertical_multiplication.py tests\test_math11_two_digit_multiplication_random_retention.py tests\test_math12_three_by_two_vertical_multiplication.py tests\test_math13_three_by_two_random_retention.py tests\test_math14_division_prebricks.py tests\test_math15_one_digit_vertical_division.py tests\test_math16_one_digit_division_random_retention.py tests\test_math17_zero_quotient_long_division.py tests\test_math18_two_digit_divisor_trial_adjust.py tests\test_math19_two_digit_divisor_vertical_division.py tests\test_math20_two_digit_divisor_random_retention.py
```

Some historical docs mention a legacy `audioop` deprecation warning from old hearing-sensor reference code. That warning is not a Math-20 failure.

## LLM Teacher Configuration

No real API key is included in this release package.

Optional LLM teacher configuration is environment-variable based:

```powershell
$env:APV21_LLM_TEACHER_BASE_URL="https://api.example.invalid/v1"
$env:APV21_LLM_TEACHER_API_KEY="redacted-local-review-key"
$env:APV21_LLM_TEACHER_MODEL="model-name"
```

For review, most included experiments use deterministic fake teachers or teacher-off probes and do not need an LLM key.

## Current Limits

Please do not over-read the prototype.

APV2.1 is not yet a complete open-world embodied agent. It has not yet completed long-duration real desktop/camera/microphone control tests. It has not solved all elementary math topics such as word problems, fractions, decimals, unit conversion, geometry, and arbitrary real-world problem interpretation. It is also not a replacement for large language models.

The current evidence supports a more bounded statement:

> APV2.1 has a working prototype of white-box cognitive learning loops: controlled multimodal perception, state-field attention, cognitive feelings, memory, action feedback, teacher fading, teacher-off retention, local self-revision, and elementary arithmetic process learning.

The next stage is to connect the prototype to more open environments, such as desktop-pet / soft-sandbox applications, controlled camera/microphone streams, and embodied-AI task loops.

## License

This repository is shared under a strict temporary review license. See [LICENSE](LICENSE), [NOTICE.md](NOTICE.md), and [SECURITY_AND_PRIVACY.md](SECURITY_AND_PRIVACY.md).

Short version:

- You may inspect and run locally for private review.
- You may not redistribute, publish mirrors, sell, commercialize, deploy derivatives, train/fine-tune/distill models on it, or extract datasets/skill packages for other projects without written permission.
- This is not an open-source license.
