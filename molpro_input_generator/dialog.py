"""Qt dialog for the Molpro Input Generator plugin.

The layout and flow follow the house style of the existing non-Pro
input generators (Psi4 / NWChem / MOPAC): grouped settings, an
editable preview, user presets, and Save / Submit-to-Cluster buttons.
The Molpro text itself comes from the pure-Python generator module.
"""
import json
import logging

logger = logging.getLogger(__name__)
import os

from PySide6.QtCore import QEvent, Qt
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QTextEdit,
    QVBoxLayout,
)
from rdkit import Chem

from . import PLUGIN_NAME
from .generator import (
    BASIS_SETS,
    COSMO_METHODS,
    DF_METHODS,
    FUNCTIONALS,
    JOBS,
    METHODS,
    Atom,
    MolproSettings,
    generate_input,
    is_ghost_label,
)

SETTINGS_FILE = os.path.join(
    os.path.dirname(__file__), "molpro_input_generator.json"
)

JOB_MANAGER_PLUGIN_NAME = "Job Manager"

_JOB_LABELS = {"sp": "Single point", "opt": "Optimization (OPTG)",
               "freq": "Opt + Frequencies", "ts": "Transition State (OPTG)",
               "eom": "EOM-CCSD Excitations"}

# B3LYP is not the same functional in every program.
_FUNCTIONAL_LABELS = {"B3LYP": "B3LYP (VWN5)",
                      "B3LYP3": "B3LYP3 (VWN3, as in Gaussian)"}


def find_job_manager(main_window):
    """The Job Manager module when it is installed and offers submit_file, else None.

    Plugins cannot import each other by name, so Job Manager is found in the
    host's plugin list and recognized by its public ``submit_file`` entry point.
    """
    manager = getattr(main_window, "plugin_manager", None)
    for record in getattr(manager, "plugins", None) or []:
        try:
            if record.get("name") != JOB_MANAGER_PLUGIN_NAME:
                continue
            module = record.get("module")
        except AttributeError:
            continue
        if module is not None and callable(getattr(module, "submit_file", None)):
            return module
    return None


def atom_symbol(atom):
    """Element of an RDKit atom, or its label when it is a ghost atom."""
    if atom.HasProp("custom_symbol"):
        label = atom.GetProp("custom_symbol").strip()
        if is_ghost_label(label):
            return label
    return atom.GetSymbol()


def atoms_from_rdkit_mol(mol):
    """Convert an RDKit Mol (the host's current molecule) to Atom objects."""
    atoms = []
    if mol is None or mol.GetNumConformers() == 0:
        return atoms
    conformer = mol.GetConformer()
    positions = conformer.GetPositions()
    for atom, (x, y, z) in zip(mol.GetAtoms(), positions):
        atoms.append(Atom(atom_symbol(atom), float(x), float(y), float(z)))
    return atoms


def _charge_signature(mol):
    """What the charge and multiplicity of *mol* are derived from."""
    if mol is None:
        return None
    return tuple(
        (atom_symbol(a), a.GetFormalCharge(), a.GetNumRadicalElectrons())
        for a in mol.GetAtoms()
    )


class MolproSetupDialog(QDialog):
    saved_path = None  # the last file written by save_file
    _saved_preview = None  # the preview text when it was written
    _quiet_save = False  # skip the "File saved" box when submitting

    _built_text = None  # the preview text as the generator wrote it
    _molecule_gone = False

    def __init__(self, parent=None, mol=None, filename=None, get_molecule=None):
        super().__init__(parent)
        self.setWindowTitle(PLUGIN_NAME)
        self.resize(600, 700)
        self.setWindowFlags(
            self.windowFlags() | Qt.WindowType.WindowMinMaxButtonsHint
        )
        self.setSizeGripEnabled(True)
        self.mol = mol
        self._get_molecule = get_molecule
        self._signature = _charge_signature(mol)
        self.filename = filename
        self.atoms = atoms_from_rdkit_mol(mol)
        self._generation_error = None
        self.setup_ui()
        self.load_presets_from_file()
        self.calc_initial_charge_mult()

    def setup_ui(self):
        layout = QVBoxLayout()

        # --- Preset Management ---
        preset_group = QGroupBox("User Presets")
        preset_layout = QHBoxLayout()
        self.preset_combo = QComboBox()
        self.preset_combo.currentIndexChanged.connect(self.apply_selected_preset)
        preset_layout.addWidget(QLabel("Preset:"))
        preset_layout.addWidget(self.preset_combo, 1)
        self.btn_save_preset = QPushButton("Save New...")
        self.btn_save_preset.clicked.connect(self.save_preset_dialog)
        preset_layout.addWidget(self.btn_save_preset)
        self.btn_del_preset = QPushButton("Delete")
        self.btn_del_preset.clicked.connect(self.delete_preset)
        preset_layout.addWidget(self.btn_del_preset)
        preset_group.setLayout(preset_layout)
        layout.addWidget(preset_group)

        # --- Calculation Settings ---
        kw_group = QGroupBox("Calculation Settings")
        kw_layout = QFormLayout()

        self.method_combo = QComboBox()
        self.method_combo.addItems(list(METHODS))
        self.method_combo.currentIndexChanged.connect(self.update_preview)
        kw_layout.addRow("Method:", self.method_combo)

        self.functional_combo = QComboBox()
        for name in FUNCTIONALS:
            self.functional_combo.addItem(_FUNCTIONAL_LABELS.get(name, name), name)
        self.functional_combo.currentIndexChanged.connect(self.update_preview)
        kw_layout.addRow("Functional:", self.functional_combo)

        self.basis_combo = QComboBox()
        self.basis_combo.addItems(list(BASIS_SETS))
        self.basis_combo.setCurrentText("cc-pVDZ")
        self.basis_combo.currentIndexChanged.connect(self.update_preview)
        kw_layout.addRow("Basis Set:", self.basis_combo)

        self.job_combo = QComboBox()
        for job in JOBS:
            self.job_combo.addItem(_JOB_LABELS[job], job)
        self.job_combo.currentIndexChanged.connect(self.update_preview)
        kw_layout.addRow("Job:", self.job_combo)

        self.memory_spin = QSpinBox()
        self.memory_spin.setRange(0, 100000)
        self.memory_spin.setSuffix(" MW")
        self.memory_spin.valueChanged.connect(self.update_preview)
        kw_layout.addRow("Memory:", self.memory_spin)

        self.title_edit = QLineEdit()
        self.title_edit.textChanged.connect(self.update_preview)
        kw_layout.addRow("Title:", self.title_edit)

        self.nosym_check = QCheckBox("Use symmetry,nosym")
        self.nosym_check.setChecked(True)
        self.nosym_check.stateChanged.connect(self.update_preview)
        kw_layout.addRow("", self.nosym_check)

        self.df_check = QCheckBox("Density fitting (DF-)")
        self.df_check.stateChanged.connect(self.update_preview)
        kw_layout.addRow("Fitting:", self.df_check)

        self.cosmo_spin = QDoubleSpinBox()
        self.cosmo_spin.setRange(0.0, 200.0)
        self.cosmo_spin.setDecimals(2)
        self.cosmo_spin.setSpecialValueText("Off")
        self.cosmo_spin.setSuffix(" ε")
        self.cosmo_spin.valueChanged.connect(self.update_preview)
        kw_layout.addRow("COSMO epsilon:", self.cosmo_spin)

        self.cas_e_spin = QSpinBox()
        self.cas_e_spin.setRange(0, 64)
        self.cas_e_spin.setSpecialValueText("Unset")
        self.cas_e_spin.valueChanged.connect(self.update_preview)
        kw_layout.addRow("CAS active electrons:", self.cas_e_spin)

        self.cas_o_spin = QSpinBox()
        self.cas_o_spin.setRange(0, 64)
        self.cas_o_spin.setSpecialValueText("Unset")
        self.cas_o_spin.valueChanged.connect(self.update_preview)
        kw_layout.addRow("CAS active orbitals:", self.cas_o_spin)

        self.eom_spin = QSpinBox()
        self.eom_spin.setRange(0, 20)
        self.eom_spin.setSpecialValueText("Unset")
        self.eom_spin.valueChanged.connect(self.update_preview)
        kw_layout.addRow("EOM excited states:", self.eom_spin)

        self.maxit_spin = QSpinBox()
        self.maxit_spin.setRange(0, 999)
        self.maxit_spin.setSpecialValueText("Default")
        self.maxit_spin.valueChanged.connect(self.update_preview)
        kw_layout.addRow("OPTG max iterations:", self.maxit_spin)

        self.symm_check = QCheckBox("SYMM=AUTO (frequencies)")
        self.symm_check.stateChanged.connect(self.update_preview)
        kw_layout.addRow("Frequencies:", self.symm_check)

        kw_group.setLayout(kw_layout)
        layout.addWidget(kw_group)

        # --- Output / Analysis ---
        out_group = QGroupBox("Output / Analysis")
        out_layout = QHBoxLayout()
        self.gprint_basis_check = QCheckBox("GPRINT basis")
        self.gprint_orbitals_check = QCheckBox("GPRINT orbitals")
        self.gprint_civector_check = QCheckBox("GPRINT CI vector")
        self.pop_check = QCheckBox("Population (POP)")
        self.property_check = QCheckBox("Properties (DM/QM)")
        for check in (self.gprint_basis_check, self.gprint_orbitals_check,
                      self.gprint_civector_check, self.pop_check,
                      self.property_check):
            check.stateChanged.connect(self.update_preview)
            out_layout.addWidget(check)
        out_group.setLayout(out_layout)
        layout.addWidget(out_group)

        # --- Molecular State ---
        mol_group = QGroupBox("Molecular State")
        mol_layout = QHBoxLayout()
        self.charge_spin = QSpinBox()
        self.charge_spin.setRange(-10, 10)
        self.charge_spin.valueChanged.connect(self.update_preview)
        self.mult_spin = QSpinBox()
        self.mult_spin.setRange(1, 10)
        self.mult_spin.valueChanged.connect(self.update_preview)
        mol_layout.addWidget(QLabel("Charge:"))
        mol_layout.addWidget(self.charge_spin)
        mol_layout.addWidget(QLabel("Multiplicity:"))
        mol_layout.addWidget(self.mult_spin)
        mol_group.setLayout(mol_layout)
        layout.addWidget(mol_group)

        # --- Preview ---
        preview_group = QGroupBox("Preview")
        preview_layout = QVBoxLayout()
        self.preview_text = QTextEdit()
        self.preview_text.setReadOnly(False)  # Editable
        self.preview_text.setMinimumHeight(200)
        self.preview_text.setSizePolicy(
            QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding
        )
        preview_layout.addWidget(self.preview_text, 1)
        self.note_label = QLabel()
        self.note_label.setWordWrap(True)
        self.note_label.setStyleSheet("color: #b35900;")
        self.note_label.hide()
        preview_layout.addWidget(self.note_label)
        btn_refresh = QPushButton("Reset/Refresh Preview")
        btn_refresh.clicked.connect(self.reset_preview)
        preview_layout.addWidget(btn_refresh)
        preview_group.setLayout(preview_layout)
        layout.addWidget(preview_group, 1)
        self.preview = self.preview_text  # alias used by older tests/tools

        # --- Buttons ---
        btn_layout = QHBoxLayout()
        self.btn_submit = QPushButton("Submit to Cluster...")
        self.btn_submit.clicked.connect(self.submit_to_cluster)
        self.btn_submit.setStyleSheet("padding: 5px;")
        self.btn_submit.setToolTip(
            "Save the input and hand it to the Job Manager plugin, which "
            "uploads and submits it to a remote cluster."
        )
        # Only meaningful with Job Manager installed; otherwise not shown.
        self.btn_submit.setVisible(find_job_manager(self.parent()) is not None)
        btn_layout.addWidget(self.btn_submit)
        self.btn_save = QPushButton("Save Input File...")
        self.btn_save.clicked.connect(self.save_file)
        self.btn_save.setStyleSheet("font-weight: bold; padding: 5px;")
        btn_layout.addWidget(self.btn_save)
        layout.addLayout(btn_layout)

        self.setLayout(layout)
        self.update_preview()

    def _sync_functional(self):
        method = self.method_combo.currentText()
        job = self.job_combo.currentData()
        self.functional_combo.setEnabled(method == "DFT")
        self.df_check.setEnabled(method in DF_METHODS)
        self.cosmo_spin.setEnabled(method in COSMO_METHODS)
        cas = method in ("CASSCF", "MRCI")
        self.cas_e_spin.setEnabled(cas)
        self.cas_o_spin.setEnabled(cas)
        self.eom_spin.setEnabled(job == "eom")
        self.symm_check.setEnabled(job == "freq")

    def calc_initial_charge_mult(self):
        if not self.mol:
            return
        try:
            charge = Chem.GetFormalCharge(self.mol)
            self.charge_spin.setValue(charge)

            total_electrons = 0
            unpaired = 0
            for atom in self.mol.GetAtoms():
                if is_ghost_label(atom_symbol(atom)):
                    continue  # neither nucleus nor electrons
                total_electrons += atom.GetAtomicNum()
                unpaired += atom.GetNumRadicalElectrons()
            total_electrons -= charge

            # Explicit radicals set the multiplicity; parity only settles
            # what they leave open (same logic as the Psi4 generator).
            if (total_electrons - unpaired) % 2 != 0:
                unpaired = unpaired + 1 if unpaired == 0 else unpaired - 1
            self.mult_spin.setValue(unpaired + 1)
            self.update_preview()
        except Exception as _e:  # noqa: BLE001
            logger.warning("[molpro_input_generator] silenced: %s", _e)

    def current_settings(self):
        # A greyed-out box keeps its value for later, but does not count.
        def active(widget, value):
            return value if widget.isEnabled() else 0

        return MolproSettings(
            method=self.method_combo.currentText(),
            functional=self.functional_combo.currentData(),
            basis=self.basis_combo.currentText(),
            job=self.job_combo.currentData(),
            charge=self.charge_spin.value(),
            multiplicity=self.mult_spin.value(),
            memory_mw=self.memory_spin.value(),
            title=self.title_edit.text(),
            use_nosym=self.nosym_check.isChecked(),
            use_df=bool(active(self.df_check, self.df_check.isChecked())),
            cosmo_epsilon=active(self.cosmo_spin, self.cosmo_spin.value()),
            cas_active_electrons=active(self.cas_e_spin, self.cas_e_spin.value()),
            cas_active_orbitals=active(self.cas_o_spin, self.cas_o_spin.value()),
            eom_states=active(self.eom_spin, self.eom_spin.value()),
            optg_maxit=self.maxit_spin.value(),
            freq_symm_auto=bool(
                active(self.symm_check, self.symm_check.isChecked())),
            print_basis=self.gprint_basis_check.isChecked(),
            print_orbitals=self.gprint_orbitals_check.isChecked(),
            print_civector=self.gprint_civector_check.isChecked(),
            population=self.pop_check.isChecked(),
            properties=self.property_check.isChecked(),
        )

    def generate_content(self):
        return generate_input(self.atoms, self.current_settings())

    def generate_text(self):
        return self.generate_content()

    def follow_molecule(self):
        """Take over the editor's molecule if it is not the one shown any more.

        Nothing tells the dialog about an edit in the main window, so this
        runs when the window becomes active, from the menu, on refresh and
        before saving.
        """
        if self._get_molecule is None:
            return
        mol = self._get_molecule()
        atoms = atoms_from_rdkit_mol(mol)
        gone = not atoms and bool(self.atoms)
        signature = _charge_signature(mol)
        unchanged = (atoms, signature) == (self.atoms, self._signature)
        if gone or unchanged:
            if gone != self._molecule_gone:
                self._molecule_gone = gone
                self.update_preview()
            return
        self._molecule_gone = False
        self.mol, self.atoms = mol, atoms
        if signature != self._signature:
            self._signature = signature
            self.calc_initial_charge_mult()
        self.update_preview()

    def event(self, event):
        """Coming back from the main window: show the molecule as it is now."""
        handled = super().event(event)
        if (
            event.type() == QEvent.Type.WindowActivate
            and self._built_text is not None
            and self.isVisible()
        ):
            self.follow_molecule()
        return handled

    def reset_preview(self):
        """Build the preview again, without the edits made by hand."""
        self._built_text = None
        self.follow_molecule()
        self.update_preview()

    def update_preview(self):
        """Show the input for the settings, but never drop edits made by hand."""
        self._sync_functional()
        error = None
        if not self.atoms:
            text = "! No molecule loaded — open a molecule in MoleditPy first."
        else:
            try:
                text = self.generate_content()
            except ValueError as exc:
                error = str(exc)
                text = f"! Invalid input: {exc}"
        notes = []
        if self._molecule_gone:
            notes.append(
                "MoleditPy has no 3D molecule now. The input still has the "
                "earlier one."
            )
        # A message is no input: edits of it are not worth keeping.
        edited = (
            self._built_text is not None
            and not self._built_text.startswith("! ")
            and self.preview_text.toPlainText() != self._built_text
        )
        if not edited:
            self._generation_error = error
            self.preview_text.setPlainText(text)
            self._built_text = self.preview_text.toPlainText()
        elif text != self._built_text:
            notes.append(
                "The preview was edited by hand and is kept: it does not follow "
                "the changed settings or molecule. Reset/Refresh Preview builds "
                "it again."
            )
        self.note_label.setText("\n".join(notes))
        self.note_label.setVisible(bool(notes))

    def _saved_is_current(self):
        return (
            bool(self.saved_path)
            and os.path.isfile(self.saved_path)
            and self.preview_text.toPlainText() == self._saved_preview
        )

    def submit_to_cluster(self):
        """Hand the saved input to Job Manager. Saves first when needed."""
        self.follow_molecule()
        if not self._saved_is_current():
            self._quiet_save = True
            try:
                self.save_file()
            finally:
                self._quiet_save = False
            if not self._saved_is_current():
                return  # the save was cancelled or failed
        path = self.saved_path
        name = os.path.splitext(os.path.basename(path))[0]
        module = find_job_manager(self.parent())
        try:
            accepted = module is not None and bool(
                module.submit_file(path, name=name)
            )
        except Exception:
            logger.warning(
                "Could not hand the input to Job Manager", exc_info=True
            )
            accepted = False
        if not accepted:
            QMessageBox.warning(
                self,
                PLUGIN_NAME,
                "Job Manager could not accept the file. Check that the "
                "plugin is installed and enabled.",
            )
            return
        self.accept()

    def save_file(self):
        self.follow_molecule()
        if self._generation_error:
            QMessageBox.warning(self, "Invalid Molpro input",
                                self._generation_error)
            return
        if not self.atoms:
            QMessageBox.warning(self, PLUGIN_NAME, "No molecule loaded.")
            return
        default_name = "molpro_job.com"
        if self.filename:
            base = os.path.splitext(os.path.basename(self.filename))[0]
            default_name = f"{base}.com"

        path, _ = QFileDialog.getSaveFileName(
            self, "Save Molpro Input", default_name,
            "Molpro Input (*.com *.inp)",
        )
        if path:
            try:
                content = self.preview_text.toPlainText()
                with open(path, "w", encoding="utf-8", newline="\n") as f:
                    f.write(content)
                self.saved_path = path
                self._saved_preview = self.preview_text.toPlainText()
                if not getattr(self, "_quiet_save", False):
                    QMessageBox.information(
                        self, "Success", f"File saved to {path}"
                    )
                # Do not close automatically
            except OSError as e:
                QMessageBox.critical(self, "Error", str(e))

    # --- Preset Management ---
    def load_presets_from_file(self):
        self.presets_data = {}
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    self.presets_data = json.load(f)
            except (OSError, TypeError, ValueError) as e:
                logger.warning("Error loading presets: %s", e)
        self.update_preset_combo()

    def update_preset_combo(self):
        current = self.preset_combo.currentText()
        self.preset_combo.blockSignals(True)
        self.preset_combo.clear()
        self.preset_combo.addItems(sorted(self.presets_data.keys()))
        if current in self.presets_data:
            self.preset_combo.setCurrentText(current)
        self.preset_combo.blockSignals(False)
        self.apply_selected_preset()

    def apply_selected_preset(self):
        name = self.preset_combo.currentText()
        if not name or name not in self.presets_data:
            return
        data = self.presets_data[name]
        widgets = (self.method_combo, self.functional_combo,
                   self.basis_combo, self.job_combo, self.memory_spin,
                   self.nosym_check, self.df_check, self.cosmo_spin, self.cas_e_spin,
                   self.cas_o_spin, self.eom_spin, self.maxit_spin,
                   self.symm_check, self.gprint_basis_check,
                   self.gprint_orbitals_check, self.gprint_civector_check,
                   self.pop_check, self.property_check)
        for widget in widgets:
            widget.blockSignals(True)
        self.method_combo.setCurrentText(data.get("method", "HF"))
        index = self.functional_combo.findData(data.get("functional", "B3LYP"))
        if index >= 0:
            self.functional_combo.setCurrentIndex(index)
        self.basis_combo.setCurrentText(data.get("basis", "cc-pVDZ"))
        job = data.get("job", "sp")
        index = self.job_combo.findData(job)
        if index >= 0:
            self.job_combo.setCurrentIndex(index)
        self.memory_spin.setValue(data.get("memory", 0))
        self.nosym_check.setChecked(data.get("use_nosym", True))
        self.df_check.setChecked(data.get("use_df", False))
        self.cosmo_spin.setValue(data.get("cosmo_epsilon", 0.0))
        self.cas_e_spin.setValue(data.get("cas_active_electrons", 0))
        self.cas_o_spin.setValue(data.get("cas_active_orbitals", 0))
        self.eom_spin.setValue(data.get("eom_states", 0))
        self.maxit_spin.setValue(data.get("optg_maxit", 0))
        self.symm_check.setChecked(data.get("freq_symm_auto", False))
        self.gprint_basis_check.setChecked(data.get("print_basis", False))
        self.gprint_orbitals_check.setChecked(
            data.get("print_orbitals", False))
        self.gprint_civector_check.setChecked(
            data.get("print_civector", False))
        self.pop_check.setChecked(data.get("population", False))
        self.property_check.setChecked(data.get("properties", False))
        for widget in widgets:
            widget.blockSignals(False)
        self.update_preview()

    def save_preset_dialog(self):
        name, ok = QInputDialog.getText(self, "Save Preset", "Preset Name:")
        if ok and name:
            self.presets_data[name] = {
                "method": self.method_combo.currentText(),
                "functional": self.functional_combo.currentData(),
                "basis": self.basis_combo.currentText(),
                "job": self.job_combo.currentData(),
                "memory": self.memory_spin.value(),
                "use_nosym": self.nosym_check.isChecked(),
                "use_df": self.df_check.isChecked(),
                "cosmo_epsilon": self.cosmo_spin.value(),
                "cas_active_electrons": self.cas_e_spin.value(),
                "cas_active_orbitals": self.cas_o_spin.value(),
                "eom_states": self.eom_spin.value(),
                "optg_maxit": self.maxit_spin.value(),
                "freq_symm_auto": self.symm_check.isChecked(),
                "print_basis": self.gprint_basis_check.isChecked(),
                "print_orbitals": self.gprint_orbitals_check.isChecked(),
                "print_civector": self.gprint_civector_check.isChecked(),
                "population": self.pop_check.isChecked(),
                "properties": self.property_check.isChecked(),
            }
            self.save_presets_to_file()
            self.update_preset_combo()
            self.preset_combo.setCurrentText(name)

    def delete_preset(self):
        name = self.preset_combo.currentText()
        if not name:
            return
        confirm = QMessageBox.question(
            self, "Confirm", f"Delete preset '{name}'?"
        )
        if confirm == QMessageBox.StandardButton.Yes:
            del self.presets_data[name]
            self.save_presets_to_file()
            self.update_preset_combo()

    def save_presets_to_file(self):
        try:
            with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
                json.dump(self.presets_data, f, indent=4)
        except (OSError, TypeError, ValueError) as e:
            QMessageBox.warning(self, "Error", f"Failed to save presets: {e}")
