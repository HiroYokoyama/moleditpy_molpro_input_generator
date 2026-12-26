# Molpro Input Generator — design and manual verification

Version 0.1.0. Scope rule (Hiro's decision, 2026-11-28): **famous
methods only, and only syntax verified against the official Molpro
manual** (https://www.molpro.net/manual/). Anything not verified is
excluded and listed at the bottom. Molpro itself was not run (no
licence on this machine), so every emitted token below traces to a
manual page, not to a test run.

## Verified constructs (everything the generator can emit)

| Construct | Emitted form | Manual source |
|---|---|---|
| Title line | `***,<title>` | General program structure: "A typical MOLPRO input has the following structure: `***,title`" — https://www.molpro.net/manual/doku.php?do=export_xhtml&id=general_program_structure |
| Memory | `memory,<n>,m` | Same page ("`memory,4,m` — memory specification"); also the basis-set-extrapolation example uses `memory,32,m` — https://www.molpro.net/manual/doku.php?id=basis_set_extrapolation& |
| No symmetry | `symmetry,nosym` before GEOMETRY | Molecular geometry: GEOMETRY "must come after" SYMMETRY/ORIENT/ANGSTROM; NOSYM is a SYMMETRY option ("the NOSYM option is implied automatically" for DF methods) — https://www.molpro.net/manual/doku.php?id=molecular_geometry& ; the frequency quickstart advises "the nosym directive as first line in the geometry input" — https://www.theochem.ru.nl/molpro/molpro2006.1/doc/quickstart/node25.html |
| Units | `angstrom` before GEOMETRY | Molecular geometry: "`ANGSTROM` Forces bond lengths … to use the values as a number of Ångstrom, rather than Bohr" and GEOMETRY must come after it (same URL as above) |
| Geometry block | `geometry={` … `}` | General program structure: "`geometry={...}` — geometry specification" (same URL as title) |
| XYZ format inside the block | first line = atom count, second line = title, then `El x y z` per atom, coordinates in Ångström | Molecular geometry: "a geometry specification where the first line is a single integer will be recognized as XYZ format"; worked example with count/title/cartesian lines in the PES generators chapter — https://www.molpro.net/manual/doku.php?id=pes_generators ; FAQ: "By default, xyz input is in Angstrom, while z-matrix coordinates are in atomic units" — https://www.molpro.net/manual/doku.php?do=export_xhtml&id=general_hints_-_frequently_asked_questions |
| Basis, one-line | `basis=<name>` | Basis input: "`BASIS=`*basis*" / "basis=*name* refers to the basis set name in the library" — https://www.molpro.net/manual/doku.php?id=basis_input&s[]=even and Quickstart §5.2 (theochem.ru.nl mirror) |
| Basis: cc-pVDZ / cc-pVTZ / cc-pVQZ | full names emitted as-is | Quickstart: "denoted cc-pVDZ (double zeta), cc-pVTZ (triple zeta), cc-pVQZ (quadruple zeta). These names can be used directly" (URLs above) |
| Basis: aug-cc-pVDZ / aug-cc-pVTZ | full names emitted as-is | Quickstart: "augmented correlation-consistent basis sets, denoted aug-cc-pVDZ, aug-cc-pVTZ etc." (URLs above) |
| Basis: def2 family | UI labels def2-SVP / def2-TZVP / def2-TZVPP / def2-QZVP emit the Molpro short names `SVP` / `TZVP` / `TZVPP` / `QZVP` | Basis input: "The Turbomole def2 family of basis sets, `SV(P)`, `SVP`, `TZVP`, `TZVPP`, `QZVP`, and `QZVPP`" with the short-name→full-name table (TZVPP → def2-TZVPP) — https://www.molpro.net/manual/doku.php?do=export_raw&id=basis_input |
| Basis: Pople | `6-31G*`, `6-311++G(D,P)` emitted as-is | Basis input / Default basis sets: "Most of the Pople basis sets, using their standard names (e.g., 6-31G*, 6-311++G(D,P), etc.)" — https://www.molpro.net/manual/doku.php?id=basis_input&s[]=even |
| Charge / spin | `wf,charge=<q>,spin=<2S>` directive inside the method block | General program structure: "`WF`,[`NELEC=`*nelec*],[`SYM[METRY]=`*irrep*],[`spin=`*spin*],[`CHARGE=`*charge*] … *spin* equals 2×S"; worked example `wf,charge=1,spin=2` in the manual (The SCF program, export_code page) — https://www.molpro.net/manual/doku.php?do=export_xhtml&id=general_program_structure |
| HF | `{hf}` (block; `; wf,…` appended when charge/spin are non-default) | SCF examples use `{hf … wf,15,3,1}` with curly brackets enclosing the command block — https://www.theochem.ru.nl/molpro/molpro2006.1/doc/quickstart/node11.html ; Quickstart method list: "rhf — closed or open-shell spin-restricted Hartree-Fock" (`hf` invokes the SCF program) — https://www.molpro.net/manual/doku.php?id=quickstart& |
| DFT | `{ks,<functional>}` closed shell, `{uks,<functional>}` open shell | Density functional program: "`RKS` or `RKS-SCF` calls the spin-restricted Kohn-Sham program. `KS` and `KS-SCF` are aliases for `RKS`. `UKS` … spin-unrestricted" — https://www.molpro.net/manual/doku.php?id=the_density_functional_program& ; example `ks,b3lyp` — https://www.theochem.ru.nl/molpro/molpro2006.1/doc/quickstart/node23.html |
| Functionals | alias keywords `b3lyp` (VWN5), `b3lyp3` (VWN3, the form Gaussian uses), `blyp`, `bp86`, `pbe`, `pbe0`, `tpss`, `tpssh`, `m06`, `m06-2x`, `m06-l` (emitted lowercase; Molpro input is case-insensitive) | Density functional program, alias table: B3LYP, BLYP, BP86, PBE, PBE0, TPSS, TPSSH, M06, M06-2X, M06-L rows; example `{df-rks,pbe}` (same URL as DFT) |
| MP2 | `{mp2}`, preceded by the HF step | Quickstart method list: "mp2 — second-order Moeller-Plesset perturbation theory"; worked inputs give `hf` then `mp2` — https://www.molpro.net/manual/doku.php?id=quickstart& and https://www.theochem.ru.nl/molpro/molpro2006.1/doc/quickstart/node25.html |
| CCSD(T) | `{ccsd(t)}`, preceded by the HF step | Quickstart method list: "ccsd(t) — coupled cluster with singles and doubles and perturbative treatment of triples"; basis-set-extrapolation example: `hf` / `ccsd(t)` — https://www.molpro.net/manual/doku.php?id=basis_set_extrapolation& |
| Optimization | `optg` after the method | Geometry optimization (OPTG): "Automatic geometry optimization is invoked using the `OPTG` command … must be given after the energy calculation" — https://www.molpro.net/manual/doku.php?id=geometry_optimization_optg& |
| Frequencies | `optg` then `frequencies` after the method | Harmonic vibrational frequencies: "`FREQUENCIES` … The `FREQUENCIES` command must be given after the energy calculation to which it refers or after `OPTG`" — https://www.molpro.net/manual/doku.php?id=harmonic_vibrational_frequencies_frequencies& ; typical input `hf / mp2 / optg / frequencies` (theochem quickstart, URL above) |
| Density fitting | `DF-` prefix: `{df-hf}`, `{df-ks,…}`, `{df-mp2}`, `{df-ccsd}`, `{df-ccsd(t)}`, `{df-casscf; …}`; fitting basis auto-chosen | Density fitting chapter: DF invoked by the `DF-` prefix on HF, KS, MP2; "for DF-MP2, DF-CCSD (and variants)… symmetry is not implemented and automatically turned off"; DF-CASSCF listed; fitting sets auto-chosen (VTZ→VTZ/JKFIT for DF-HF/DF-KS, VTZ/MP2FIT for DF-MP2) — https://www.molpro.net/manual/doku.php?id=density_fitting& |
| CCSD | `{ccsd}` after the HF step | Quickstart method list includes `ccsd` (same URL as CCSD(T)) |
| F12 methods | `{mp2-f12}`, `{ccsd(t)-f12}` after a conventional (non-DF) `{hf}`; basis restricted to AVnZ / VnZ-F12 labels | Explicitly correlated methods chapter: typical input `basis=vtz-f12 / hf / ccsd(t)-f12`; MP2-F12/CCSD-F12 must use conventional HF; recommended AO bases AVnZ or VnZ-F12 with DF/RI sets auto-chosen — https://www.molpro.net/manual/doku.php?id=explicitly_correlated_methods ; basis chapter: F12 sets are `cc-pVXZ-F12` / `VXZ-F12`, X=D,T,Q (basis input URL above) |
| Open shells (multiplicity > 1) | `{uccsd}`, `{uccsd(t)}`, `{uccsd(t)-f12}`, `{df-rmp2-f12}`, `{df-rmp2}` in place of `{ccsd}`, `{ccsd(t)}`, `{ccsd(t)-f12}`, `{mp2-f12}`, `{df-mp2}`; plain `{mp2}` is kept | "The command `CCSD` performs a closed-shell coupled-cluster calculation" (https://www.molpro.net/manual/doku.php?id=the_closed_shell_ccsd_program). UCCSD/RCCSD take "exactly the same" input as CCSD and use the RHF orbitals (https://www.molpro.net/manual/doku.php?id=open-shell_coupled_cluster_theories). The F12 chapter lists MP2-F12 and CCSD(T)-F12 as closed-shell, UCCSD(T)-F12 and DF-RMP2-F12 as open-shell. "With an RHF wave function, the keyword `MP2` or equivalently `RMP2` may be used" (https://www.molpro.net/manual/doku.php?id=moller_plesset_perturbation_theory). DF-RMP2 is named in the density fitting chapter; DF-UCCSD and DF-RCCSD are not, so density fitting is refused for open-shell CCSD and CCSD(T). EOM is refused for open shells: the chapter covers singlet states only |
| CASSCF | HF step, then `{casscf; closed,<c>; occ,<o>; wf,<nelec>,1,<spin>}` with closed=(nelec−active e)/2, occ=closed+active orbitals (single irrep under nosym) | The MCSCF program (MULTI): OCC/CLOSED/WF cards, WF after OCC/CLOSED; worked example `{casscf; closed,2; occ,7,2,3; wf,16,1,0}` (positional wf = elec,sym,spin) — https://www.molpro.net/manual/doku.php?id=the_mcscf_program_multi and the quickstart CASSCF chapter |
| MRCI | CASSCF block, then bare `{mrci}` | The MRCI program: with no further cards it uses the most recent MCSCF wavefunction definition; quickstart example runs `casscf` then bare `mrci` — https://www.molpro.net/manual/doku.php?id=the_mrci_program |
| EOM-CCSD | job `eom` (CCSD only): `{ccsd; eom,-<N+1>.1}` for N excited states | EOM-CCSD chapter: `EOM` is a subcommand of CCSD; `EOM,-n.sym` computes the first n states in sym, and state 1.1 is the ground state (ignored), so N excited states in sym 1 need n=N+1 — https://www.molpro.net/manual/doku.php?id=excited_states_with_equation-of-motion_ccsd_eom-ccsd |
| COSMO solvent | `cosmo,epsilon=<ε>` directive inside the HF/KS block (HF/DFT only) | The COSMO model: available for HF (RHF/UHF) and DFT (RKS/UKS) energies and gradients; the `COSMO` card takes EPSILON (default −1 = ε∞) — https://www.molpro.net/manual/doku.php?id=the_cosmo_model . Placement inside the SCF block follows the card being an SCF-program directive (as with the WF directive); no fetched worked example shows the placement, so this is the one expansion point a real run should confirm |
| TS search | `optg,root=2,method=qsd` | Geometry optimization (OPTG): `METHOD=…|QSD|…`, `ROOT=1|2` (2 = transition state search); QSD "often advantageous in Transition State searches" (OPTG URL above) |
| OPTG iterations | `,maxit=<n>` appended to the `optg` line | OPTG chapter options include MAXIT (same URL) |
| Frequencies option | `frequencies,symm=auto` | Harmonic vibrational frequencies: option `SYMM=AUTO|NO`; the manual's own quickstart example uses `frequencies,sym=auto` (frequencies URL above) |
| Basis: aug-cc-pVQZ | full name emitted as-is | Basis input: Dunning standard names `cc-pVXZ` / `aug-cc-pVXZ`, X=D,T,Q,5 (basis input URL above) |
| Basis: def2-SV(P) / def2-QZVPP | emit short names `SV(P)` / `QZVPP` | Basis input def2 family list: `SV(P)`, `SVP`, `TZVP`, `TZVPP`, `QZVP`, `QZVPP` (export_raw URL above) |
| Basis: STO-3G / 3-21G / 6-31G** | emitted as-is | Basis input: Pople sets are taken by their standard names, and the parenthesized-modifier mechanism is disabled for Pople so full standard names are taken literally; the current manual's own FREQUENCIES examples use `basis=sto-3g` and `basis=3-21G`, and the basis chapter uses `6-31G**` in prose (basis input / frequencies URLs above). STO-3G rests on the manual's own example inputs rather than a basis-table row — noted for honesty |
| Print options | one `gprint,…` line after `basis=` with any of `basis`, `orbitals`, `civector` | FAQ / print-options pages document the global print options `gprint,basis`, `gprint,orbitals[=n]`, `gprint,civector` — https://www.molpro.net/manual/doku.php?do=export_xhtml&id=general_hints_-_frequently_asked_questions |
| Population analysis | trailing bare `pop` line (HF/DFT/CASSCF only) | Properties chapter, POP section: `POP;` invokes the Mulliken analysis program; for HF, DFT and MCSCF the density is taken from the last dump record — https://www.molpro.net/manual/doku.php?id=properties_and_expectation_values |
| Properties | trailing `{property; orbital; density; dm; qm}` (HF/DFT only) | Same chapter, PROPERTY section: worked example `hf` then `{property; orbital; density; dm; qm}` (dipole + quadrupole moments with orbital analysis, SCF density) (same URL) |

Notes on choices:

- **Charge/spin route.** Two other verified routes exist and are *not*
  used: positional `wf,nelec,irrep,spin` (needs an irrep number, which
  is only safe to hard-code under nosym) and `set,charge=<q>` (seen in
  the PNO-CASPT2 chapter example). The keyword form
  `wf,charge=…,spin=…` was chosen because it needs no symmetry
  assumption beyond irrep defaulting to 1 under `symmetry,nosym`.
  The WF directive is omitted entirely for the neutral singlet
  default (Molpro then assumes electrons = total nuclear charge).
- **MP2 / CCSD(T) charge and spin** are set on the preceding HF step,
  matching the manual's worked examples; the correlation commands are
  emitted bare inside braces.
- **Units risk (flagged).** The FAQ and geometry chapters state XYZ
  input is Ångström by default, but the ANGSTROM entry also mentions
  xyz-input given in Bohr. To pin the units regardless of version,
  the generator always emits the explicit `angstrom` command before
  the geometry block. This is the one place where a real Molpro run
  should confirm behaviour on first use.

## Alignment with the non-Pro input generators (2026-11-28)

Hiro's instruction: the existing simple (non-Pro) input generators are
the house reference — not the Pro series. The Psi4, NWChem and MOPAC
generators were read from `REGISTRY/plugins.json` in
HiroYokoyama/moleditpy-plugins (their `downloadUrl` entries point at
the single files under `plugins/<Name>_Input_Generator/` in that repo)
and the plugin-facing conventions were aligned:

- **Metadata set**: `PLUGIN_NAME`, `PLUGIN_VERSION`,
  `PLUGIN_SUPPORTED_MOLEDITPY_VERSION`, `PLUGIN_AUTHOR`,
  `PLUGIN_DESCRIPTION` in the module, with the one-sentence house
  description style ("Generates input files for Molpro quantum
  chemistry calculations."). Dependencies / license stay out — in the
  registry they live in `plugins.json`, not in the plugin file.
  `PLUGIN_TAGS = ["DFT", "Generator"]` is also carried in the module
  (restored 2026-11-28 on Hiro's instruction): the registry's
  quantum-chemistry input generators uniformly use exactly these tags,
  in this order, in `plugins.json`.
- **Entry point**: house `run(mw)` added as the primary entry — reads
  `mw.current_mol` (RDKit) and `mw.get_current_file_path()`, warns
  "No molecule loaded.", opens the dialog with `dialog.exec()`.
- **Molecule handling**: the dialog now takes the RDKit mol (house
  signature `(parent, mol, filename)`); charge and multiplicity are
  auto-derived on open with the house logic (RDKit formal charge,
  radical-electron count, parity fix), instead of defaulting to 0/1.
- **Dialog**: renamed `MolproSetupDialog`; `resize(600, 700)`,
  `WindowMinMaxButtonsHint`, size grip, window title = `PLUGIN_NAME`;
  `QGroupBox` sections "User Presets" / "Calculation Settings"
  (`QFormLayout` with colon labels) / "Molecular State" /
  "Preview"; preview is an **editable** `QTextEdit` with a
  "Reset/Refresh Preview" button; edits made by hand stay, with a note,
  until that button is used; the non-modal dialog reads the molecule
  again when it becomes active and before saving; bottom row is
  "Submit to Cluster..." (visible only when Job Manager is installed,
  found via the house `find_job_manager` pattern) and a bold
  "Save Input File...". Saving writes the (possibly edited) preview
  text and confirms with "File saved to …".
- **Presets**: user presets (Save New... / Delete) persisted as JSON
  next to the plugin (`molpro_input_generator.json`), as in the house
  generators.
- **Default file name**: `<current file base>.com`, falling back to
  `molpro_job.com`; save filter "Molpro Input (*.com *.inp)".

Deliberate differences kept, with reasons:

- **Package, not a single file.** The house generators are single
  files distributed from the registry repo; this plugin is a separate
  repository distributed as a release ZIP, and Hiro's one-name rule
  plus the pure-Python generator + golden-test split require the
  package layout (`molpro_input_generator/` with `generator.py`
  Qt-free). Plugin-facing behaviour is aligned; only the packaging
  differs.
- **`initialize(context)` kept** alongside `run(mw)`, because the
  package is also loaded through the context-based plugin API
  (export-menu registration, window reuse). The house single-file
  generators only define `run(mw)`.
- **`PLUGIN_VERSION = "0.1.0"` (semver), not the house calendar
  version** ("2026.11.14"): the version is the GitHub release version
  of this repository and is checked by `scripts/release_common.py verify`.
- **Title field and `symmetry,nosym` checkbox** in the dialog have no
  house counterpart; they map to Molpro-specific generator inputs
  (the `***,title` line and the manual-recommended `nosym`).

## Excluded (not verified in the manual pages consulted, or out of scope)

- `basis={...}` block form and per-element basis assignment
  (`basis,c=vtz,o=avtz,…`) — the block form exists in the manual but
  is unnecessary for v0.1.0; per-element assignment is excluded.
- `def2-*` spelled out as the literal `basis=` value (e.g.
  `basis=def2-SVP`) — the manual's def2 table maps the *short* names
  to the def2 full names; only the short names are emitted.
- Other Pople spellings beyond the verified ones (`6-31G*`,
  `6-31G**`, `6-311++G(D,P)`, `STO-3G`, `3-21G`) — not individually
  verified. In particular the literal parenthesized form
  `6-31G(d,p)` was not found on the manual pages consulted; the
  verified equivalent spelling `6-31G**` is offered instead.
- `geomtyp=xyz` line — unnecessary: the manual states an integer
  first line is recognized as XYZ format automatically.
- PCM — Molpro's documented solvent model is COSMO (included);
  no PCM model is documented in the current manual.
- TDDFT, NMR/EPR properties, CASPT2, anharmonic frequencies
  (SURF/VSCF), ECP assignment, Z-matrix input — out of the
  famous-only v0.1.0 scope or not verified in the manual pages
  consulted.
- Explicit DF/RI fitting-basis selection (e.g. `basis,df=…`) — the
  manual's automatic choice is used instead.
- EOM `TRANS` properties, CASSCF state averaging, and MRCI options
  beyond the bare command — not included; only the basic documented
  forms above are emitted.
- `frequencies` options beyond `SYMM=AUTO` (e.g. `analytical`,
  `central`, `numerical`) — verified to exist, not included.
