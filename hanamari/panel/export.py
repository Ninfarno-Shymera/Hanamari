import re
from pathlib import Path

from PyQt6.QtCore import QStandardPaths, pyqtSignal
from PyQt6.QtWidgets import QCheckBox, QFileDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from hanamari.panel.panels import MARGIN, Panel

WARNING = "The file will not be encrypted:\nanyone who has it can read it."
FORBIDDEN = r'[<>:"/\\|?*]'              # Windows does not allow them in a name


class DownloadPanel(Panel):
    """Warns that the file is not encrypted, and asks what to download."""

    chosen = pyqtSignal(bool)                # every tab, or only the open one

    def __init__(self, parent):
        super().__init__(parent)
        self.all = QCheckBox("All the tabs")
        self.all.setChecked(True)
        cancel = QPushButton("Cancel")
        cancel.clicked.connect(self.reject)
        pdf = QPushButton("PDF")
        pdf.setDefault(True)
        pdf.clicked.connect(self._choose)

        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(pdf)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(MARGIN, MARGIN, MARGIN, MARGIN)
        layout.setSpacing(12)
        layout.addWidget(QLabel(WARNING))
        layout.addWidget(self.all)
        layout.addLayout(buttons)

    def _choose(self) -> None:
        self.accept()
        self.chosen.emit(self.all.isChecked())


def askPath(window, title: str) -> Path | None:
    """Where to save the file. None means that it was cancelled."""
    folder = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
    name = re.sub(FORBIDDEN, "", title).strip(" .") or "Untitled"
    path, _ = QFileDialog.getSaveFileName(window, "Download", f"{folder}/{name}.pdf", "PDF (*.pdf)")
    return Path(path) if path else None