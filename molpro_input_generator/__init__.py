"""Plugin entry points and metadata for the Molpro Input Generator plugin.

The plugin-facing conventions follow the existing non-Pro input
generators (Psi4 / NWChem / MOPAC): the same PLUGIN_* metadata set and
a ``run(mw)`` entry point that reads ``mw.current_mol``.  An
``initialize(context)`` entry is kept in addition so the package also
works with the context-based plugin API (see design.md).
"""

import logging

logger = logging.getLogger(__name__)

PLUGIN_NAME = "Molpro Input Generator"
PLUGIN_VERSION = "0.1.1"
PLUGIN_SUPPORTED_MOLEDITPY_VERSION = ">=5.0.0, <6.0.0"
PLUGIN_AUTHOR = "HiroYokoyama"
PLUGIN_DESCRIPTION = (
    "Generates input files for Molpro quantum chemistry calculations."
)
PLUGIN_TAGS = ["DFT", "Generator"]

_context = None  # Stored from initialize() so run() can use it


def run(mw):
    """House-style entry point: called from the Plugins menu by the host."""
    from PySide6.QtWidgets import QMessageBox

    from .dialog import MolproSetupDialog

    mol = getattr(mw, "current_mol", None)
    if not mol:
        QMessageBox.warning(mw, PLUGIN_NAME, "No molecule loaded.")
        return
    filename = getattr(mw, "current_file_path", None)
    dialog = MolproSetupDialog(parent=mw, mol=mol, filename=filename)
    dialog.exec()


def _open_dialog(context):
    from PySide6.QtWidgets import QMessageBox

    from .dialog import MolproSetupDialog

    mw = context.get_main_window()
    mol = None
    try:
        mol = context.current_molecule
    except Exception as exc:  # noqa: BLE001  # host without a molecule yet
        logger.warning("Molpro plugin: could not get current molecule: %s", exc)
    if mol is None or mol.GetNumAtoms() == 0:
        QMessageBox.warning(mw, PLUGIN_NAME, "No molecule loaded.")
        return
    existing = context.get_window("dialog")
    if existing is not None and existing.isVisible():
        existing.raise_()
        existing.activateWindow()
        return
    filename = getattr(mw, "current_file_path", None)
    dialog = MolproSetupDialog(parent=mw, mol=mol, filename=filename)
    context.register_window("dialog", dialog)
    dialog.show()


def initialize(context):
    """Initialize the Molpro Input Generator plugin: export menu entry."""
    global _context
    _context = context
    context.add_export_action(
        "Molpro Input...", lambda: _open_dialog(context)
    )
