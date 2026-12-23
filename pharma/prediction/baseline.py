from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
import pickle
from typing import Any

import numpy as np
from rdkit import Chem, DataStructs
from rdkit.Chem import AllChem
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, roc_auc_score
from sklearn.model_selection import GroupShuffleSplit


def smiles_to_morgan_fp(smiles: str, radius: int = 2, n_bits: int = 1024):
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return None
    return AllChem.GetMorganFingerprintAsBitVect(mol, radius, nBits=n_bits)


def _fp_to_array(fp, n_bits: int = 1024) -> np.ndarray:
    arr = np.zeros((n_bits,), dtype=np.float32)
    DataStructs.ConvertToNumpyArray(fp, arr)
    return arr


@dataclass
class BaselineArtifacts:
    model: RandomForestClassifier
    train_fps: list[Any]
    ad_similarity_threshold: float
    endpoint_name: str
    n_bits: int = 1024
    radius: int = 2


def train_group_split_baseline(
    records: list[dict[str, Any]],
    endpoint_name: str = "demo_endpoint",
    ad_similarity_threshold: float = 0.35,
    random_state: int = 42,
) -> tuple[BaselineArtifacts, dict[str, Any]]:
    fps, X_list, y_list, groups = [], [], [], []
    for r in records:
        fp = smiles_to_morgan_fp(r["smiles"])
        if fp is None:
            continue
        fps.append(fp)
        X_list.append(_fp_to_array(fp))
        y_list.append(int(r["label"]))
        groups.append(str(r.get("group", r["smiles"])))

    if len(set(y_list)) < 2 or len(y_list) < 6:
        raise ValueError("Need at least 6 valid records and both classes (0/1).")

    X = np.vstack(X_list)
    y = np.array(y_list, dtype=int)
    splitter = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=random_state)
    train_idx, test_idx = next(splitter.split(X, y, groups=np.array(groups)))

    clf = RandomForestClassifier(
        n_estimators=200,
        random_state=random_state,
        class_weight="balanced",
        n_jobs=-1,
    )
    clf.fit(X[train_idx], y[train_idx])

    y_test = y[test_idx]
    y_pred = clf.predict(X[test_idx])
    metrics: dict[str, Any] = {
        "n_total": int(len(y)),
        "n_train": int(len(train_idx)),
        "n_test": int(len(test_idx)),
        "accuracy_holdout": float(accuracy_score(y_test, y_pred)),
        "roc_auc_holdout": float(roc_auc_score(y_test, clf.predict_proba(X[test_idx])[:, 1]))
        if len(set(y_test)) > 1
        else None,
    }

    artifacts = BaselineArtifacts(
        model=clf,
        train_fps=[fps[i] for i in train_idx],
        ad_similarity_threshold=ad_similarity_threshold,
        endpoint_name=endpoint_name,
    )
    return artifacts, metrics


def predict_with_ad(artifacts: BaselineArtifacts, smiles: str) -> dict[str, Any]:
    fp = smiles_to_morgan_fp(smiles, radius=artifacts.radius, n_bits=artifacts.n_bits)
    if fp is None:
        return {"is_valid": False, "error": "Invalid SMILES", "in_applicability_domain": False}

    sims = DataStructs.BulkTanimotoSimilarity(fp, artifacts.train_fps)
    max_sim = max(sims) if sims else 0.0
    in_ad = bool(max_sim >= artifacts.ad_similarity_threshold)
    x = _fp_to_array(fp, n_bits=artifacts.n_bits).reshape(1, -1)

    return {
        "is_valid": True,
        "endpoint": artifacts.endpoint_name,
        "prob_class_1": round(float(artifacts.model.predict_proba(x)[0, 1]), 4),
        "max_train_tanimoto": round(float(max_sim), 4),
        "ad_threshold": artifacts.ad_similarity_threshold,
        "in_applicability_domain": in_ad,
        "warning": None if in_ad else "Outside applicability domain: interpret with caution.",
    }


def save_artifacts_and_card(
    artifacts: BaselineArtifacts,
    metrics: dict[str, Any],
    model_path: str | Path,
    card_path: str | Path,
) -> None:
    m_path = Path(model_path)
    m_path.parent.mkdir(parents=True, exist_ok=True)
    with m_path.open("wb") as f:
        pickle.dump(artifacts, f)

    c_path = Path(card_path)
    c_path.parent.mkdir(parents=True, exist_ok=True)
    card = {
        "endpoint": artifacts.endpoint_name,
        "model_type": "RandomForestClassifier (Morgan FP baseline)",
        "split_strategy": "GroupShuffleSplit",
        "applicability_domain": {
            "metric": "max Tanimoto similarity to training set",
            "threshold": artifacts.ad_similarity_threshold,
        },
        "metrics": metrics,
        "intended_use": "Research prioritisation prototype only; not clinical or regulatory evidence.",
    }
    c_path.write_text(json.dumps(card, indent=2), encoding="utf-8")
