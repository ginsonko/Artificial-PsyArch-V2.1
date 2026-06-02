## Legacy Migration Status

This document tracks the APV2 capability-preservation layer now living under:

`legacy_apv2/`

The goal of this layer is simple:

1. keep the mature APV2 capabilities available now
2. avoid losing hard-won sensors, observatory work, or multimodal tooling during APV2.1 rebuild
3. let APV2.1 replace only the theory-conflicting cores instead of re-deriving every mature feature from scratch

### Preserved as-is

The following APV2 areas were mirrored into APV2.1:

1. `legacy_apv2/config/`
2. `legacy_apv2/core/`
3. `legacy_apv2/docs/`
4. `legacy_apv2/evidence/`
5. `legacy_apv2/iesm/`
6. `legacy_apv2/launchers/`
7. `legacy_apv2/memory/`
8. `legacy_apv2/observatory_v2/`
9. `legacy_apv2/schemas/`
10. `legacy_apv2/scripts/`
11. `legacy_apv2/sensors/`
12. `legacy_apv2/tests/`
13. top-level runtime/config/readme/bat entry files that matter for operation

### Mature capability surfaces confirmed in the preserved layer

1. vision sensor
2. hearing sensor
3. stream adapters for image/audio/video/microphone/webcam flows
4. observatory web UI
5. contour reconstruction
6. imagined / inner vision playback
7. imagined / inner audio playback
8. focus / inner-thought preview surfaces
9. text run, multimodal run, image stream, audio stream, video stream, webcam stream, microphone stream
10. rules editor and tuner editor surfaces

### What was already verified after migration

1. `legacy_apv2/observatory_v2/ObservatoryV2App` boots in-place
2. a legacy text run can still execute and write a manifest from the APV2.1 workspace
3. a legacy multimodal run can still execute and write a manifest from the APV2.1 workspace
4. the legacy observatory frontend still contains the preserved inner-vision / inner-audio / focus-preview controls
5. the legacy observatory web app was launched from the APV2.1 root bridge path and verified live in browser at `http://127.0.0.1:8766/`
6. the live browser check confirmed the preserved text run controls, multimodal controls, inner-vision / inner-audio / text inner-display modes, contour reconstruction modes, and focus preview surfaces

### Still pending on the migration side

1. explicit mapping from preserved legacy modules to future APV2.1 replacement points
2. progressive replacement of legacy runtime data sources with APV2.1 runtime trace contracts

### APV2.1 root-level bridge scripts now available

1. `scripts/run_legacy_apv2_observatory.py`
2. `scripts/run_legacy_apv2_text_smoke.py`
3. `scripts/run_legacy_apv2_multimodal_smoke.py`

These scripts allow the preserved APV2 layer to be launched and smoke-tested from the APV2.1 root without manually changing directories.

### Replacement mapping: preserve whole capability, rewrite only conflicting core

Preserve whole capability surface first:

1. `legacy_apv2/sensors/vision_sensor_v1.py`
2. `legacy_apv2/sensors/hearing_sensor_v1.py`
3. `legacy_apv2/sensors/stream_adapter_v1.py`
4. `legacy_apv2/observatory_v2/`
5. `legacy_apv2/iesm/`
6. `legacy_apv2/launchers/`
7. `legacy_apv2/scripts/`

Treat as theory-conflicting core that must later be replaced or rewired:

1. `legacy_apv2/core/runtime_v2.py`
2. `legacy_apv2/core/state_pool_v2.py`
3. `legacy_apv2/memory/memory_store_v2.py`
4. `legacy_apv2/core/action_learning_v2.py`
5. parts of `legacy_apv2/core/action_planner_v2.py` where action drive is still rule-first

### Theory warning

The `legacy_apv2/` layer is a preservation layer, not the final semantic authority.

It should be treated like this:

1. preserve mature capability surfaces
2. keep them runnable
3. progressively rewire only the theory-conflicting cores:
   - state pool semantics
   - fast/slow split
   - empty tick and cold recovery
   - action consequence evaluation
   - online learned embedding branch
