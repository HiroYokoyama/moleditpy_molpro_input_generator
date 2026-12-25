"""Pure-Python Molpro input file generator (no Qt dependencies).

Only syntax verified against the official Molpro manual is emitted;
see design.md in the repository root for the verified keyword table,
sources, and the list of excluded (unverified) features.
"""

from dataclasses import dataclass

# Atomic numbers up to Kr, where the offered basis sets are all-electron, and I.
ATOMIC_NUMBERS = {
    "H": 1, "He": 2, "Li": 3, "Be": 4, "B": 5, "C": 6, "N": 7, "O": 8,
    "F": 9, "Ne": 10, "Na": 11, "Mg": 12, "Al": 13, "Si": 14, "P": 15,
    "S": 16, "Cl": 17, "Ar": 18, "K": 19, "Ca": 20, "Sc": 21, "Ti": 22,
    "V": 23, "Cr": 24, "Mn": 25, "Fe": 26, "Co": 27, "Ni": 28, "Cu": 29,
    "Zn": 30, "Ga": 31, "Ge": 32, "As": 33, "Se": 34, "Br": 35, "Kr": 36,
    "I": 53,
}

# UI label -> name emitted after "basis=".  All emitted spellings are
# verified in the manual's Basis input chapter: the full Dunning names
# (cc-pVDZ, ..., including the F12 sets cc-pVDZ-F12 / cc-pVTZ-F12), the
# aug- names, the Pople standard names, and the Karlsruhe def2 sets,
# which Molpro's library reaches through the short names SV(P) / SVP /
# TZVP / TZVPP / QZVP / QZVPP (full names def2-SV(P) etc.).
BASIS_SETS = {
    "cc-pVDZ": "cc-pVDZ",
    "cc-pVTZ": "cc-pVTZ",
    "cc-pVQZ": "cc-pVQZ",
    "aug-cc-pVDZ": "aug-cc-pVDZ",
    "aug-cc-pVTZ": "aug-cc-pVTZ",
    "aug-cc-pVQZ": "aug-cc-pVQZ",
    "cc-pVDZ-F12": "cc-pVDZ-F12",
    "cc-pVTZ-F12": "cc-pVTZ-F12",
    "def2-SV(P)": "SV(P)",
    "def2-SVP": "SVP",
    "def2-TZVP": "TZVP",
    "def2-TZVPP": "TZVPP",
    "def2-QZVP": "QZVP",
    "def2-QZVPP": "QZVPP",
    "STO-3G": "STO-3G",
    "3-21G": "3-21G",
    "6-31G*": "6-31G*",
    "6-31G**": "6-31G**",
    "6-311++G(D,P)": "6-311++G(D,P)",
}

# DFT alias keywords defined in the manual's density functional chapter.
# "b3lyp" uses VWN5; "b3lyp3" is the VWN3 form that Gaussian calls B3LYP.
FUNCTIONALS = {
    "B3LYP": "b3lyp",
    "B3LYP3": "b3lyp3",
    "BLYP": "blyp",
    "BP86": "bp86",
    "PBE": "pbe",
    "PBE0": "pbe0",
    "TPSS": "tpss",
    "TPSSh": "tpssh",
    "M06": "m06",
    "M06-2X": "m06-2x",
    "M06-L": "m06-l",
}

METHODS = (
    "HF", "DFT", "MP2", "CCSD", "CCSD(T)", "MP2-F12", "CCSD(T)-F12",
    "CASSCF", "MRCI",
)
JOBS = ("sp", "opt", "freq", "ts", "eom")

# Density fitting (DF- prefix) is documented for HF, KS, MP2, CCSD
# (and variants) and CASSCF; it is not used for the F12 methods here
# (CCSD(T)-F12 needs a conventional HF reference) or for MRCI.
DF_METHODS = ("HF", "DFT", "MP2", "CCSD", "CCSD(T)", "CASSCF")
F12_METHODS = ("MP2-F12", "CCSD(T)-F12")
# The plain CCSD and F12 commands start closed-shell programs.  For open
# shells Molpro has separate commands, which run on the same restricted
# (RHF) reference.  MP2 needs no other name: "mp2" also accepts an
# open-shell RHF reference.
OPEN_SHELL_COMMANDS = {
    "ccsd": "uccsd",
    "ccsd(t)": "uccsd(t)",
    "ccsd(t)-f12": "uccsd(t)-f12",
    "mp2-f12": "df-rmp2-f12",
    "df-mp2": "df-rmp2",
}
# Orbital basis sets the F12 chapter recommends: the AVnZ sets or the
# VnZ-F12 sets, for which the DF/RI auxiliary sets are chosen
# automatically.  Other basis sets are refused for F12 methods.
F12_BASIS_SETS = (
    "aug-cc-pVDZ", "aug-cc-pVTZ", "aug-cc-pVQZ",
    "cc-pVDZ-F12", "cc-pVTZ-F12",
)
# COSMO is documented for HF and DFT (RKS/UKS) energies and gradients.
COSMO_METHODS = ("HF", "DFT")
# The POP program takes the density from the last dump record for HF,
# DFT and MCSCF calculations; for other methods a record must be
# specified explicitly, which this generator does not do.
POP_METHODS = ("HF", "DFT", "CASSCF")
# The PROPERTY example in the manual evaluates the SCF density.
PROPERTY_METHODS = ("HF", "DFT")


@dataclass
class MolproSettings:
    """Settings for one Molpro input file."""

    method: str = "HF"                # one of METHODS
    functional: str = "B3LYP"         # one of FUNCTIONALS, DFT only
    basis: str = "cc-pVDZ"            # one of BASIS_SETS (UI label)
    job: str = "sp"                   # one of JOBS
    charge: int = 0
    multiplicity: int = 1             # spin = multiplicity - 1 (the WF "spin")
    memory_mw: int = 0                # megawords; 0 = omit the memory line
    title: str = ""
    use_nosym: bool = True            # emit "symmetry,nosym"
    use_df: bool = False              # density fitting (DF- prefix)
    cosmo_epsilon: float = 0.0        # COSMO dielectric; 0 = no solvent
    cas_active_electrons: int = 0     # CASSCF/MRCI active space; 0 = unset
    cas_active_orbitals: int = 0      # CASSCF/MRCI active space; 0 = unset
    eom_states: int = 0               # excited states for job "eom"
    optg_maxit: int = 0               # OPTG MAXIT; 0 = omit
    freq_symm_auto: bool = False      # FREQUENCIES,SYMM=AUTO
    print_basis: bool = False         # GPRINT,BASIS
    print_orbitals: bool = False      # GPRINT,ORBITALS
    print_civector: bool = False      # GPRINT,CIVECTOR
    population: bool = False          # trailing POP (Mulliken analysis)
    properties: bool = False          # trailing PROPERTY (DM/QM analysis)


@dataclass
class Atom:
    symbol: str
    x: float
    y: float
    z: float


def _electron_count(atoms, settings):
    return sum(ATOMIC_NUMBERS[a.symbol] for a in atoms) - settings.charge


def _cas_space(nelec, settings):
    """Return (closed, occ) for the CASSCF/MRCI active space under C1.

    closed = doubly occupied inactive orbitals, occ = closed + active
    orbitals (single irrep under symmetry,nosym).  Raises ValueError
    for an inconsistent active space.
    """
    active_e = settings.cas_active_electrons
    active_o = settings.cas_active_orbitals
    if active_e < 1 or active_o < 1:
        raise ValueError(
            "CASSCF/MRCI need an active space: set the numbers of "
            "active electrons and active orbitals"
        )
    inactive_e = nelec - active_e
    if inactive_e < 0 or inactive_e % 2 != 0:
        raise ValueError(
            f"{active_e} active electrons are inconsistent with "
            f"{nelec} electrons in total"
        )
    if active_e > 2 * active_o:
        raise ValueError(
            f"{active_e} active electrons do not fit into "
            f"{active_o} active orbitals"
        )
    spin = settings.multiplicity - 1
    if spin > active_e or (active_e - spin) % 2 != 0:
        raise ValueError(
            f"Multiplicity {settings.multiplicity} is inconsistent "
            f"with {active_e} active electrons"
        )
    closed = inactive_e // 2
    return closed, closed + active_o


def is_ghost_label(label):
    """True for the XYZ Editor's ghost labels: ``H:``, ``H-Bq``, ``Bq``."""
    label = str(label).strip().upper()
    return label == "BQ" or label.endswith((":", "-BQ"))


def refuse_ghosts(symbols):
    """Raise ValueError when *symbols* has a ghost atom, which is not written."""
    ghosts = [str(symbol) for symbol in symbols if is_ghost_label(symbol)]
    if ghosts:
        raise ValueError(
            f"The molecule has {len(ghosts)} ghost atom(s) ({ghosts[0]}), which this "
            "plugin cannot write. Remove them in the XYZ Editor."
        )


def _validate(atoms, settings):
    if not atoms:
        raise ValueError("No atoms given")
    refuse_ghosts(atom.symbol for atom in atoms)
    for atom in atoms:
        if atom.symbol not in ATOMIC_NUMBERS:
            raise ValueError(f"Unsupported element: {atom.symbol}")
    if settings.method not in METHODS:
        raise ValueError(f"Unknown method: {settings.method}")
    if settings.method == "DFT" and settings.functional not in FUNCTIONALS:
        raise ValueError(f"Unknown functional: {settings.functional}")
    if settings.basis not in BASIS_SETS:
        raise ValueError(f"Unknown basis set: {settings.basis}")
    if settings.job not in JOBS:
        raise ValueError(f"Unknown job type: {settings.job}")
    if settings.multiplicity < 1:
        raise ValueError("Multiplicity must be >= 1")
    nelec = _electron_count(atoms, settings)
    spin = settings.multiplicity - 1
    if nelec < 0:
        raise ValueError("Charge exceeds the total nuclear charge")
    if spin > nelec or (nelec - spin) % 2 != 0:
        raise ValueError(
            f"Charge {settings.charge} and multiplicity "
            f"{settings.multiplicity} are inconsistent with {nelec} electrons"
        )
    if settings.memory_mw < 0:
        raise ValueError("Memory must be >= 0")
    if settings.use_df and settings.method not in DF_METHODS:
        raise ValueError(
            f"Density fitting is not used for {settings.method}")
    if (settings.use_df and settings.multiplicity > 1
            and settings.method in ("CCSD", "CCSD(T)")):
        # The manual names no density-fitted UCCSD or RCCSD.
        raise ValueError(
            f"Density fitting is not available for open-shell "
            f"{settings.method} (multiplicity > 1)")
    if settings.method in F12_METHODS and settings.basis not in F12_BASIS_SETS:
        raise ValueError(
            f"{settings.method} needs an AVnZ or VnZ-F12 orbital basis "
            f"(one of {', '.join(F12_BASIS_SETS)})")
    if settings.cosmo_epsilon < 0:
        raise ValueError("COSMO epsilon must be >= 0")
    if settings.cosmo_epsilon and settings.method not in COSMO_METHODS:
        raise ValueError("COSMO is only available for HF and DFT")
    if not settings.use_nosym and (
            settings.method in ("CASSCF", "MRCI") or settings.job == "eom"):
        # CLOSED, OCC, WF and EOM are written for irrep 1 only.
        raise ValueError(
            "CASSCF, MRCI and EOM-CCSD need \"symmetry,nosym\": the orbitals "
            "and states are given without their symmetry")
    if settings.method in ("CASSCF", "MRCI"):
        _cas_space(nelec, settings)
    if settings.job == "eom":
        if settings.method != "CCSD":
            raise ValueError("EOM-CCSD excitations need the CCSD method")
        if settings.multiplicity > 1:
            raise ValueError(
                "EOM-CCSD is only available for closed shells "
                "(multiplicity 1)")
        if settings.eom_states < 1:
            raise ValueError("Set the number of EOM excited states (>= 1)")
        if settings.use_df:
            raise ValueError("EOM-CCSD is not combined with density fitting")
        if settings.cosmo_epsilon:
            raise ValueError("EOM-CCSD is not combined with COSMO")
    elif settings.eom_states:
        raise ValueError("EOM states are only used with the EOM job type")
    if settings.freq_symm_auto and settings.job != "freq":
        raise ValueError("FREQUENCIES,SYMM=AUTO needs the frequencies job")
    if settings.optg_maxit < 0:
        raise ValueError("OPTG MAXIT must be >= 0")
    if settings.optg_maxit and settings.job not in ("opt", "freq", "ts"):
        raise ValueError("OPTG MAXIT needs an optimization job")
    if settings.population and settings.method not in POP_METHODS:
        raise ValueError(
            "Population analysis (POP) is only offered for HF, DFT "
            "and CASSCF")
    if settings.properties and settings.method not in PROPERTY_METHODS:
        raise ValueError("The PROPERTY analysis is only offered for HF and DFT")


def _wf_directive(settings):
    """WF directive in keyword form, or None for the neutral singlet default.

    Manual form: WF,[NELEC=nelec],[SYMMETRY=irrep],[SPIN=spin],[CHARGE=charge]
    (keyword order used here follows the manual's worked example
    "wf,charge=1,spin=2").  Symmetry is omitted: with symmetry,nosym the
    wavefunction is in irrep 1, which is the default.
    """
    if settings.charge == 0 and settings.multiplicity == 1:
        return None
    return f"wf,charge={settings.charge},spin={settings.multiplicity - 1}"


def _block(command, directives):
    if directives:
        return "{" + command + "; " + "; ".join(directives) + "}"
    return "{" + command + "}"


def _cosmo_directive(settings):
    return f"cosmo,epsilon={settings.cosmo_epsilon:.10g}"


def _hf_line(settings, df=False):
    wf = _wf_directive(settings)
    return _block("df-hf" if df else "hf", [wf] if wf else [])


def _casscf_block(settings, nelec):
    closed, occ = _cas_space(nelec, settings)
    command = "df-casscf" if settings.use_df else "casscf"
    directives = [
        f"closed,{closed}",
        f"occ,{occ}",
        f"wf,{nelec},1,{settings.multiplicity - 1}",
    ]
    return _block(command, directives)


def _correlation_command(settings, token):
    """The command for *token* that fits the shell of the reference."""
    if settings.multiplicity > 1:
        return OPEN_SHELL_COMMANDS.get(token, token)
    return token


def _method_lines(settings, nelec):
    wf = _wf_directive(settings)
    method = settings.method
    if method == "HF":
        directives = [wf] if wf else []
        if settings.cosmo_epsilon:
            directives.append(_cosmo_directive(settings))
        return [_block("df-hf" if settings.use_df else "hf", directives)]
    if method == "DFT":
        # KS is the manual's alias for the restricted Kohn-Sham program;
        # UKS is the spin-unrestricted program, used for open shells.
        command = "uks" if settings.multiplicity > 1 else "ks"
        if settings.use_df:
            command = "df-" + command
        token = f"{command},{FUNCTIONALS[settings.functional]}"
        directives = [wf] if wf else []
        if settings.cosmo_epsilon:
            directives.append(_cosmo_directive(settings))
        return [_block(token, directives)]
    if method in ("MP2", "CCSD", "CCSD(T)"):
        # The correlation commands run on top of a Hartree-Fock
        # reference; the manual's examples give them bare (hf / mp2,
        # hf / ccsd(t)).  Charge and spin are fixed at the HF step,
        # which carries the WF directive.
        token = {"MP2": "mp2", "CCSD": "ccsd",
                 "CCSD(T)": "ccsd(t)"}[method]
        if settings.use_df:
            token = "df-" + token
        token = _correlation_command(settings, token)
        lines = [_hf_line(settings, df=settings.use_df)]
        if settings.job == "eom":
            # EOM is a subcommand of CCSD; "-N.1" requests the first
            # N states of symmetry 1, of which 1.1 is the ground
            # state, so N = eom_states + 1.
            lines.append(
                _block(token, [f"eom,-{settings.eom_states + 1}.1"]))
        else:
            lines.append(_block(token, []))
        return lines
    if method in F12_METHODS:
        # F12 methods must use a conventional (non-DF) HF reference.
        token = "mp2-f12" if method == "MP2-F12" else "ccsd(t)-f12"
        token = _correlation_command(settings, token)
        return [_hf_line(settings), _block(token, [])]
    # CASSCF and MRCI: HF guess first (the manual's simplest CASSCF
    # input), then the CASSCF block with explicit OCC/CLOSED/WF cards
    # (WF after OCC and CLOSED, as the manual requires).  MRCI with no
    # further cards uses the CASSCF wavefunction definition, exactly
    # as in the manual's CASSCF/MRCI example.
    lines = [_hf_line(settings)]
    lines.append(_casscf_block(settings, nelec))
    if method == "MRCI":
        lines.append(_block("mrci", []))
    return lines


def _job_lines(settings):
    lines = []
    if settings.job in ("opt", "freq"):
        optg = "optg"
        if settings.optg_maxit:
            optg += f",maxit={settings.optg_maxit}"
        lines.append(optg)
    elif settings.job == "ts":
        # Transition-state search: ROOT=2 with the quadratic steepest
        # descent method, the combination the manual's OPTG chapter
        # describes as advantageous for saddle-point searches.
        optg = "optg,root=2,method=qsd"
        if settings.optg_maxit:
            optg += f",maxit={settings.optg_maxit}"
        lines.append(optg)
    if settings.job == "freq":
        lines.append(
            "frequencies,symm=auto" if settings.freq_symm_auto
            else "frequencies")
    return lines


def _clean_title(title):
    """Title without the characters that end or comment out a Molpro line."""
    for character in ";{}!":
        title = title.replace(character, " ")
    return " ".join(title.split()) or "MoleditPy Molpro input"


def generate_input(atoms, settings):
    """Return the Molpro input file text for *atoms* and *settings*.

    atoms: iterable of Atom (symbol, x, y, z in Angstrom).
    """
    atoms = list(atoms)
    _validate(atoms, settings)
    nelec = _electron_count(atoms, settings)
    lines = []
    title = _clean_title(settings.title)
    lines.append(f"***,{title}")
    if settings.memory_mw:
        lines.append(f"memory,{settings.memory_mw},m")
    if settings.use_nosym:
        lines.append("symmetry,nosym")
    # XYZ-format geometry block: first line is the atom count, second a
    # title, then one cartesian line per atom.  The manual's FAQ states
    # XYZ input is in Angstrom by default; the explicit ANGSTROM command
    # (which must precede GEOMETRY) pins the units regardless.
    lines.append("angstrom")
    lines.append("geometry={")
    lines.append(str(len(atoms)))
    lines.append(title)
    for atom in atoms:
        lines.append(
            f"{atom.symbol:<3} {atom.x:12.6f} {atom.y:12.6f} {atom.z:12.6f}"
        )
    lines.append("}")
    lines.append(f"basis={BASIS_SETS[settings.basis]}")
    prints = []
    if settings.print_basis:
        prints.append("basis")
    if settings.print_orbitals:
        prints.append("orbitals")
    if settings.print_civector:
        prints.append("civector")
    if prints:
        lines.append("gprint," + ",".join(prints))
    lines.extend(_method_lines(settings, nelec))
    lines.extend(_job_lines(settings))
    if settings.population:
        lines.append("pop")
    if settings.properties:
        lines.append("{property; orbital; density; dm; qm}")
    return "\n".join(lines) + "\n"
