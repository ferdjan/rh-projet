from __future__ import annotations

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
)

from sap_usermgmt.db.repository import AppUserRecord
from sap_usermgmt.ui.workers import DbSignals, run_auth


class LoginDialog(QDialog):
    def __init__(self, database_url: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Connexion")
        self._database_url = database_url
        self.user: AppUserRecord | None = None

        self._user_edit = QLineEdit()
        self._user_edit.setPlaceholderText("admin")
        self._pass_edit = QLineEdit()
        self._pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self._pass_edit.setPlaceholderText("Mot de passe")

        form = QFormLayout()
        form.addRow("Utilisateur", self._user_edit)
        form.addRow("Mot de passe", self._pass_edit)

        self._buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self._buttons.accepted.connect(self._try_login)
        self._buttons.rejected.connect(self.reject)

        self._status = QLabel("")
        self._status.setWordWrap(True)

        root = QVBoxLayout(self)
        root.addLayout(form)
        root.addWidget(self._status)
        root.addWidget(self._buttons)

        self._sig = DbSignals(self)
        self._sig.ok_record.connect(self._on_auth_ok)
        self._sig.err.connect(self._on_auth_err)

    def _try_login(self) -> None:
        u = self._user_edit.text().strip()
        p = self._pass_edit.text()
        if not u or not p:
            self._status.setText("Saisissez utilisateur et mot de passe.")
            return
        self._status.setText("Connexion…")
        self._buttons.setEnabled(False)
        run_auth(self._database_url, u, p, self._sig)

    def _on_auth_ok(self, user: object) -> None:
        self._buttons.setEnabled(True)
        if isinstance(user, AppUserRecord):
            self.user = user
            self.accept()
        else:
            self._status.setText("Réponse inattendue du serveur.")

    def _on_auth_err(self, msg: str) -> None:
        self._buttons.setEnabled(True)
        self._status.setText(msg)
        QMessageBox.warning(self, "Connexion", msg)
