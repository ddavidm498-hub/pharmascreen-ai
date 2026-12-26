from pharma.chemistry.descriptors import compute_descriptors, standardize_smiles


def test_aspirin_descriptors_and_canonical_smiles():
    res = compute_descriptors("CC(=O)Oc1ccccc1C(=O)O")
    assert res.valid is True
    assert res.error is None
    assert res.canonical_smiles == "CC(=O)Oc1ccccc1C(=O)O"
    assert res.descriptors["heavy_atoms"] == 13
    assert 179.0 < float(res.descriptors["mol_wt"]) < 181.0
    assert res.morgan_bits_on is not None and res.morgan_bits_on > 0


def test_salt_stripping_toggles_cleanly():
    # Sodium benzoate-like salt form
    mol_stripped, can_stripped, err_stripped = standardize_smiles("c1ccccc1C(=O)[O-].[Na+]", strip_salts=True)
    assert err_stripped is None
    assert mol_stripped is not None
    assert can_stripped == "O=C([O-])c1ccccc1"

    mol_kept, can_kept, err_kept = standardize_smiles("c1ccccc1C(=O)[O-].[Na+]", strip_salts=False)
    assert err_kept is None
    assert mol_kept is not None
    assert can_kept is not None and "." in can_kept


def test_invalid_and_empty_smiles_are_reported():
    for bad in ("", "   ", "NOT_A_SMILES_###"):
        res = compute_descriptors(bad)
        assert res.valid is False
        assert res.canonical_smiles is None
        assert res.descriptors == {}
        assert res.error is not None
