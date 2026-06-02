## Docs Index

### New APV2.1 anchors

The theory baseline for this rebuild lives in the three top-level design files already present in this workspace:

1. `APV2.1_终极理论纠偏与最高设计目标_20260526.md`
2. `APV2.1_详细设计文档_20260526.md`
3. `APV2.1_在线学习嵌入详细设计方案_20260526.md`

### Local working docs

1. [BUILD_STATUS.md](BUILD_STATUS.md): live implementation checkpoint for this repository
2. [REUSE_CLASSIFICATION.md](REUSE_CLASSIFICATION.md): what APV2 assets can be reused, referenced, or rewritten
3. [MINIMAL_IMPLEMENTATIONS.md](MINIMAL_IMPLEMENTATIONS.md): explicit `PHASE1_MINIMAL` markers and replacement targets
4. [LEGACY_MIGRATION_STATUS.md](LEGACY_MIGRATION_STATUS.md): preserved APV2 capability map and bridge status
5. [APV2.1_现状缺口与实施总规划_20260526.md](APV2.1_现状缺口与实施总规划_20260526.md): current assets, theory gaps, rewrite boundaries, and the staged implementation roadmap
6. [APV2.1_legacy表面能力到新主链接口映射_20260526.md](APV2.1_legacy表面能力到新主链接口映射_20260526.md): bridge map from preserved APV2 surfaces to future APV2.1 runtime contracts
7. [ColdSave_多模态SA通道与本地在线学习嵌入设计_20260528.md](ColdSave_多模态SA通道与本地在线学习嵌入设计_20260528.md): current baseline for multimodal SA channels, state-pool-only inner reconstruction, and local online learning embeddings

### Cold saves

1. [ColdSave_性能与增量缓存_数据库设计要点_20260526.md](ColdSave_性能与增量缓存_数据库设计要点_20260526.md): constraints and migration actions for scale stability (no full scans, incremental caching, bounded sidecars)
2. [ColdSave_AP二期草案有效设计提取_20260526.md](ColdSave_AP二期草案有效设计提取_20260526.md): extracted still-valid designs from APV2 draft blueprints (HDB-V2, sensors, observatory, execution handbook, IESM)
3. [ColdSave_关闭原始资产捷径与状态池内心回放_20260528.md](ColdSave_关闭原始资产捷径与状态池内心回放_20260528.md): correction note that raw media assets are not the default inner replay path

### Phase ordering

1. phase 0: skeleton, docs, config, package boundaries
2. phase 1: text main chain, dual-energy state pool, fast system, minimal empty tick
3. phase 2: attention reinforcement and richer slow-system continuation
4. phase 3: cognitive feelings and time channel
5. phase 4: action and consequence evaluation
6. phase 5: online learned embeddings
7. phase 6: vision/audio reconnection
8. phase 7: observatory and formal experiments

### Current checkpoint

The current repository is past the original minimum text-only checkpoint:

1. phases 1-5 now have runnable code paths
2. phase 6 has started through APV2.1-owned legacy bridge adapters
3. phase 7 has started with a minimal APV2.1-native localhost observatory service and still needs richer interactive tools plus the full experiment suite
4. a first APV2.1-native acceptance suite now exists, and the current snapshot passes:
   - synonym bridge
   - long-distance dependency
   - yellow apple
   - slip-correction

Recent upgrades (2026-05-26):

1. MemoryStore now includes:
   - FAISS/HNSW ANN recall (no vector full scans)
   - bounded eviction with posting/vector/transition cleanup
   - query-signature incremental caches (LRU, revision-keyed) with cache hit stats
