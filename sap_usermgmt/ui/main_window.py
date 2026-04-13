from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QDialog,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from sap_usermgmt.app.config import AppConfig
from sap_usermgmt.db.repository import AppUserRecord
from sap_usermgmt.domain.rbac import has_permission
from sap_usermgmt.ui.hiring_wizard import HiringWizard
from sap_usermgmt.ui.launchpad import LaunchpadView
from sap_usermgmt.ui.master_data_view import MasterDataView
from sap_usermgmt.ui.workers import DbSignals, run_hire


class MainWindow(QMainWindow):
    IDX_HOME = 0
    IDX_MASTER = 1
    IDX_HIRE = 2

    def __init__(self, config: AppConfig, user: AppUserRecord, parent=None):
        super().__init__(parent)
        self._config = config
        self._user = user
        self.setWindowTitle(f"Gestion utilisateurs — {user.username} ({user.role_name})")
        self.resize(1100, 720)

        self._stack = QStackedWidget()
        self._launch = LaunchpadView()
        self._master = MasterDataView(
            config.database_url,
            can_write=has_permission(user, "data.write"),
        )
        self._hire_page = self._build_hire_page()

        self._stack.addWidget(self._launch)
        self._stack.addWidget(self._master)
        self._stack.addWidget(self._hire_page)

        self._build_launchpad_tiles()
        self._apply_rbac_ui()

        central = QWidget()
        lay = QVBoxLayout(central)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(self._stack)
        self.setCentralWidget(central)

        self._build_toolbar()

        self._hire_sig = DbSignals(self)
        self._hire_sig.ok_uuid.connect(self._on_hire_ok)
        self._hire_sig.err.connect(self._on_hire_err)

    def _build_toolbar(self) -> None:
        tb = QToolBar("T-Code")
        tb.setMovable(False)
        self.addToolBar(Qt.ToolBarArea.TopToolBarArea, tb)
        tb.addWidget(QLabel("T-Code "))
        self._tcode = QLineEdit()
        self._tcode.setPlaceholderText("/n/MASTER, /n/HIRE, /n/HOME…")
        self._tcode.setMinimumWidth(280)
        self._tcode.returnPressed.connect(self._run_tcode)
        tb.addWidget(self._tcode)
        go = QPushButton("Exécuter")
        go.clicked.connect(self._run_tcode)
        tb.addWidget(go)

        act_home = QAction("Launchpad", self)
        act_home.triggered.connect(self._go_home)
        self.menuBar().addAction(act_home)

    def _build_hire_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        lay.addWidget(QLabel("Assistant d’embauche — lancez le flux guidé ci-dessous."))
        btn = QPushButton("Démarrer l’assistant…")
        btn.clicked.connect(self._open_hire_wizard)
        lay.addWidget(btn, alignment=Qt.AlignmentFlag.AlignLeft)
        lay.addStretch()
        return w

    def _build_launchpad_tiles(self) -> None:
        self._launch.set_tiles(
            [
                (
                    "master",
                    "Données maîtres\n(IT0001 / 0002 / 0008)",
                    self._go_master,
                ),
                (
                    "hire",
                    "Assistant\nd’embauche",
                    self._go_hire,
                ),
                (
                    "home",
                    "Accueil\n(Launchpad)",
                    self._go_home,
                ),
            ]
        )

    def _apply_rbac_ui(self) -> None:
        u = self._user
        self._launch.set_tile_visible("master", has_permission(u, "tile.master_data"))
        self._launch.set_tile_visible("hire", has_permission(u, "tile.hiring_wizard"))
        #self._tcode.setEnabled(has_permission(u, "tcode.execute"))

    def _normalize_tcode(self, raw: str) -> str:
        s = raw.strip().upper()
        if s.startswith("/N/"):
            s = s[3:]
        return s

    def _run_tcode(self) -> None:
        if not has_permission(self._user, "tcode.execute"):
            QMessageBox.warning(self, "T-Code", "Permission refusée.")
            return
        code = self._normalize_tcode(self._tcode.text())
        if not code or code in ("HOME", "LAUNCH", "LAUNCHPAD"):
            self._go_home()
            return
        if code in ("MASTER", "PA20", "PA30"):
            self._go_master()
            return
        if code in ("HIRE", "ADD_USER", "PA40"):
            self._go_hire()
            return
        QMessageBox.information(self, "T-Code", f"Code inconnu : {code!r}")

    def _go_home(self) -> None:
        self._stack.setCurrentIndex(self.IDX_HOME)

    def _go_master(self) -> None:
        if not has_permission(self._user, "screen.master_data"):
            QMessageBox.warning(self, "Navigation", "Permission refusée (données maîtres).")
            return
        self._stack.setCurrentIndex(self.IDX_MASTER)
        self._master.refresh()

    def _go_hire(self) -> None:
        if not has_permission(self._user, "screen.hiring_wizard"):
            QMessageBox.warning(self, "Navigation", "Permission refusée (embauche).")
            return
        self._stack.setCurrentIndex(self.IDX_HIRE)

    def _open_hire_wizard(self) -> None:
        if not has_permission(self._user, "screen.hiring_wizard"):
            QMessageBox.warning(self, "Embauche", "Permission refusée.")
            return
        if not has_permission(self._user, "data.write"):
            QMessageBox.warning(self, "Embauche", "Écriture interdite pour ce rôle.")
            return
        wiz = HiringWizard(self)
        if wiz.exec() != QDialog.DialogCode.Accepted:
            return
        try:
            payload = wiz.collect_payload()
        except ValueError as e:
            QMessageBox.warning(self, "Embauche", str(e))
            return
        run_hire(self._config.database_url, payload, self._hire_sig)

    def _on_hire_ok(self, eid: str) -> None:
        QMessageBox.information(self, "Embauche", f"Employé créé : {eid}")
        self._go_home()

    def _on_hire_err(self, msg: str) -> None:
        QMessageBox.critical(self, "Embauche", msg)
