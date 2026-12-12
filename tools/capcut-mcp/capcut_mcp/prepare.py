"""Common spec preparation for the CapCut draft and the MP4 render.

normalise (defaults + context-aware looks) -> voice (edge-tts for scenes that only have `narration`,
scene length follows the audio) so both outputs get the same timing.
"""

from __future__ import annotations

from typing import Any

from .common import normalise_spec

GAP = 0.25  # silence after each spoken line, same as tt-affiliate render_video


def clip_plan(sc: dict[str, Any], d: float) -> tuple[float, float, float]:
    """(speed, seconds the clip plays, seconds of held last frame) for a video scene of length d.

    A clip shorter than the scene is slowed down to at most 0.5x; any rest is a frozen last frame.
    Draft and MP4 both call this, so they get the same timing.
    """
    rem = sc.get("_clip_rem")
    if rem is None or rem >= d:
        return 1.0, d, 0.0
    speed = max(rem / d, 0.5)
    play = rem / speed
    return speed, play, d - play


def prepare_spec(spec: dict[str, Any]) -> dict[str, Any]:
    s = normalise_spec(spec)
    gender = None
    for sc in s["scenes"]:
        narration = (sc.get("narration") or "").strip()
        if narration and not sc.get("audio"):
            from . import voice
            gender = gender or s.get("voice_gender") or voice.pick_voice(
                s.get("category", ""), s.get("product_name", "") or s.get("name", ""))
            sc["audio"] = str(voice.synthesize(narration, gender))
        if sc.get("audio"):
            from . import voice
            from .common import fetch_media
            need = voice.audio_seconds(fetch_media(sc["audio"])) + GAP
            if sc["duration"] < need:  # never cut a spoken line short
                old = sc["duration"]
                sc["duration"] = round(need, 3)
                for t in sc["texts"]:
                    if abs(float(t["end"]) - old) < 1e-6:  # only texts that followed the scene length
                        t["end"] = sc["duration"]
        if sc.get("media"):
            from . import voice
            from .common import fetch_media, is_video
            m = fetch_media(sc["media"])
            if is_video(m):  # measured once here; trim_start counts against the clip
                rem = voice.audio_seconds(m) - float(sc.get("trim_start", 0))
                if rem < 0.1:
                    raise ValueError(f"trim_start {sc.get('trim_start')} vượt quá độ dài clip {sc['media']}")
                sc["_clip_rem"] = rem
    return s
