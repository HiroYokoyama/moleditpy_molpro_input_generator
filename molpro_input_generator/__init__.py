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
PLUGIN_VERSION = "0.1.6"
PLUGIN_SUPPORTED_MOLEDITPY_VERSION = ">=5.0.0, <6.0.0"
PLUGIN_SUPPORTED_PYTHON_VERSION = ">=3.9"
PLUGIN_AUTHOR = "HiroYokoyama"
PLUGIN_DESCRIPTION = (
    "Generates input files for Molpro quantum chemistry calculations."
)
PLUGIN_TAGS = ["DFT", "Generator"]

_context = None  # Stored from initialize() so run() can use it


def _current_file(mw):
    """Return the path of the open file, or None."""
    for owner, name in ((_context, "get_current_file"), (mw, "get_current_file_path")):
        getter = getattr(owner, name, None)
        if callable(getter):
            return getter()
    return None


def _current_molecule(context):
    """Return the editor's molecule, or None."""
    try:
        return context.current_molecule
    except Exception as exc:  # noqa: BLE001  # host without a molecule yet
        logger.warning("Molpro plugin: could not get current molecule: %s", exc)
        return None


def run(mw):
    """House-style entry point: called from the Plugins menu by the host."""
    from PySide6.QtWidgets import QMessageBox

    from .dialog import MolproSetupDialog

    mol = getattr(mw, "current_mol", None)
    if not mol:
        QMessageBox.warning(mw, PLUGIN_NAME, "No molecule loaded.")
        return
    dialog = MolproSetupDialog(parent=mw, mol=mol, filename=_current_file(mw))
    dialog.exec()


def _open_dialog(context):
    from PySide6.QtWidgets import QMessageBox

    from .dialog import MolproSetupDialog

    mw = context.get_main_window()
    mol = _current_molecule(context)
    if mol is None or mol.GetNumAtoms() == 0:
        QMessageBox.warning(mw, PLUGIN_NAME, "No molecule loaded.")
        return
    existing = context.get_window("dialog")
    if existing is not None and existing.isVisible():
        existing.filename = _current_file(mw)
        # Raising an active window is no event that would make it look.
        existing.follow_molecule()
        existing.raise_()
        existing.activateWindow()
        return
    dialog = MolproSetupDialog(
        parent=mw, mol=mol, filename=_current_file(mw),
        get_molecule=lambda: _current_molecule(context),
    )
    context.register_window("dialog", dialog)
    dialog.show()


def initialize(context):
    """Initialize the Molpro Input Generator plugin: export menu entry."""
    global _context
    _context = context
    context.add_export_action(
        "Molpro Input...", lambda: _open_dialog(context)
    )
