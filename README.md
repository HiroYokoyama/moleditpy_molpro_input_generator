# Molpro Input Generator

A MoleditPy plugin that writes [Molpro](https://www.molpro.net/) input files (`.com`) for the
molecule currently open in the editor.

The dialog follows the house style of the existing non-Pro input
generators (Psi4 / NWChem / MOPAC): grouped settings, charge and
multiplicity derived automatically from the current molecule, an
editable preview, user presets, and **Save Input File...** — plus
**Submit to Cluster...** when the Job Manager plugin is installed.
It opens from the Plugins menu (`run(mw)` entry) or from
**Extensions → Export → Molpro Input...** (context entry).

## Supported (v0.1.0)

- **Methods:** HF, DFT (Kohn-Sham), MP2, CCSD, CCSD(T), MP2-F12,
  CCSD(T)-F12, CASSCF, MRCI (with a basic active space). For open
  shells (multiplicity > 1) the open-shell commands are written:
  `uccsd`, `uccsd(t)`, `uccsd(t)-f12`, `df-rmp2-f12`
- **DFT functionals:** B3LYP, BLYP, BP86, PBE, PBE0, TPSS, TPSSh,
  M06, M06-2X, M06-L
- **Basis sets:** cc-pVDZ, cc-pVTZ, cc-pVQZ, aug-cc-pVDZ, aug-cc-pVTZ,
  aug-cc-pVQZ, cc-pVDZ-F12, cc-pVTZ-F12, def2-SV(P), def2-SVP,
  def2-TZVP, def2-TZVPP, def2-QZVP, def2-QZVPP (def2 sets emitted
  under Molpro's short names SV(P)/SVP/TZVP/TZVPP/QZVP/QZVPP),
  STO-3G, 3-21G, 6-31G*, 6-31G**, 6-311++G(D,P)
- **Jobs:** single point, geometry optimization (`OPTG`), optimization
  + harmonic frequencies (`FREQUENCIES`), transition-state search
  (`OPTG,ROOT=2,METHOD=QSD`), EOM-CCSD excitations (closed shells
  only)
- **Options:** density fitting (`DF-` prefix; not for open-shell CCSD
  and CCSD(T)), COSMO solvent
  (HF/DFT), `OPTG` max iterations, `FREQUENCIES,SYMM=AUTO`,
  `GPRINT` output options, Mulliken population analysis (`POP`),
  dipole/quadrupole properties (`PROPERTY`)
- Charge and multiplicity (via the `wf,charge=…,spin=…` directive),
  optional memory line, `symmetry,nosym`

Only syntax verified against the official Molpro manual is emitted —
see [design.md](design.md) for the verified keyword table, sources,
and what is deliberately excluded.

## Example output

```
***,Water B3LYP
symmetry,nosym
angstrom
geometry={
3
Water B3LYP
O       0.000000     0.000000     0.117300
H       0.000000     0.757200    -0.469200
H       0.000000    -0.757200    -0.469200
}
basis=TZVP
{ks,b3lyp}
optg
```

## Requirements

- MoleditPy >= 5.0.0, < 6.0.0
- Python >= 3.9, < 3.15
- PySide6-Essentials (provided by MoleditPy)

## Development

```
python -m pytest tests/
```

The generator core (`molpro_input_generator/generator.py`) is pure
Python with no Qt dependency and is covered by golden-file tests in
`tests/golden/`.

## License

LGPL-3.0-or-later. See `LICENSE`.
