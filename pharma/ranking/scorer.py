from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RankingWeights:
    validity: float = 0.25
    physicochemical_fit: float = 0.25
    model_probability: float = 0.25
    applicability_domain: float = 0.25

    def normalized(self) -> dict[str, float]:
        total = self.validity + self.physicochemical_fit + self.model_probability + self.applicability_domain
        if total <= 0:
            raise ValueError("Weights must sum to a positive number.")
        return {
            "validity": self.validity / total,
            "physicochemical_fit": self.physicochemical_fit / total,
            "model_probability": self.model_probability / total,
            "applicability_domain": self.applicability_domain / total,
        }


def score_candidate(
    compound: dict[str, Any],
    prediction: dict[str, Any] | None = None,
    weights: RankingWeights = RankingWeights(),
) -> dict[str, Any]:
    w = weights.normalized()
    missing_flags: list[str] = []

    valid_score = 1.0 if compound.get("is_valid") else 0.0
    if not compound.get("is_valid"):
        missing_flags.append("invalid_structure")

    mw = compound.get("mol_wt")
    logp = compound.get("clogp")
    if mw is None or logp is None:
        physchem_score = 0.0
        missing_flags.append("missing_descriptors")
    else:
        mw_ok = 1.0 if 150.0 <= float(mw) <= 500.0 else 0.4
        logp_ok = 1.0 if -0.5 <= float(logp) <= 5.0 else 0.4
        physchem_score = 0.5 * (mw_ok + logp_ok)

    if prediction and prediction.get("is_valid"):
        prob_score = float(prediction.get("prob_class_1", 0.0))
        in_ad = bool(prediction.get("in_applicability_domain", False))
        ad_score = 1.0 if in_ad else 0.2
        if not in_ad:
            missing_flags.append("outside_applicability_domain")
    else:
        prob_score = 0.0
        ad_score = 0.0
        missing_flags.append("no_model_prediction")

    composite_display = round(
        w["validity"] * valid_score
        + w["physicochemical_fit"] * physchem_score
        + w["model_probability"] * prob_score
        + w["applicability_domain"] * ad_score,
        4,
    )

    return {
        "compound_id": compound.get("compound_id"),
        "name": compound.get("name") or "",
        "weights": w,
        "evidence_streams": {
            "validity": valid_score,
            "physicochemical_fit": round(physchem_score, 4),
            "model_probability": round(prob_score, 4),
            "applicability_domain": ad_score,
        },
        "composite_prioritisation_index": composite_display,
        "flags": missing_flags,
        "disclaimer": "Exploratory prioritisation only; inspect individual streams and warnings.",
    }
