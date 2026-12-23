from pharma.ranking.scorer import RankingWeights, score_candidate


def test_invalid_compound_flagged_and_penalized():
    bad = {"compound_id": "BAD-001", "name": "InvalidSmiles", "is_valid": 0}
    good = {
        "compound_id": "REF-001",
        "name": "Aspirin",
        "is_valid": 1,
        "mol_wt": 180.16,
        "clogp": 1.31,
    }
    good_pred = {"is_valid": True, "prob_class_1": 0.85, "in_applicability_domain": True}

    bad_score = score_candidate(bad, None)
    good_score = score_candidate(good, good_pred)

    assert "invalid_structure" in bad_score["flags"]
    assert "no_model_prediction" in bad_score["flags"]
    assert good_score["composite_prioritisation_index"] > bad_score["composite_prioritisation_index"]


def test_ood_prediction_adds_warning_flag():
    comp = {"compound_id": "C-2", "is_valid": 1, "mol_wt": 250.0, "clogp": 2.1}
    ood_pred = {"is_valid": True, "prob_class_1": 0.9, "in_applicability_domain": False}
    out = score_candidate(comp, ood_pred, weights=RankingWeights())
    assert "outside_applicability_domain" in out["flags"]
