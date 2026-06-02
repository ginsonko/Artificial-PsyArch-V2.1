## APV2 Reuse Classification

This file records how APV2 assets were classified before APV2.1 implementation started.

### Reuse ideas and light utility patterns

These are worth inheriting as philosophy or narrowly adapted utility behavior:

- `sensors/text_sensor_v2.py`
  - keep the explicit text-unit path
  - keep simple, auditable tokenization
- `core/sa_registry_v2.py`
  - keep the idea of dynamic phrase observation and registration
- `memory/memory_store_v2.py`
  - keep the mixed explicit retrieval mindset
  - keep white-box recall explanations
- `docs/V2_统一通道与感受哲学_冷保存_20260523.md`
  - keep the rule that channels can emit subjective-feeling SA

### Reference only

These are useful as historical shape but should not be copied as APV2.1 core semantics:

- `core/runtime_v2.py`
  - useful for stage decomposition experience
  - not suitable as a direct APV2.1 runtime base
- `core/state_pool_v2.py`
  - useful for read/write surface ideas
  - not suitable as a semantic base because dual-energy is not first-class
- `memory/vector_index_v2.py`, `memory/spacetime_index_v2.py`
  - useful later as tool-layer references
  - not needed in phase 1
- `core/action_learning_v2.py`
  - useful only as prior art for later action bias learning

### Rewrite from scratch

These were treated as hard rewrite zones for APV2.1:

- state-pool semantics
- fast-system / slow-system split
- empty-tick bootstrap path
- memory-only recovery path
- action consequence evaluation
- online learned embedding branch

### Design rule applied in this repository

Whenever APV2 and APV2.1 theory conflicted, APV2.1 theory was treated as the higher authority.
