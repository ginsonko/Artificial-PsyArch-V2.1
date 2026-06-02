## PHASE1_MINIMAL Markers

This file records every place where APV2.1 currently uses a minimal bootstrapping implementation.

The rule from now on is simple:

- `PHASE1_MINIMAL` means "good enough to open the chain"
- it does not mean "approved as the long-term implementation"
- later phases should replace these parts with the stronger design instead of polishing them in place forever

You can search the repo with:

```bash
rg PHASE1_MINIMAL
```

### 1. Text sensor

File: `sensors/text/sensor.py`

Current minimal behavior:

1. regex token split only
2. fixed unit budget
3. no fatigue model
4. no phrase hierarchy inside sensor
5. no alignment hooks for later multimodal binding

Required stronger direction:

1. explicit raw unit / grouped unit / phrase candidate split
2. channel-aware fatigue and salience modulation
3. preserved positional and sequence metadata for replay and editing
4. future multimodal alignment hooks

### 2. SA registry

File: `core/cognition/sa_registry.py`

Current minimal behavior:

1. only simple dynamic phrase counting
2. no real multi-scale competition
3. no higher-order object handles
4. no learnable-object promotion boundary

Required stronger direction:

1. clear separation of raw stimulus units, competition results, high-order objects, and learnable handles
2. richer competition policies beyond phrase-length preference
3. hooks for later learned embedding promotion

### 3. State pool

File: `core/state_pool/state_pool.py`

Current minimal behavior:

1. dual-energy fields already exist, but update rules are still simple decay-plus-add
2. bootstrap uses a coarse virtual-energy heuristic
3. query and attention views use hand-tuned linear formulas
4. prediction trace, residual structure, and feeling projection are not formal submodules yet
5. (historical) tick hot-path used to scan the full pool every tick; this was a hard conflict with HDB-V2

Required stronger direction:

1. formal split into entry store, energy update, query view, attention view, feeling projection, prediction trace
2. principled real/virtual mismatch accounting
3. explicit memory-only recovery semantics instead of one scalar bootstrap rule
4. stronger audit trail for why energy changed
5. keep the tick hot-path fixed-budget: no full pool scans; prefer `R_state` multi-head fixed-budget readout

Update (2026-05-26):

1. tick hot-path full scans have been removed from `begin_tick()`
2. lazy decay is now applied via `last_updated_tick` (only on touch)
3. fixed-budget maintenance sampling exists via `maintenance_budget`
4. bounded caches exist: `recent_external`, `hot_anchor`, `prediction_slot`
5. fixed-budget `R_state` multi-head readout exists via `read_r_state()`

Still debt:

1. residual bucket semantics are still minimal
2. head_task_bias / reward-risk / delayed-importance heads are not yet formalized
3. attention modulation terms (feelings/time) are not yet explicitly decomposed & audited
### 4. Attention

File: `core/attention/selector.py`

Current minimal behavior:

1. one linear ranking formula
2. no explicit interrupt model
3. no focus continuation contract
4. no exogenous override / endogenous persistence arbitration

Required stronger direction:

1. separate focus selection, focus maintenance, fatigue, interruption, and replay continuation
2. tie attention transitions to slow-system continuity
3. give observatory-level explanations for focus shifts

### 5. Memory store

File: `memory/store/memory_store.py`

Current upgraded behavior:

1. explicit posting recall is present
2. bigram signal is present
3. hash-vector embedder is present
4. FAISS/HNSW ANN recall replaces full scans (no full traversal over all vectors)
4. successor prediction uses an explicit transition store instead of direct bucket adjacency
5. white-box `candidate_sources` and `score_breakdown` are present
6. bounded eviction now removes posting entries and vector copies (no silent index leaks)
7. a bounded query-vector cache + candidate cache now exists (revision-keyed, no full scans)

Required stronger direction:

1. explicit split between `Bn` retrieval and `Cn` successor retrieval
2. multi-track white-box retrieval
3. spacetime successor scoring instead of current direct transition linking
4. formal extension points for later learned similarity and learned transition signals
5. richer incremental caching: neighbor-row cache, spacetime cache, and per-head candidate caches (legacy HDB-V2)
6. ANN tombstone-aware maintenance policy: stable rebuild trigger thresholds + observability stats

### 6. Runtime orchestration

File: `core/runtime/engine.py`

Current upgraded behavior:

1. explicit stage order now exists for text ingress, recall, attention, slow continuation, feelings, time/rhythm, and action feedback
2. `process_multimodal_tick()` now accepts APV2.1-owned legacy vision/audio bridges
3. thought/inner-vision/inner-audio trace contracts now exist
4. the orchestration is still monolithic and not yet split into stable stage classes

Required stronger direction:

1. separate runtime stages into stable subcomponents
2. make slow-system query depend on richer focus memory structure, not only selected labels plus continuation rows
3. move time/rhythm/action into explicit stage interfaces with independent replay/test harnesses
4. reserve observatory trace contracts as fixed APIs

### 7. Current replacement priority

Recommended order for replacing `PHASE1_MINIMAL` sections:

1. `core/runtime/engine.py`
2. `core/attention/selector.py`
3. `core/state_pool/state_pool.py`
4. `core/cognition/sa_registry.py`
5. `sensors/text/sensor.py`
6. `sensors/vision/legacy_bridge.py` and `sensors/audio/legacy_bridge.py`

The reason for this updated order is that recall/prediction is no longer the weakest placeholder; the next biggest theoretical risk is now slow-system continuity and runtime-stage formalization.
