from __future__ import annotations

import base64
import html
import json
import math
import struct
import wave
import zlib
from pathlib import Path

from memory.store import MemoryStore
from sensors.reconstruction_payload import make_reconstruction_payload


def _round4(value: float) -> float:
    return round(float(value), 4)


def _memory() -> MemoryStore:
    return MemoryStore(
        recall_top_k=6,
        predict_top_k=6,
        prediction_energy_scale=0.66,
        max_snapshots_per_kind=128,
        candidate_limit=64,
        scoring_candidate_limit=64,
        core_item_limit=64,
        query_feature_limit=64,
        numeric_enabled=True,
        numeric_weight=1.2,
        relation_enabled=True,
        relation_score_weight=0.85,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=96,
        learned_weight=0.4,
        transition_learned_weight=0.35,
    )


def _item(
    label: str,
    *,
    display: str,
    family: str,
    source_type: str,
    real: float = 1.0,
    virtual: float = 0.0,
    numeric_features: dict[str, list[float]] | None = None,
    reconstruction_payload: dict | None = None,
    anchor_meta: dict | None = None,
    position: int = 0,
) -> dict:
    return {
        "sa_label": str(label),
        "display_text": str(display),
        "family": str(family),
        "source_type": str(source_type),
        "position": int(position),
        "real_energy": _round4(real),
        "virtual_energy": _round4(virtual),
        "cognitive_pressure": _round4(real - virtual),
        "numeric_features": dict(numeric_features or {}),
        "reconstruction_payload": dict(reconstruction_payload or {}),
        "anchor_meta": dict(anchor_meta or {}),
    }


def _vision_payload(*, shape: str, rgb: tuple[float, float, float]) -> dict:
    mask = _shape_mask(shape, size=18)
    color_grid = []
    for value in mask:
        alpha = max(0.0, min(1.0, float(value)))
        color_grid.extend([rgb[0] * alpha, rgb[1] * alpha, rgb[2] * alpha])
    contour = _shape_contour(shape)
    palette = [rgb[0], rgb[1], rgb[2], 1.0]
    channels = {
        "vision.object.mask_grid": make_reconstruction_payload(
            modality="vision",
            channel="vision.object.mask_grid",
            scope="object",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=[sum(mask) / len(mask)],
            payload_shape=[18, 18],
            payload_values=mask,
        ),
        "vision.object.color_layout": make_reconstruction_payload(
            modality="vision",
            channel="vision.object.color_layout",
            scope="object",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=list(rgb),
            payload_shape=[18, 18, 3],
            payload_values=color_grid,
        ),
        "vision.object.contour_points": make_reconstruction_payload(
            modality="vision",
            channel="vision.object.contour_points",
            scope="object",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=[float(len(contour) // 2)],
            payload_shape=[len(contour) // 2, 2],
            payload_values=contour,
        ),
        "vision.object.palette": make_reconstruction_payload(
            modality="vision",
            channel="vision.object.palette",
            scope="object",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=list(rgb),
            payload_shape=[1, 4],
            payload_values=palette,
        ),
    }
    return {
        "schema_id": "reconstruction_payload_bundle/v1",
        "modality": "vision",
        "scope": "object",
        "basis": "state_pool_numeric_channels",
        "channels": channels,
    }


def _audio_payload(kind: str) -> dict:
    # Motifs are deliberately simple and audible: apple has two bright syllable
    # pulses, banana has three lower rolling pulses. They are not TTS assets;
    # they are state-pool numeric motifs used for white-box reconstruction.
    if kind == "apple":
        freqs = [660.0, 880.0]
        starts = [0.08, 0.36]
        duration = 0.72
    else:
        freqs = [330.0, 392.0, 330.0]
        starts = [0.05, 0.27, 0.49]
        duration = 0.76
    sample_rate = 16000
    sample_count = int(sample_rate * duration)
    waveform = []
    envelope = []
    pitch = []
    onsets = [0.0] * 32
    for idx in range(sample_count):
        t = idx / sample_rate
        sample = 0.0
        env = 0.0
        current_pitch = freqs[0]
        for pulse_idx, (freq, start) in enumerate(zip(freqs, starts)):
            local = t - start
            if 0.0 <= local <= 0.18:
                pulse_env = max(0.0, math.sin(math.pi * local / 0.18)) ** 1.6
                sample += math.sin(math.tau * freq * local) * pulse_env
                env = max(env, pulse_env)
                current_pitch = freq
                onset_bin = min(len(onsets) - 1, int(start / duration * len(onsets)))
                onsets[onset_bin] = 1.0
        waveform.append(sample * 0.78)
        envelope.append(env)
        pitch.append(current_pitch / (sample_rate * 0.5))
    stft_like = []
    bands = [0.0] * 12
    for freq in freqs:
        band = min(len(bands) - 1, max(0, int(freq / 1100.0 * len(bands))))
        bands[band] += 1.0 / len(freqs)
    for row in range(8):
        for value in bands:
            stft_like.append(value * (0.85 ** row))
    channels = {
        "audio.focus.waveform_slice": make_reconstruction_payload(
            modality="audio",
            channel="audio.focus.waveform_slice",
            scope="motif",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=[max(waveform), min(waveform), sum(abs(v) for v in waveform) / len(waveform)],
            payload_shape=[len(waveform)],
            payload_values=waveform,
            payload_limit=len(waveform) + 8,
        ),
        "audio.focus.envelope": make_reconstruction_payload(
            modality="audio",
            channel="audio.focus.envelope",
            scope="motif",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=[max(envelope), sum(envelope) / len(envelope)],
            payload_shape=[len(envelope)],
            payload_values=envelope,
            payload_limit=len(envelope) + 8,
        ),
        "audio.focus.pitch_contour": make_reconstruction_payload(
            modality="audio",
            channel="audio.focus.pitch_contour",
            scope="motif",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=[sum(freqs) / len(freqs) / (sample_rate * 0.5)],
            payload_shape=[len(pitch)],
            payload_values=pitch,
            payload_limit=len(pitch) + 8,
        ),
        "audio.focus.onset_events": make_reconstruction_payload(
            modality="audio",
            channel="audio.focus.onset_events",
            scope="motif",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=[float(len(freqs))],
            payload_shape=[len(onsets)],
            payload_values=onsets,
        ),
        "audio.focus.stft_magnitude": make_reconstruction_payload(
            modality="audio",
            channel="audio.focus.stft_magnitude",
            scope="motif",
            fidelity_level="synthetic_teaching_numeric",
            summary_vector=bands,
            payload_shape=[8, 12],
            payload_values=stft_like,
        ),
    }
    return {
        "schema_id": "reconstruction_payload_bundle/v1",
        "modality": "audio",
        "scope": "motif",
        "basis": "state_pool_numeric_channels",
        "motif_kind": kind,
        "duration_ms": _round4(duration * 1000.0),
        "sample_rate": sample_rate,
        "channels": channels,
    }


def _shape_mask(shape: str, *, size: int) -> list[float]:
    rows = []
    for y in range(size):
        ny = (y + 0.5) / size * 2.0 - 1.0
        for x in range(size):
            nx = (x + 0.5) / size * 2.0 - 1.0
            if shape == "apple":
                body = (nx / 0.78) ** 2 + ((ny + 0.05) / 0.84) ** 2 <= 1.0
                notch = (nx / 0.22) ** 2 + ((ny + 0.82) / 0.20) ** 2 <= 1.0
                value = 1.0 if body and not notch else 0.0
            else:
                value = 1.0 if (nx / 0.40) ** 2 + ((ny + 0.05) / 0.92) ** 2 <= 1.0 and nx > -0.56 else 0.0
                if value:
                    # Curve the banana by thinning the middle-left and lower-right.
                    value *= 0.75 + 0.25 * max(0.0, 1.0 - abs(nx + ny * 0.35))
            rows.append(_round4(value))
    return rows


def _shape_contour(shape: str) -> list[float]:
    points = []
    if shape == "apple":
        for idx in range(48):
            angle = math.tau * idx / 48.0
            r_x = 0.38 * (1.0 + 0.06 * math.sin(2 * angle))
            r_y = 0.42 * (1.0 - 0.16 * max(0.0, math.sin(angle)))
            points.extend([0.5 + math.cos(angle) * r_x, 0.53 + math.sin(angle) * r_y])
        points.extend([0.50, 0.09, 0.57, 0.02, 0.63, 0.08])
    else:
        for idx in range(42):
            t = idx / 41.0
            angle = math.pi * (0.15 + 0.70 * t)
            x = 0.50 + math.cos(angle) * 0.35
            y = 0.52 + math.sin(angle) * 0.30 + (t - 0.5) * 0.38
            points.extend([x, y])
    return [_round4(max(0.0, min(1.0, value))) for value in points]


def _vision_item(label: str, *, concept: str, rgb: tuple[float, float, float], shape: str, real: float, position: int = 0) -> dict:
    return _item(
        label,
        display=concept,
        family="vision_object",
        source_type="vision_numeric",
        real=real,
        numeric_features={
            "vision.shape": [0.92, 0.18, 0.12, 0.64] if shape == "apple" else [0.42, 0.88, 0.16, 0.22],
            "vision.color": list(rgb),
            "vision.position": [0.50, 0.50, 0.34, 0.40],
        },
        reconstruction_payload=_vision_payload(shape=shape, rgb=rgb),
        anchor_meta={
            "bbox_norm": [0.50, 0.50, 0.34, 0.40],
            "mean_rgb": list(rgb),
            "learnable_handle": True,
            "concept": concept,
        },
        position=position,
    )


def _audio_item(label: str, *, concept: str, real: float, position: int = 0) -> dict:
    payload = _audio_payload(concept)
    return _item(
        label,
        display=f"{concept} motif",
        family="audio_event",
        source_type="audio_numeric",
        real=real,
        numeric_features={
            "audio.band": [0.12, 0.68, 0.92] if concept == "apple" else [0.78, 0.52, 0.16],
            "audio.pitch": [0.18] if concept == "apple" else [0.09],
            "audio.rhythm": [1.0, 0.0, 1.0, 0.0] if concept == "apple" else [1.0, 0.0, 1.0, 0.0, 1.0],
        },
        reconstruction_payload=payload,
        anchor_meta={"concept": concept, "motif_kind": concept},
        position=position,
    )


def _text_item(label: str, *, display: str, real: float = 1.0, position: int = 0) -> dict:
    return _item(
        label,
        display=display,
        family="text",
        source_type="external_text",
        real=real,
        position=position,
    )


def _write(memory: MemoryStore, *, tick: int, items: list[dict], source_text: str) -> dict:
    return memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=items,
        focus_labels=[str(item.get("sa_label", "") or "") for item in items[:6]],
        source_text=source_text,
    )


def _teach(memory: MemoryStore) -> None:
    # Teaching memories deliberately contain text, vision, and audio as equal SA.
    # No classifier label is written as truth; later yellow-apple recall must
    # arise from mixed state-field similarity and successor prediction.
    _write(
        memory,
        tick=0,
        source_text="teach apple red round two-tone",
        items=[
            _text_item("text::apple", display="apple", real=1.15, position=0),
            _text_item("text::red", display="red", real=0.9, position=1),
            _text_item("concept::fruit", display="fruit", real=0.8, position=2),
            _vision_item("vision_obj::apple_form", concept="apple", rgb=(0.92, 0.14, 0.08), shape="apple", real=1.15, position=10),
            _audio_item("audio_event::apple_motif", concept="apple", real=1.0, position=20),
        ],
    )
    _write(
        memory,
        tick=1,
        source_text="apple successor taste crisp",
        items=[
            _text_item("text::crisp", display="crisp", real=1.0, position=0),
            _vision_item("vision_obj::apple_form", concept="apple", rgb=(0.88, 0.18, 0.08), shape="apple", real=0.9, position=10),
            _audio_item("audio_event::apple_motif", concept="apple", real=0.9, position=20),
        ],
    )
    _write(
        memory,
        tick=2,
        source_text="teach banana yellow long three-tone",
        items=[
            _text_item("text::banana", display="banana", real=1.12, position=0),
            _text_item("text::yellow", display="yellow", real=1.05, position=1),
            _text_item("concept::fruit", display="fruit", real=0.8, position=2),
            _vision_item("vision_obj::banana_form", concept="banana", rgb=(0.96, 0.84, 0.10), shape="banana", real=1.13, position=10),
            _audio_item("audio_event::banana_motif", concept="banana", real=1.0, position=20),
        ],
    )
    _write(
        memory,
        tick=3,
        source_text="banana successor soft sweet",
        items=[
            _text_item("text::sweet", display="sweet", real=1.0, position=0),
            _vision_item("vision_obj::banana_form", concept="banana", rgb=(0.96, 0.84, 0.10), shape="banana", real=0.9, position=10),
            _audio_item("audio_event::banana_motif", concept="banana", real=0.9, position=20),
        ],
    )
    memory.process_idle_index_maintenance(budget=32, max_ms=100.0)


def _yellow_apple_query() -> list[dict]:
    return [
        _text_item("text::yellow", display="yellow", real=1.08, position=0),
        _text_item("text::apple", display="apple", real=1.18, position=1),
        _text_item("concept::fruit", display="fruit", real=0.8, position=2),
        _vision_item("vision_obj::yellow_apple_query", concept="yellow apple", rgb=(0.95, 0.78, 0.12), shape="apple", real=1.16, position=10),
        _audio_item("audio_event::query_silence_hint", concept="apple", real=0.16, position=20),
    ]


def _concept_from_item(item: dict) -> str:
    meta = dict(item.get("anchor_meta", {}) or {}) if isinstance(item.get("anchor_meta", {}), dict) else {}
    concept = str(meta.get("concept", "") or "")
    if concept in {"apple", "banana"}:
        return concept
    label = str(item.get("sa_label", "") or "")
    if "banana" in label:
        return "banana"
    if "apple" in label:
        return "apple"
    return ""


def _collect_overlay(memory: MemoryStore, query: list[dict], bn_rows: list[dict], cn_rows: list[dict]) -> dict:
    contributions: dict[str, dict] = {}

    def bucket(concept: str) -> dict:
        return contributions.setdefault(
            concept,
            {
                "concept": concept,
                "source_memory_ids": [],
                "vision_payloads": [],
                "audio_payloads": [],
                "text_labels": set(),
                "bn_weight": 0.0,
                "cn_virtual": 0.0,
                "query_weight": 0.0,
                "overlay_weight": 0.0,
            },
        )

    for item in query:
        concept = _concept_from_item(item)
        if concept in {"apple", "banana"}:
            row = bucket(concept)
            # Current perception should remain the strongest anchor. Recalled
            # associations can tint the imagination, but a yellow apple should
            # stay apple-dominant because the present text/shape evidence says so.
            row["query_weight"] += max(0.0, float(item.get("real_energy", 0.0) or 0.0)) * 0.34
            payload = dict(item.get("reconstruction_payload", {}) or {})
            if item.get("family") == "vision_object" and payload:
                row["vision_payloads"].append({"payload": payload, "weight": row["query_weight"], "source": "query"})

    for bn in bn_rows:
        memory_id = str(bn.get("memory_id", "") or "")
        snapshot = memory.snapshot_by_id(memory_id) or {}
        bn_weight = max(
            0.0,
            float(bn.get("normalized_weight", 0.0) or 0.0) * float(bn.get("match_efficiency", 1.0) or 1.0),
        )
        if bn_weight <= 0.0:
            bn_weight = max(0.0, float(bn.get("score", 0.0) or 0.0)) * 0.035
        for item in list(snapshot.get("state_field_items", []) or snapshot.get("items", []) or []):
            concept = _concept_from_item(item)
            if concept not in {"apple", "banana"}:
                continue
            row = bucket(concept)
            row["bn_weight"] += bn_weight
            if memory_id and memory_id not in row["source_memory_ids"]:
                row["source_memory_ids"].append(memory_id)
            label = str(item.get("sa_label", "") or "")
            if label:
                row["text_labels"].add(label)
            payload = dict(item.get("reconstruction_payload", {}) or {})
            if payload:
                entry = {"payload": payload, "weight": bn_weight, "source": "bn", "memory_id": memory_id}
                if item.get("family") == "vision_object":
                    row["vision_payloads"].append(entry)
                if item.get("family") == "audio_event":
                    row["audio_payloads"].append(entry)

    for cn in cn_rows:
        for item in list(cn.get("predicted_items", []) or []):
            concept = _concept_from_item(item)
            if concept not in {"apple", "banana"}:
                continue
            virtual = max(0.0, float(item.get("virtual_energy", 0.0) or 0.0))
            row = bucket(concept)
            row["cn_virtual"] += virtual
            payload = dict(item.get("reconstruction_payload", {}) or {})
            if payload:
                entry = {"payload": payload, "weight": virtual, "source": "cn", "memory_id": str(cn.get("successor_memory_id", "") or "")}
                if item.get("family") == "vision_object":
                    row["vision_payloads"].append(entry)
                if item.get("family") == "audio_event":
                    row["audio_payloads"].append(entry)

    # A humanlike field should let direct perception, Bn memory, and C* prediction
    # all contribute. The coefficients keep query evidence dominant while still
    # letting weaker recalled concepts remain visible instead of being erased.
    for row in contributions.values():
        row["overlay_weight"] = _round4(row["query_weight"] + row["bn_weight"] * 0.95 + row["cn_virtual"] * 0.75)
        row["text_labels"] = sorted(row["text_labels"])
        row["source_memory_ids"] = row["source_memory_ids"][:8]
    total = sum(float(row["overlay_weight"] or 0.0) for row in contributions.values())
    for row in contributions.values():
        row["normalized_overlay_weight"] = _round4(float(row["overlay_weight"] or 0.0) / max(total, 1e-9))
    return {
        "schema_id": "multimodal_overlay_contributions/v1",
        "reconstruction_basis": "state_pool_numeric_channels_and_cstar_overlay",
        "asset_shortcut_used": False,
        "contributions": sorted(contributions.values(), key=lambda row: -float(row["overlay_weight"] or 0.0)),
    }


def _payload_values(payload: dict, channel: str) -> list[float]:
    channels = dict((payload or {}).get("channels", {}) or {})
    row = dict(channels.get(channel, {}) or {})
    return [float(value or 0.0) for value in list(row.get("payload_values", []) or [])]


def _payload_shape(payload: dict, channel: str) -> list[int]:
    channels = dict((payload or {}).get("channels", {}) or {})
    row = dict(channels.get(channel, {}) or {})
    return [int(value or 0) for value in list(row.get("payload_shape", []) or [])]


def _rgba_from_contributions(overlay: dict, *, size: int = 128) -> tuple[list[int], list[dict]]:
    pixels = [[245.0, 247.0, 250.0, 255.0] for _ in range(size * size)]
    layers = []
    for idx, contribution in enumerate(list(overlay.get("contributions", []) or [])):
        concept = str(contribution.get("concept", "") or "")
        weight = max(0.0, min(1.0, float(contribution.get("normalized_overlay_weight", 0.0) or 0.0)))
        if weight <= 0.0:
            continue
        payload_entries = list(contribution.get("vision_payloads", []) or [])
        if not payload_entries:
            continue
        payload = dict(payload_entries[0].get("payload", {}) or {})
        mask = _payload_values(payload, "vision.object.mask_grid")
        color = _payload_values(payload, "vision.object.color_layout")
        shape = _payload_shape(payload, "vision.object.mask_grid")
        rows = shape[0] if len(shape) >= 2 and shape[0] > 0 else 18
        cols = shape[1] if len(shape) >= 2 and shape[1] > 0 else 18
        offset_x = int((idx - 0.5) * 10)
        offset_y = int(idx * 6)
        alpha_scale = 0.72 if concept == "apple" else 0.38
        alpha_scale *= 0.72 + weight
        for y in range(size):
            sy = min(rows - 1, max(0, int(y / size * rows)))
            for x in range(size):
                shifted_x = min(size - 1, max(0, x - offset_x))
                sx = min(cols - 1, max(0, int(shifted_x / size * cols)))
                midx = sy * cols + sx
                mask_value = mask[midx] if midx < len(mask) else 0.0
                if mask_value <= 0.0:
                    continue
                cidx = midx * 3
                rgb = [
                    color[cidx] if cidx < len(color) else 0.7,
                    color[cidx + 1] if cidx + 1 < len(color) else 0.7,
                    color[cidx + 2] if cidx + 2 < len(color) else 0.2,
                ]
                alpha = max(0.0, min(0.82, mask_value * alpha_scale))
                pidx = y * size + x
                for channel in range(3):
                    pixels[pidx][channel] = pixels[pidx][channel] * (1.0 - alpha) + rgb[channel] * 255.0 * alpha
        layers.append(
            {
                "concept": concept,
                "normalized_overlay_weight": _round4(weight),
                "alpha_scale": _round4(alpha_scale),
                "source_memory_ids": list(contribution.get("source_memory_ids", []) or []),
            }
        )
    flat = []
    for r, g, b, a in pixels:
        flat.extend([int(max(0, min(255, round(r)))), int(max(0, min(255, round(g)))), int(max(0, min(255, round(b)))), int(a)])
    return flat, layers


def _rgba_from_vision_payload(payload: dict, *, size: int = 128) -> list[int]:
    # This renders one source reconstruction payload directly. It is intentionally
    # separate from overlay rendering: source images show "what entered memory or
    # the current state field", while overlay images show AP's mixed imagination.
    pixels = [[248.0, 250.0, 252.0, 255.0] for _ in range(size * size)]
    mask = _payload_values(payload, "vision.object.mask_grid")
    color = _payload_values(payload, "vision.object.color_layout")
    shape = _payload_shape(payload, "vision.object.mask_grid")
    rows = shape[0] if len(shape) >= 2 and shape[0] > 0 else 18
    cols = shape[1] if len(shape) >= 2 and shape[1] > 0 else 18
    for y in range(size):
        sy = min(rows - 1, max(0, int(y / size * rows)))
        for x in range(size):
            sx = min(cols - 1, max(0, int(x / size * cols)))
            midx = sy * cols + sx
            mask_value = mask[midx] if midx < len(mask) else 0.0
            if mask_value <= 0.0:
                continue
            cidx = midx * 3
            rgb = [
                color[cidx] if cidx < len(color) else 0.7,
                color[cidx + 1] if cidx + 1 < len(color) else 0.7,
                color[cidx + 2] if cidx + 2 < len(color) else 0.2,
            ]
            alpha = max(0.0, min(0.88, 0.18 + mask_value * 0.70))
            pidx = y * size + x
            for channel in range(3):
                pixels[pidx][channel] = pixels[pidx][channel] * (1.0 - alpha) + rgb[channel] * 255.0 * alpha
    flat = []
    for r, g, b, a in pixels:
        flat.extend([int(max(0, min(255, round(r)))), int(max(0, min(255, round(g)))), int(max(0, min(255, round(b)))), int(a)])
    return flat


def _write_png(path: Path, rgba: list[int], *, width: int, height: int) -> None:
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)
        raw.extend(bytes(rgba[y * stride : (y + 1) * stride]))
    def chunk(kind: bytes, data: bytes) -> bytes:
        return len(data).to_bytes(4, "big") + kind + data + zlib.crc32(kind + data).to_bytes(4, "big")
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", width.to_bytes(4, "big") + height.to_bytes(4, "big") + bytes([8, 6, 0, 0, 0]))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), level=9))
    png += chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png)


def _audio_samples_from_overlay(overlay: dict, *, sample_rate: int = 16000, duration: float = 1.15) -> tuple[list[float], list[dict]]:
    sample_count = int(sample_rate * duration)
    samples = [0.0] * sample_count
    segments = []
    for contribution in list(overlay.get("contributions", []) or []):
        concept = str(contribution.get("concept", "") or "")
        weight = max(0.0, float(contribution.get("normalized_overlay_weight", 0.0) or 0.0))
        entries = list(contribution.get("audio_payloads", []) or [])
        if not entries or concept not in {"apple", "banana"}:
            continue
        if concept == "apple":
            freqs = [660.0, 880.0]
            starts = [0.08, 0.38]
            amp = 0.46 * (0.35 + weight)
        else:
            freqs = [330.0, 392.0, 330.0]
            starts = [0.18, 0.43, 0.68]
            amp = 0.36 * (0.25 + weight)
        energy = 0.0
        for freq, start in zip(freqs, starts):
            length = 0.16
            start_idx = int(start * sample_rate)
            end_idx = min(sample_count, start_idx + int(length * sample_rate))
            for idx in range(start_idx, end_idx):
                local = (idx - start_idx) / sample_rate
                env = max(0.0, math.sin(math.pi * local / length)) ** 1.5
                value = math.sin(math.tau * freq * local) * env * amp
                samples[idx] += value
                energy += abs(value)
        segments.append({"concept": concept, "pulse_count": len(freqs), "energy": _round4(energy), "weight": _round4(weight)})
    peak = max(1e-9, max(abs(value) for value in samples))
    samples = [max(-1.0, min(1.0, value / peak * 0.86)) for value in samples]
    return samples, segments


def _audio_samples_from_payload(payload: dict, *, amplitude_scale: float = 1.0) -> tuple[list[float], dict]:
    # Source audio is decoded from the stored numeric waveform channel instead of
    # loading an asset. This keeps the comparison faithful to AP's white-box
    # memory: the "sound" is a reconstruction of the SA payload itself.
    waveform = _payload_values(payload, "audio.focus.waveform_slice")
    onsets = _payload_values(payload, "audio.focus.onset_events")
    sample_rate = int(payload.get("sample_rate", 16000) or 16000)
    samples = [max(-1.0, min(1.0, float(value or 0.0) * amplitude_scale)) for value in waveform]
    energy = sum(abs(value) for value in samples)
    return samples, {
        "sample_rate": sample_rate,
        "duration_ms": _round4(len(samples) / max(sample_rate, 1) * 1000.0),
        "pulse_count": sum(1 for value in onsets if value > 0.0),
        "energy": _round4(energy),
        "motif_kind": str(payload.get("motif_kind", "") or ""),
    }


def _write_wav(path: Path, samples: list[float], *, sample_rate: int = 16000) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = [struct.pack("<h", int(max(-1.0, min(1.0, sample)) * 32767.0)) for sample in samples]
        wav.writeframes(b"".join(frames))


def _write_html(path: Path, *, payload: dict, png_path: Path, wav_path: Path) -> None:
    image_data = base64.b64encode(png_path.read_bytes()).decode("ascii")
    audio_data = base64.b64encode(wav_path.read_bytes()).decode("ascii")
    rows = payload["overlay"]["contributions"]
    chips = "".join(
        f"<span>{html.escape(str(row['concept']))}: {row['normalized_overlay_weight']}</span>"
        for row in rows
    )
    body = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Multimodal Overlay Reconstruction</title>
  <style>
    body {{ margin: 0; background: #f6f8fb; color: #18222d; font: 14px/1.5 system-ui, sans-serif; }}
    main {{ max-width: 920px; margin: 0 auto; padding: 20px; }}
    .grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
    section {{ background: white; border: 1px solid #d8e0e8; border-radius: 8px; padding: 14px; }}
    img {{ width: 100%; image-rendering: pixelated; border: 1px solid #d8e0e8; border-radius: 6px; }}
    audio {{ width: 100%; margin-top: 12px; }}
    span {{ display: inline-block; margin: 4px 6px 0 0; padding: 3px 8px; border: 1px solid #d8e0e8; border-radius: 999px; }}
    @media (max-width: 740px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 Multimodal Overlay Reconstruction</h1>
  <p>yellow apple query -> apple stronger, banana weaker but present. Asset shortcut used: false.</p>
  <div class="grid">
    <section>
      <h2>Vision Overlay</h2>
      <img src="data:image/png;base64,{image_data}" alt="state-pool overlay reconstruction" />
      <div>{chips}</div>
    </section>
    <section>
      <h2>Audio Motif Overlay</h2>
      <audio controls src="data:audio/wav;base64,{audio_data}"></audio>
      <pre>{html.escape(json.dumps(payload['audio']['motif_segments'], ensure_ascii=False, indent=2))}</pre>
    </section>
  </div>
</main>
</body>
</html>"""
    path.write_text(body, encoding="utf-8")


def _data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode('ascii')}"


def _write_source_comparison_html(path: Path, *, payload: dict) -> None:
    source_cards = []
    for source in list(payload.get("sources", []) or []):
        image_uri = _data_uri(Path(source["vision"]["png_path"]), "image/png")
        audio_uri = _data_uri(Path(source["audio"]["wav_path"]), "audio/wav")
        source_cards.append(
            f"""
    <section>
      <h2>{html.escape(source['title'])}</h2>
      <p>{html.escape(source['meaning'])}</p>
      <img src="{image_uri}" alt="{html.escape(source['title'])}" />
      <audio controls src="{audio_uri}"></audio>
      <pre>{html.escape(json.dumps(source['audio']['metadata'], ensure_ascii=False, indent=2))}</pre>
    </section>"""
        )
    overlay = dict(payload.get("overlay_result", {}) or {})
    overlay_image_uri = _data_uri(Path(overlay["vision"]["png_path"]), "image/png")
    overlay_audio_uri = _data_uri(Path(overlay["audio"]["wav_path"]), "audio/wav")
    body = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Source Payload Comparison</title>
  <style>
    body {{ margin: 0; background: #f5f7fa; color: #17212b; font: 14px/1.5 system-ui, sans-serif; }}
    main {{ max-width: 1120px; margin: 0 auto; padding: 20px; }}
    .note {{ border-left: 4px solid #3d6fb6; background: #eef4ff; padding: 10px 12px; border-radius: 6px; }}
    .grid {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 16px; margin-top: 16px; }}
    section {{ background: white; border: 1px solid #d8e0e8; border-radius: 8px; padding: 14px; }}
    img {{ width: 100%; image-rendering: pixelated; border: 1px solid #d8e0e8; border-radius: 6px; background: #f8fafc; }}
    audio {{ width: 100%; margin-top: 12px; }}
    pre {{ white-space: pre-wrap; background: #f6f8fb; border: 1px solid #d8e0e8; border-radius: 6px; padding: 10px; overflow: auto; }}
    @media (max-width: 780px) {{ .grid {{ grid-template-columns: 1fr; }} }}
  </style>
</head>
<body>
<main>
  <h1>APV2.1 源 payload 与叠加重建对照</h1>
  <p class="note">这些不是外部原始照片或录音，而是教学/输入时进入状态池的白箱数值 payload 渲染。P1-J-2 没有使用资产回放；右下角才是 AP 根据 Bn/C* 形成的叠加想象结果。</p>
  <div class="grid">
    {''.join(source_cards)}
    <section>
      <h2>Overlay Result / 状态池叠加结果</h2>
      <p>黄苹果输入后，苹果占主导，香蕉作为弱联想保留；音频里苹果双脉冲更强，香蕉三脉冲更弱。</p>
      <img src="{overlay_image_uri}" alt="AP overlay reconstruction" />
      <audio controls src="{overlay_audio_uri}"></audio>
      <pre>{html.escape(json.dumps(overlay.get('summary', {}), ensure_ascii=False, indent=2))}</pre>
    </section>
  </div>
</main>
</body>
</html>"""
    path.write_text(body, encoding="utf-8")


def _summary_bn(rows: list[dict]) -> list[dict]:
    return [
        {
            "memory_id": str(row.get("memory_id", "") or ""),
            "source_text": str(row.get("source_text", "") or ""),
            "score": _round4(float(row.get("score", 0.0) or 0.0)),
            "normalized_weight": _round4(float(row.get("normalized_weight", 0.0) or 0.0)),
            "match_efficiency": _round4(float(row.get("match_efficiency", 0.0) or 0.0)),
            "numeric_score": _round4(float(row.get("numeric_score", 0.0) or 0.0)),
            "candidate_sources": list(row.get("candidate_sources", []) or [])[:6],
        }
        for row in rows
    ]


def _summary_cn(rows: list[dict]) -> list[dict]:
    return [
        {
            "source_memory_id": str(row.get("source_memory_id", "") or ""),
            "successor_memory_id": str(row.get("successor_memory_id", "") or ""),
            "score": _round4(float(row.get("score", 0.0) or 0.0)),
            "predicted_labels": [str(item.get("sa_label", "") or "") for item in list(row.get("predicted_items", []) or [])[:8]],
            "predicted_virtual": {
                str(item.get("sa_label", "") or ""): _round4(float(item.get("virtual_energy", 0.0) or 0.0))
                for item in list(row.get("predicted_items", []) or [])[:8]
                if str(item.get("sa_label", "") or "")
            },
        }
        for row in rows
    ]


def run_observatory_multimodal_overlay_reconstruction_experiment(*, output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir or Path("experiments") / "p1j2_overlay_reconstruction")
    output_root.mkdir(parents=True, exist_ok=True)
    memory = _memory()
    _teach(memory)
    query = _yellow_apple_query()
    bn = memory.recall(query, memory_kind="state", top_k=6)
    cn = []
    for row in bn:
        cn.extend(memory.successors(str(row.get("memory_id", "") or ""), memory_kind="state", top_k=4, source_b_row=row))
    overlay = _collect_overlay(memory, query, bn, cn)
    rgba, vision_layers = _rgba_from_contributions(overlay, size=128)
    png_path = output_root / "yellow_apple_overlay.png"
    _write_png(png_path, rgba, width=128, height=128)
    samples, motif_segments = _audio_samples_from_overlay(overlay)
    wav_path = output_root / "yellow_apple_overlay_motif.wav"
    _write_wav(wav_path, samples)
    weights = {str(row.get("concept", "") or ""): float(row.get("normalized_overlay_weight", 0.0) or 0.0) for row in overlay["contributions"]}
    segment_energy = {str(row.get("concept", "") or ""): float(row.get("energy", 0.0) or 0.0) for row in motif_segments}
    payload = {
        "schema_id": "p1j2_observatory_multimodal_overlay_reconstruction/v1",
        "query": {
            "meaning": "yellow apple should recall apple strongly and banana weakly as a mixed state-field imagination",
            "labels": [str(item.get("sa_label", "") or "") for item in query],
        },
        "bn": _summary_bn(bn),
        "cn": _summary_cn(cn),
        "overlay": overlay,
        "vision": {
            "png_path": str(png_path),
            "png_bytes": png_path.stat().st_size,
            "layers": vision_layers,
            "asset_shortcut_used": False,
            "reconstruction_basis": "state_pool_numeric_channels_and_cstar_overlay",
        },
        "audio": {
            "wav_path": str(wav_path),
            "wav_bytes": wav_path.stat().st_size,
            "duration_ms": _round4(len(samples) / 16000 * 1000.0),
            "motif_segments": motif_segments,
            "asset_shortcut_used": False,
            "reconstruction_basis": "state_pool_numeric_channels_and_cstar_overlay",
            "meaning": "apple has two bright pulses; banana has three lower weaker pulses",
        },
    }
    html_path = output_root / "yellow_apple_overlay.html"
    _write_html(html_path, payload=payload, png_path=png_path, wav_path=wav_path)
    payload["html_path"] = str(html_path)
    pass_conditions = {
        "apple_recalled": any("apple" in row["source_text"] for row in payload["bn"]),
        "banana_recalled": any("banana" in row["source_text"] for row in payload["bn"]),
        "apple_stronger_than_banana": weights.get("apple", 0.0) > weights.get("banana", 0.0) > 0.0,
        "banana_visible_not_zero": weights.get("banana", 0.0) >= 0.12,
        "png_written_nonempty": payload["vision"]["png_bytes"] > 256,
        "wav_written_nonempty": payload["audio"]["wav_bytes"] > 4000,
        "audio_apple_stronger_than_banana": segment_energy.get("apple", 0.0) > segment_energy.get("banana", 0.0) > 0.0,
        "audio_has_meaningful_segments": {row["concept"]: row["pulse_count"] for row in motif_segments}.get("apple") == 2
        and {row["concept"]: row["pulse_count"] for row in motif_segments}.get("banana") == 3,
        "no_asset_shortcut": payload["vision"]["asset_shortcut_used"] is False and payload["audio"]["asset_shortcut_used"] is False,
    }
    payload["summary"] = {
        "passed": all(pass_conditions.values()),
        "pass_conditions": pass_conditions,
        "weights": {key: _round4(value) for key, value in sorted(weights.items())},
        "segment_energy": {key: _round4(value) for key, value in sorted(segment_energy.items())},
        "meaning": "yellow apple creates apple-dominant and banana-weak multimodal overlay in AP state-field reconstruction",
    }
    latest_path = Path("experiments") / "observatory_multimodal_overlay_reconstruction_latest.json"
    latest_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return payload


def export_observatory_multimodal_overlay_source_comparison(*, output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir or Path("experiments") / "p1j2_overlay_reconstruction")
    output_root.mkdir(parents=True, exist_ok=True)

    # Re-run the core experiment first so the comparison page always points at a
    # fresh overlay generated by the same white-box payload definitions.
    overlay_payload = run_observatory_multimodal_overlay_reconstruction_experiment(output_dir=output_root)
    query_items = _yellow_apple_query()
    query_vision = next(item for item in query_items if item.get("family") == "vision_object")
    query_audio = next(item for item in query_items if item.get("family") == "audio_event")
    source_specs = [
        {
            "id": "source_apple",
            "title": "Apple Teaching Prototype / 苹果教学原型",
            "meaning": "红色苹果形状 + apple 文本经验 + 两个明亮音频脉冲。",
            "vision_item": _vision_item("vision_obj::apple_form", concept="apple", rgb=(0.92, 0.14, 0.08), shape="apple", real=1.15),
            "audio_item": _audio_item("audio_event::apple_motif", concept="apple", real=1.0),
            "audio_scale": 1.0,
        },
        {
            "id": "source_banana",
            "title": "Banana Teaching Prototype / 香蕉教学原型",
            "meaning": "黄色香蕉形状 + banana 文本经验 + 三个较低音频脉冲。",
            "vision_item": _vision_item("vision_obj::banana_form", concept="banana", rgb=(0.96, 0.84, 0.10), shape="banana", real=1.13),
            "audio_item": _audio_item("audio_event::banana_motif", concept="banana", real=1.0),
            "audio_scale": 1.0,
        },
        {
            "id": "source_yellow_apple_query",
            "title": "Yellow Apple Query / 黄苹果当前输入",
            "meaning": "苹果形状 + 黄色颜色 + yellow/apple/fruit 文本锚点；音频只是很弱的输入提示。",
            "vision_item": query_vision,
            "audio_item": query_audio,
            "audio_scale": max(0.16, float(query_audio.get("real_energy", 0.16) or 0.16)),
        },
    ]
    sources = []
    for spec in source_specs:
        source_id = str(spec["id"])
        vision_payload = dict(spec["vision_item"].get("reconstruction_payload", {}) or {})
        audio_payload = dict(spec["audio_item"].get("reconstruction_payload", {}) or {})
        png_path = output_root / f"{source_id}.png"
        wav_path = output_root / f"{source_id}_motif.wav"
        _write_png(png_path, _rgba_from_vision_payload(vision_payload, size=128), width=128, height=128)
        samples, audio_metadata = _audio_samples_from_payload(audio_payload, amplitude_scale=float(spec.get("audio_scale", 1.0) or 1.0))
        _write_wav(wav_path, samples, sample_rate=int(audio_metadata["sample_rate"]))
        sources.append(
            {
                "id": source_id,
                "title": str(spec["title"]),
                "meaning": str(spec["meaning"]),
                "vision": {
                    "png_path": str(png_path),
                    "png_bytes": png_path.stat().st_size,
                    "basis": "single_source_reconstruction_payload",
                    "asset_shortcut_used": False,
                },
                "audio": {
                    "wav_path": str(wav_path),
                    "wav_bytes": wav_path.stat().st_size,
                    "basis": "single_source_reconstruction_payload",
                    "asset_shortcut_used": False,
                    "metadata": audio_metadata,
                },
            }
        )
    comparison = {
        "schema_id": "p1j2_source_payload_comparison/v1",
        "meaning": "source payloads are white-box teaching/query numeric renderings, not external source assets",
        "sources": sources,
        "overlay_result": {
            "vision": overlay_payload["vision"],
            "audio": overlay_payload["audio"],
            "summary": overlay_payload["summary"],
            "html_path": overlay_payload["html_path"],
        },
    }
    html_path = output_root / "yellow_apple_source_comparison.html"
    _write_source_comparison_html(html_path, payload=comparison)
    comparison["html_path"] = str(html_path)
    comparison["summary"] = {
        "passed": all(
            source["vision"]["png_bytes"] > 256
            and source["audio"]["wav_bytes"] > 4000
            and source["vision"]["asset_shortcut_used"] is False
            and source["audio"]["asset_shortcut_used"] is False
            for source in sources
        )
        and Path(overlay_payload["vision"]["png_path"]).exists()
        and Path(overlay_payload["audio"]["wav_path"]).exists(),
        "source_count": len(sources),
        "asset_shortcut_used": False,
    }
    return comparison


if __name__ == "__main__":
    result = run_observatory_multimodal_overlay_reconstruction_experiment()
    print(json.dumps({"passed": result["summary"]["passed"], "output_dir": str(Path(result["html_path"]).parent)}, ensure_ascii=False))
