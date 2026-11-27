"""Decide whether a candidate model replaces the champion."""

from __future__ import annotations


def promotion_decision(
    candidate_f1: float,
    champion_f1: float | None,
    inference_ms: float,
    threshold_ms: float,
) -> dict:
    """Promote when F1 matches the champion and inference stays under the limit.

    The first model has no champion, so only the inference-time check applies.
    Matching the champion is enough: the new rows reflect current production data.
    """
    reasons = []
    if inference_ms >= threshold_ms:
        reasons.append(
            f"inference time {inference_ms:.1f} ms is not under {threshold_ms:.0f} ms"
        )
    if champion_f1 is not None and candidate_f1 < champion_f1:
        reasons.append(f"F1 {candidate_f1:.4f} is below champion F1 {champion_f1:.4f}")
    if not reasons and champion_f1 is None:
        reason = "No champion is registered yet and inference time is under the threshold."
    elif not reasons:
        reason = "Candidate F1 matches the champion and inference time is under the threshold."
    else:
        reason = "; ".join(reasons)
    return {
        "promote": not reasons,
        "reason": reason,
        "candidate_f1": float(candidate_f1),
        "champion_f1": None if champion_f1 is None else float(champion_f1),
        "inference_ms": float(inference_ms),
    }
