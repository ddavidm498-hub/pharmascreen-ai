from __future__ import annotations

from typing import Any
from rdkit import Chem
from rdkit.Chem import Crippen, Descriptors, Lipinski, rdMolDescriptors


def standardize_and_describe(smiles: str) -> dict[str, Any]:
    mol = Chem.MolFromSmiles(smiles)
    if mol is None:
        return {
            "is_valid": False,
            "error": "RDKit could not parse SMILES",
            "canonical_smiles": None,
            "inchikey": None,
        }

    canonical_smiles = Chem.MolToSmiles(mol, canonical=True)
    inchikey = Chem.MolToInchiKey(mol)

    return {
        "is_valid": True,
        "error": None,
        "canonical_smiles": canonical_smiles,
        "inchikey": inchikey,
        "formula": rdMolDescriptors.CalcMolFormula(mol),
        "mol_wt": round(Descriptors.MolWt(mol), 4),
        "clogp": round(Crippen.MolLogP(mol), 4),
        "tpsa": round(rdMolDescriptors.CalcTPSA(mol), 4),
        "hbd": int(Lipinski.NumHDonors(mol)),
        "hba": int(Lipinski.NumHAcceptors(mol)),
        "rotatable_bonds": int(Lipinski.NumRotatableBonds(mol)),
    }
