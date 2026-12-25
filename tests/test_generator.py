"""Golden and validation tests for the pure-Python Molpro generator."""

from pathlib import Path

import pytest

from molpro_input_generator.generator import (
    BASIS_SETS,
    FUNCTIONALS,
    Atom,
    MolproSettings,
    generate_input,
)

GOLDEN = Path(__file__).parent / "golden"

WATER = [
    Atom("O", 0.0, 0.0, 0.1173),
    Atom("H", 0.0, 0.7572, -0.4692),
    Atom("H", 0.0, -0.7572, -0.4692),
]

METHYL = [  # CH3 radical: 9 electrons, doublet
    Atom("C", 0.0, 0.0, 0.0),
    Atom("H", 1.0790, 0.0, 0.0),
    Atom("H", -0.5395, 0.9344, 0.0),
    Atom("H", -0.5395, -0.9344, 0.0),
]


def check_golden(name, atoms, settings):
    expected = (GOLDEN / name).read_text(encoding="utf-8")
    assert generate_input(atoms, settings) == expected


def test_hf_single_point_golden():
    check_golden("water_hf_sp.com", WATER, MolproSettings(title="Water HF"))


def test_dft_opt_golden():
    settings = MolproSettings(method="DFT", functional="B3LYP",
                              basis="def2-TZVP", job="opt", title="Water B3LYP")
    check_golden("water_b3lyp_opt.com", WATER, settings)


def test_mp2_freq_golden():
    settings = MolproSettings(method="MP2", basis="cc-pVTZ", job="freq",
                              title="Water MP2")
    check_golden("water_mp2_freq.com", WATER, settings)


def test_ccsdt_cation_memory_golden():
    # OH radical cation is overkill; use water cation: 9 electrons, doublet.
    settings = MolproSettings(method="CCSD(T)", charge=1, multiplicity=2,
                              memory_mw=32, title="Water cation CCSD(T)")
    check_golden("water_cation_ccsdt.com", WATER, settings)


def test_uks_open_shell_golden():
    settings = MolproSettings(method="DFT", functional="PBE0",
                              multiplicity=2, title="Methyl radical PBE0")
    check_golden("methyl_pbe0_uks.com", METHYL, settings)


def test_hf_doublet_wf_golden():
    settings = MolproSettings(multiplicity=2, title="Methyl radical HF")
    check_golden("methyl_hf_wf.com", METHYL, settings)


def test_df_mp2_opt_golden():
    settings = MolproSettings(method="MP2", use_df=True, job="opt",
                              title="Water DF-MP2")
    check_golden("water_df_mp2_opt.com", WATER, settings)


def test_ccsdt_f12_golden():
    settings = MolproSettings(method="CCSD(T)-F12", basis="cc-pVTZ-F12",
                              title="Water CCSD(T)-F12")
    check_golden("water_ccsdt_f12.com", WATER, settings)


def test_casscf_golden():
    settings = MolproSettings(method="CASSCF", cas_active_electrons=6,
                              cas_active_orbitals=5, title="Water CASSCF")
    check_golden("water_casscf.com", WATER, settings)


def test_mrci_golden():
    settings = MolproSettings(method="MRCI", cas_active_electrons=6,
                              cas_active_orbitals=5, title="Water MRCI")
    check_golden("water_mrci.com", WATER, settings)


def test_eom_ccsd_golden():
    settings = MolproSettings(method="CCSD", job="eom", eom_states=3,
                              title="Water EOM-CCSD")
    check_golden("water_eom_ccsd.com", WATER, settings)


def test_cosmo_golden():
    settings = MolproSettings(method="DFT", functional="B3LYP",
                              cosmo_epsilon=78.39, title="Water COSMO")
    check_golden("water_cosmo.com", WATER, settings)


def test_ts_search_golden():
    settings = MolproSettings(job="ts", title="Water TS search")
    check_golden("water_ts.com", WATER, settings)


def test_analysis_golden():
    settings = MolproSettings(print_basis=True, print_orbitals=True,
                              population=True, properties=True,
                              title="Water analysis")
    check_golden("water_analysis.com", WATER, settings)


@pytest.mark.parametrize("method,token", [
    ("HF", "{df-hf}"),
    ("MP2", "{df-mp2}"),
    ("CCSD", "{df-ccsd}"),
    ("CCSD(T)", "{df-ccsd(t)}"),
])
def test_density_fitting_tokens(method, token):
    settings = MolproSettings(method=method, use_df=True)
    text = generate_input(WATER, settings)
    assert token in text
    if method != "HF":
        assert "{df-hf}" in text  # the reference step is fitted too


def test_df_ks_and_df_casscf_tokens():
    text = generate_input(
        WATER, MolproSettings(method="DFT", use_df=True))
    assert "{df-ks,b3lyp}" in text
    settings = MolproSettings(method="CASSCF", use_df=True,
                              cas_active_electrons=6, cas_active_orbitals=5)
    text = generate_input(WATER, settings)
    assert "{df-casscf; closed,2; occ,7; wf,10,1,0}" in text


@pytest.mark.parametrize("multiplicity,charge", [(2, 0), (4, 0), (3, 1)])
@pytest.mark.parametrize("method,use_df,reference,command", [
    ("CCSD", False, "hf", "{uccsd}"),
    ("CCSD(T)", False, "hf", "{uccsd(t)}"),
    ("CCSD(T)-F12", False, "hf", "{uccsd(t)-f12}"),
    ("MP2-F12", False, "hf", "{df-rmp2-f12}"),
    ("MP2", False, "hf", "{mp2}"),  # also takes an open-shell reference
    ("MP2", True, "df-hf", "{df-rmp2}"),
])
def test_open_shell_correlation_commands(
        method, use_df, reference, command, multiplicity, charge):
    # The plain commands start Molpro's closed-shell programs.
    settings = MolproSettings(
        method=method, use_df=use_df, basis="cc-pVDZ-F12",
        multiplicity=multiplicity, charge=charge)
    lines = generate_input(METHYL, settings).splitlines()
    assert lines[-2:] == [
        f"{{{reference}; wf,charge={charge},spin={multiplicity - 1}}}",
        command,
    ]


@pytest.mark.parametrize("method,command", [
    ("CCSD", "{ccsd}"),
    ("CCSD(T)", "{ccsd(t)}"),
    ("CCSD(T)-F12", "{ccsd(t)-f12}"),
    ("MP2-F12", "{mp2-f12}"),
])
def test_closed_shell_ion_keeps_the_closed_shell_commands(method, command):
    settings = MolproSettings(
        method=method, basis="cc-pVDZ-F12", charge=1, multiplicity=1)
    assert generate_input(METHYL, settings).splitlines()[-1] == command


@pytest.mark.parametrize("method", ["CCSD", "CCSD(T)"])
def test_open_shell_ccsd_refuses_density_fitting(method):
    settings = MolproSettings(method=method, use_df=True, multiplicity=2)
    with pytest.raises(ValueError, match="open-shell"):
        generate_input(METHYL, settings)


def test_eom_ccsd_refuses_open_shells():
    settings = MolproSettings(
        method="CCSD", job="eom", eom_states=3, multiplicity=2)
    with pytest.raises(ValueError, match="closed shells"):
        generate_input(METHYL, settings)


def test_optg_maxit_and_freq_symm_auto():
    settings = MolproSettings(job="opt", optg_maxit=25)
    assert "optg,maxit=25" in generate_input(WATER, settings)
    settings = MolproSettings(method="MP2", job="freq", freq_symm_auto=True)
    text = generate_input(WATER, settings)
    assert "frequencies,symm=auto" in text.splitlines()


def test_gprint_civector_and_mp2_f12():
    settings = MolproSettings(method="CASSCF", cas_active_electrons=6,
                              cas_active_orbitals=5, print_civector=True)
    assert "gprint,civector" in generate_input(WATER, settings)
    settings = MolproSettings(method="MP2-F12", basis="aug-cc-pVTZ")
    text = generate_input(WATER, settings)
    assert "{mp2-f12}" in text
    assert "{hf}" in text  # conventional (non-DF) reference


def test_expansion_validation_errors():
    with pytest.raises(ValueError):  # DF not used for F12 methods
        generate_input(WATER, MolproSettings(
            method="CCSD(T)-F12", basis="cc-pVTZ-F12", use_df=True))
    with pytest.raises(ValueError):  # DF not used for MRCI
        generate_input(WATER, MolproSettings(
            method="MRCI", use_df=True, cas_active_electrons=6,
            cas_active_orbitals=5))
    with pytest.raises(ValueError):  # F12 needs an AVnZ / VnZ-F12 basis
        generate_input(WATER, MolproSettings(method="MP2-F12"))
    with pytest.raises(ValueError):  # COSMO only for HF/DFT
        generate_input(WATER, MolproSettings(method="MP2", cosmo_epsilon=78.4))
    with pytest.raises(ValueError):  # negative epsilon
        generate_input(WATER, MolproSettings(cosmo_epsilon=-1.0))
    with pytest.raises(ValueError):  # CASSCF without an active space
        generate_input(WATER, MolproSettings(method="CASSCF"))
    with pytest.raises(ValueError):  # active electrons exceed the total
        generate_input(WATER, MolproSettings(
            method="CASSCF", cas_active_electrons=12, cas_active_orbitals=6))
    with pytest.raises(ValueError):  # active space parity vs. spin
        generate_input(WATER, MolproSettings(
            method="CASSCF", cas_active_electrons=6, cas_active_orbitals=5,
            multiplicity=2))
    with pytest.raises(ValueError):  # EOM needs CCSD, not CCSD(T)
        generate_input(WATER, MolproSettings(
            method="CCSD(T)", job="eom", eom_states=3))
    with pytest.raises(ValueError):  # EOM needs a state count
        generate_input(WATER, MolproSettings(method="CCSD", job="eom"))
    with pytest.raises(ValueError):  # EOM states without the EOM job
        generate_input(WATER, MolproSettings(method="CCSD", eom_states=3))
    with pytest.raises(ValueError):  # SYMM=AUTO only with frequencies
        generate_input(WATER, MolproSettings(job="opt", freq_symm_auto=True))
    with pytest.raises(ValueError):  # MAXIT only with optimization jobs
        generate_input(WATER, MolproSettings(optg_maxit=10))
    with pytest.raises(ValueError):  # POP not offered for CCSD(T)
        generate_input(WATER, MolproSettings(method="CCSD(T)", population=True))
    with pytest.raises(ValueError):  # PROPERTY only for HF/DFT
        generate_input(WATER, MolproSettings(method="MP2", properties=True))


def test_no_nosym_and_no_title_defaults():
    text = generate_input(WATER, MolproSettings(use_nosym=False))
    assert "symmetry,nosym" not in text
    assert text.splitlines()[0] == "***,MoleditPy Molpro input"
    assert "memory," not in text


@pytest.mark.parametrize("label,emitted", sorted(BASIS_SETS.items()))
def test_every_basis_spelling_is_emitted(label, emitted):
    text = generate_input(WATER, MolproSettings(basis=label))
    assert f"basis={emitted}" in text.splitlines()


@pytest.mark.parametrize("functional,token", sorted(FUNCTIONALS.items()))
def test_every_functional_is_emitted(functional, token):
    settings = MolproSettings(method="DFT", functional=functional)
    text = generate_input(WATER, settings)
    assert f"{{ks,{token}}}" in text


def test_validation_errors():
    with pytest.raises(ValueError):
        generate_input([], MolproSettings())
    with pytest.raises(ValueError):
        generate_input([Atom("Xx", 0, 0, 0)], MolproSettings())
    with pytest.raises(ValueError):  # singlet water cation: odd electron count
        generate_input(WATER, MolproSettings(charge=1, multiplicity=1))
    with pytest.raises(ValueError):  # triplet for a 10-electron closed shell ok,
        generate_input(WATER, MolproSettings(charge=3))  # but charge 3 is not
    with pytest.raises(ValueError):
        generate_input(WATER, MolproSettings(method="CISD"))
    with pytest.raises(ValueError):
        generate_input(WATER, MolproSettings(basis="def2-TZVPPD"))
    with pytest.raises(ValueError):
        generate_input(WATER, MolproSettings(job="scan"))
    with pytest.raises(ValueError):
        generate_input(WATER, MolproSettings(memory_mw=-1))


@pytest.mark.parametrize("extra", [
    {"method": "CASSCF", "cas_active_electrons": 6, "cas_active_orbitals": 5},
    {"method": "MRCI", "cas_active_electrons": 6, "cas_active_orbitals": 5},
    {"method": "CCSD", "job": "eom", "eom_states": 3},
])
def test_single_irrep_inputs_need_nosym(extra):
    with pytest.raises(ValueError, match="symmetry,nosym"):
        generate_input(WATER, MolproSettings(use_nosym=False, **extra))
    assert "symmetry,nosym" in generate_input(WATER, MolproSettings(**extra))


def test_title_cannot_shift_the_atom_lines():
    text = generate_input(WATER, MolproSettings(title="a; b {c}\n! d"))
    lines = text.splitlines()
    assert lines[0] == "***,a b c d"
    start = lines.index("geometry={")
    assert lines[start + 1:start + 3] == ["3", "a b c d"]
    assert lines[start + 3].startswith("O ")
    assert lines[start + 6] == "}"


@pytest.mark.parametrize("symbol", [
    "Sc", "Ti", "V", "Cr", "Mn", "Co", "Ni", "Cu", "Ga", "Ge", "As", "Se", "Kr",
])
def test_elements_up_to_krypton_are_accepted(symbol):
    """Regression: only Fe, Zn and Br were known beyond Ca."""
    from molpro_input_generator.generator import ATOMIC_NUMBERS

    multiplicity = 1 + ATOMIC_NUMBERS[symbol] % 2
    text = generate_input([Atom(symbol, 0.0, 0.0, 0.0)],
                          MolproSettings(multiplicity=multiplicity))
    assert symbol in text


def test_atomic_numbers_are_in_order_up_to_krypton():
    from molpro_input_generator.generator import ATOMIC_NUMBERS

    assert sorted(ATOMIC_NUMBERS.values()) == [*range(1, 37), 53]


def test_element_without_an_all_electron_basis_is_refused():
    with pytest.raises(ValueError, match="Unsupported element"):
        generate_input([Atom("Pd", 0.0, 0.0, 0.0)], MolproSettings())
