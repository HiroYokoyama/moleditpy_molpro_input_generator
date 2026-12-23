"""Dialog tests (skipped when PySide6/RDKit are unavailable)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("rdkit")

from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from rdkit import Chem

import molpro_input_generator as plugin
from molpro_input_generator import dialog as dialog_module
from molpro_input_generator.dialog import MolproSetupDialog

WATER_XYZ = """3
water
O  0.000000  0.000000  0.117300
H  0.000000  0.757200 -0.469200
H  0.000000 -0.757200 -0.469200
"""


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture(scope="module")
def water_mol():
    return Chem.MolFromXYZBlock(WATER_XYZ)


def test_dialog_preview_matches_generator(app, water_mol):
    dialog = MolproSetupDialog(None, water_mol, filename="water.xyz")
    text = dialog.preview_text.toPlainText()
    assert "geometry={" in text
    assert "basis=cc-pVDZ" in text
    assert "{hf}" in text
    # House-style auto charge/multiplicity from the RDKit molecule.
    assert dialog.charge_spin.value() == 0
    assert dialog.mult_spin.value() == 1
    dialog.method_combo.setCurrentText("DFT")
    dialog.update_preview()
    assert "{ks,b3lyp}" in dialog.preview_text.toPlainText()
    dialog.close()


def test_dialog_house_layout(app, water_mol):
    dialog = MolproSetupDialog(None, water_mol)
    assert dialog.windowTitle() == "Molpro Input Generator"
    assert dialog.size().width() == 600
    assert dialog.size().height() == 700
    assert dialog.btn_save.text() == "Save Input File..."
    # No Job Manager in the test parent -> submit button hidden.
    assert not dialog.btn_submit.isVisible()
    dialog.close()


def test_dialog_without_molecule_shows_hint(app):
    dialog = MolproSetupDialog(None, None)
    assert "No molecule loaded" in dialog.preview_text.toPlainText()
    dialog.close()


class _Context:
    """Host with one molecule, one open file and one managed window."""

    def __init__(self, molecule):
        self.current_molecule = molecule
        self.file = None
        self.window = None

    def add_export_action(self, label, callback):
        self.open = callback

    def get_main_window(self):
        return None

    def get_window(self, key):
        return self.window

    def register_window(self, key, window):
        self.window = window

    def get_current_file(self):
        return self.file


@pytest.fixture
def opened(app, water_mol, monkeypatch, tmp_path):
    monkeypatch.setattr(dialog_module, "SETTINGS_FILE", str(tmp_path / "p.json"))
    monkeypatch.setattr(plugin, "_context", None)
    context = _Context(water_mol)
    plugin.initialize(context)
    context.open()
    yield context, context.window
    context.window.close()


HYDROXIDE = Chem.MolFromXYZBlock("2\n\nO 0 0 0\nH 0 0 0.97\n")
HYDROXIDE.GetAtomWithIdx(0).SetFormalCharge(-1)


def _text(dialog):
    return dialog.preview_text.toPlainText()


def test_open_window_follows_the_molecule(opened):
    context, dialog = opened
    assert "{hf}" in _text(dialog)
    context.current_molecule = HYDROXIDE
    context.open()
    assert context.window is dialog
    assert "wf,charge=-1,spin=0" in _text(dialog)

    dialog.charge_spin.setValue(1)
    moved = Chem.Mol(HYDROXIDE)
    moved.GetConformer().SetAtomPosition(1, (0.0, 0.0, 1.5))
    context.current_molecule = moved
    QApplication.sendEvent(dialog, QEvent(QEvent.Type.WindowActivate))
    assert "1.500000" in _text(dialog)
    assert dialog.charge_spin.value() == 1  # typed for these atoms

    context.current_molecule = None
    QApplication.sendEvent(dialog, QEvent(QEvent.Type.WindowActivate))
    assert "1.500000" in _text(dialog)
    assert "no 3D molecule" in dialog.note_label.text()


def test_saving_writes_the_molecule_as_it_is_now(opened, monkeypatch, tmp_path):
    context, dialog = opened
    suggested = []

    def file_dialog(parent, title, name, *args):
        suggested.append(name)
        return str(tmp_path / "job.com"), ""

    monkeypatch.setattr(QFileDialog, "getSaveFileName", file_dialog)
    monkeypatch.setattr(QMessageBox, "information", lambda *args: None)
    context.current_molecule = HYDROXIDE
    context.file = str(tmp_path / "hydroxide.pmeprj")
    context.open()
    dialog.save_file()
    assert "charge=-1" in (tmp_path / "job.com").read_text(encoding="utf-8")
    assert suggested == ["hydroxide.com"]


def test_file_name_comes_from_the_main_window_without_a_context(monkeypatch):
    class MainWindow:
        def get_current_file_path(self):
            return "water.xyz"

    monkeypatch.setattr(plugin, "_context", None)
    assert plugin._current_file(MainWindow()) == "water.xyz"
    assert plugin._current_file(None) is None


def test_greyed_out_boxes_do_not_count(opened):
    _context, dialog = opened
    dialog.basis_combo.setCurrentText("cc-pVTZ-F12")
    dialog.df_check.setChecked(True)
    dialog.cosmo_spin.setValue(78.4)
    assert "{df-hf; cosmo,epsilon=78.4}" in _text(dialog)
    dialog.method_combo.setCurrentText("CCSD(T)-F12")
    assert "{ccsd(t)-f12}" in _text(dialog)

    dialog.job_combo.setCurrentIndex(dialog.job_combo.findData("freq"))
    dialog.symm_check.setChecked(True)
    dialog.job_combo.setCurrentIndex(dialog.job_combo.findData("sp"))
    assert "{ccsd(t)-f12}" in _text(dialog)

    dialog.method_combo.setCurrentText("HF")
    assert "{df-hf; cosmo,epsilon=78.4}" in _text(dialog)


def test_edits_made_by_hand_are_kept_until_refresh(opened):
    _context, dialog = opened
    edited = _text(dialog) + "put,molden,water.molden\n"
    dialog.preview_text.setPlainText(edited)
    dialog.update_preview()
    assert not dialog.note_label.text()
    dialog.basis_combo.setCurrentText("cc-pVTZ")
    assert _text(dialog) == edited
    assert "edited by hand" in dialog.note_label.text()
    dialog.reset_preview()
    assert "put,molden" not in _text(dialog)
    assert "basis=cc-pVTZ" in _text(dialog)
    assert not dialog.note_label.text()


def test_preset_keeps_nosym_and_functional(opened, monkeypatch):
    _context, dialog = opened
    monkeypatch.setattr(
        dialog_module.QInputDialog, "getText", lambda *args: ("mine", True)
    )
    dialog.method_combo.setCurrentText("DFT")
    dialog.functional_combo.setCurrentIndex(
        dialog.functional_combo.findData("B3LYP3")
    )
    dialog.nosym_check.setChecked(False)
    dialog.save_preset_dialog()
    dialog.nosym_check.setChecked(True)
    dialog.functional_combo.setCurrentIndex(0)
    dialog.apply_selected_preset()
    assert "symmetry,nosym" not in _text(dialog)
    assert "{ks,b3lyp3}" in _text(dialog)
    # A preset of an earlier version has the name without the VWN form.
    dialog.presets_data["mine"] = {"method": "DFT", "functional": "B3LYP"}
    dialog.apply_selected_preset()
    assert "symmetry,nosym" in _text(dialog)
    assert "{ks,b3lyp}" in _text(dialog)
    assert dialog.functional_combo.currentText() == "B3LYP (VWN5)"


def test_ghost_atom_is_refused_and_not_counted(app, water_mol):
    mol = Chem.Mol(water_mol)
    mol.GetAtomWithIdx(1).SetProp("custom_symbol", "H:")
    dialog = MolproSetupDialog(None, mol)
    assert "ghost atom" in dialog.preview_text.toPlainText()
    assert dialog._generation_error
    # O and one H have 9 electrons.
    assert dialog.mult_spin.value() == 2
    dialog.close()
