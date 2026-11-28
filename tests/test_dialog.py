"""Dialog tests (skipped when PySide6/RDKit are unavailable)."""

import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

pytest.importorskip("PySide6")
pytest.importorskip("rdkit")

from PySide6.QtWidgets import QApplication  # noqa: E402
from rdkit import Chem  # noqa: E402

from molpro_input_generator.dialog import MolproSetupDialog  # noqa: E402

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
