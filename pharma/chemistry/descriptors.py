from __future__ import annotations

from dataclasses import dataclass
from typing import Any

try:
    from rdkit import Chem
    from rdkit.Chem import Crippen, Descriptors, Lipinski, QED, rdFingerprintGenerator, rdMolDescriptors
    from rdkit.Chem.MolStandardize import rdMolStandardize
    _RDKIT_IMPORT_ERROR: Exception | None = None
except Exception as exc:  # pragma: no cover
    Chem = None  # type: ignore[assignment]
    rdMolStandardize = None  # type: ignore[assignment]
    _RDKIT_IMPORT_ERROR = exc


@dataclass(frozen=True)
class DescriptorResult:
    input_smiles: str
    canonical_smiles: str | None
    valid: bool
    error: str | None
    descriptors: dict[str, float | int | None]
    morgan_bits_on: int | None


def standardize_smiles(smiles: str, strip_salts: bool = True) -> tuple[Any, str | None, str | None]:
    if Chem is None or rdMolStandardize is None:
        return None, None, f"RDKit unavailable: {_RDKIT_IMPORT_ERROR}"
    cleaned = (smiles or "").strip()
    if not cleaned:
        return None, None, "Empty SMILES string"
    mol = Chem.MolFromSmiles(cleaned)
    if mol is None:
        return None, None, "Invalid SMILES structure"
    if strip_salts:
        largest = rdMolStandardize.LargestFragmentChooser()
        mol = largest.choose(mol)
    canonical = Chem.MolToSmiles(mol, canonical=True)
    return mol, canonical, None


def compute_descriptors(smiles: str, strip_salts: bool = True, radius: int = 2, n_bits: int = 2048) -> DescriptorResult:
    mol, canonical, err = standardize_smiles(smiles, strip_salts=strip_salts)
    if mol is None or canonical is None:
        return DescriptorResult(
            input_smiles=smiles,
            canonical_smiles=None,
            valid=False,
            error=err,
            descriptors={},
            morgan_bits_on=None,
        )

    gen = rdFingerprintGenerator.GetMorganGenerator(radius=radius, fpSize=n_bits)
    fp = gen.GetFingerprint(mol)

    desc: dict[str, Any] = {
        "mol_wt": round(float(Descriptors.MolWt(mol)), 4),
        "exact_mass": round(float(Descriptors.ExactMolWt(mol)), 6),
        "clogp": round(float(Crippen.MolLogP(mol)), 4),
        "tpsa": round(float(Descriptors.TPSA(mol)), 4),
        "hbd": int(Lipinski.NumHDonors(mol)),
        "hba": int(Lipinski.NumHAcceptors(mol)),
        "rotatable_bonds": int(Lipinski.NumRotatableBonds(mol)),
        "ring_count": int(mol.GetNumHeavyAtoms() if False else Lipinski.RingCount(mol)),
        "heavy_atoms": int(mol.GetNumHeavyAtoms()),
        "qed": round(float(QED.qed(mol)), 4),
        "formula": rdMolDescriptors.CalcMolFormula(mol),
    }

    return DescriptorResult(
        input_smiles=smiles,
        canonical_smiles=canonical,
        valid=True,
        error=None,
        descriptors=desc,
        morgan_bits_on=int(fp.GetNumOnBits()),
    )

def standardize_and_describe(
    smiles: str,
    strip_salts: bool = True,
    radius: int = 2,
    n_bits: int = 2048,
) -> dict[str, Any]:
    """Pipeline-compatible wrapper returning canonical SMILES, validity, formula, and descriptors."""
    res = compute_descriptors(smiles, strip_salts=strip_salts, radius=radius, n_bits=n_bits)
    desc = dict(res.descriptors)
    formula = desc.get("formula")
    if formula is None and res.valid and res.canonical_smiles and Chem is not None:
        mol = Chem.MolFromSmiles(res.canonical_smiles)
        if mol is not None:
            formula = rdMolDescriptors.CalcMolFormula(mol)
    payload: dict[str, Any] = {
        "input_smiles": res.input_smiles,
        "canonical_smiles": res.canonical_smiles,
        "valid": res.valid,
        "is_valid": res.valid,
        "formula": formula,
        "error": res.error,
        "morgan_bits_on": res.morgan_bits_on,
        "mw": desc.get("mol_wt"),
        "logp": desc.get("clogp"),
        "hbd": desc.get("hbd"),
        "hba": desc.get("hba"),
        "tpsa": desc.get("tpsa"),
        "qed": desc.get("qed"),
    }
    payload.update(desc)
    payload.setdefault("formula", formula)
    return payload
