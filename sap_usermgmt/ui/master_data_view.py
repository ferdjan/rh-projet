from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate, Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from sap_usermgmt.ui.workers import DbSignals, run_get_employee, run_list_employees, run_update_master


class MasterDataView(QWidget):
    def __init__(self, database_url: str, can_write: bool, parent=None):
        super().__init__(parent)
        self._database_url = database_url
        self._can_write = can_write
        self._current_employee_id: str | None = None

        self._combo = QComboBox()
        self._combo.setMinimumWidth(320)
        self._combo.currentIndexChanged.connect(self._on_combo_changed)

        refresh = QPushButton("Actualiser la liste")
        refresh.clicked.connect(self._reload_list)

        top = QHBoxLayout()
        top.addWidget(QLabel("Employé (matchcode)"))
        top.addWidget(self._combo, stretch=1)
        top.addWidget(refresh)

        self._it1_dept = QLineEdit()
        self._it1_pos = QLineEdit()
        g1 = QGroupBox("IT0001 — Affectation organisationnelle")
        f1 = QFormLayout(g1)
        f1.addRow("Service", self._it1_dept)
        f1.addRow("Poste", self._it1_pos)

        self._it2_fn = QLineEdit()
        self._it2_ln = QLineEdit()
        self._it2_bd = QDateEdit()
        self._it2_bd.setCalendarPopup(True)
        self._it2_bd.setSpecialValueText("")
        self._it2_bd.setDate(QDate.currentDate())
        g2 = QGroupBox("IT0002 — Données personnelles")
        f2 = QFormLayout(g2)
        f2.addRow("Prénom", self._it2_fn)
        f2.addRow("Nom", self._it2_ln)
        f2.addRow("Date de naissance", self._it2_bd)

        self._it8_base = QDoubleSpinBox()
        self._it8_base.setMaximum(1e12)
        self._it8_base.setDecimals(2)
        self._it8_allow = QDoubleSpinBox()
        self._it8_allow.setMaximum(1e12)
        self._it8_allow.setDecimals(2)
        g8 = QGroupBox("IT0008 — Rémunération")
        f8 = QFormLayout(g8)
        f8.addRow("Salaire de base", self._it8_base)
        f8.addRow("Indemnités", self._it8_allow)

        self._valid_from = QDateEdit()
        self._valid_from.setCalendarPopup(True)
        self._valid_from.setDate(QDate.currentDate())

        tabs = QTabWidget()
        tabs.addTab(g1, "IT0001")
        tabs.addTab(g2, "IT0002")
        tabs.addTab(g8, "IT0008")

        self._save = QPushButton("Enregistrer (nouvelle tranche)")
        self._save.setEnabled(can_write)
        self._save.clicked.connect(self._save_clicked)

        vf = QFormLayout()
        vf.addRow("Valide à partir du", self._valid_from)

        root = QVBoxLayout(self)
        root.addLayout(top)
        root.addWidget(tabs)
        root.addLayout(vf)
        root.addWidget(self._save, alignment=Qt.AlignmentFlag.AlignLeft)
        root.addStretch()

        self._sig = DbSignals(self)
        self._sig.ok_list.connect(self._on_list)
        self._sig.err.connect(self._on_err)
        self._sig.ok_record.connect(self._on_record)
        self._sig.ok_void.connect(self._on_save_ok)

        self._loading_list = False

    def refresh(self) -> None:
        self._reload_list()

    def _reload_list(self) -> None:
        self._loading_list = True
        self._combo.clear()
        self._combo.addItem("— Chargement…", "")
        run_list_employees(self._database_url, self._sig)

    def _on_list(self, rows: list) -> None:
        self._loading_list = True
        self._combo.clear()
        self._combo.addItem("— Sélectionner —", "")
        for r in rows:
            self._combo.addItem(f"{r['personnel_number']} — {r['display_name']}", r["id"])
        self._loading_list = False
        if self._combo.count() > 1:
            self._combo.setCurrentIndex(1)

    def _on_combo_changed(self, _idx: int) -> None:
        if self._loading_list:
            return
        eid = self._combo.currentData()
        if not eid:
            self._clear_form()
            return
        self._current_employee_id = str(eid)
        run_get_employee(self._database_url, self._current_employee_id, self._sig)

    def _clear_form(self) -> None:
        self._current_employee_id = None
        for w in (
            self._it1_dept,
            self._it1_pos,
            self._it2_fn,
            self._it2_ln,
        ):
            w.clear()
        self._it8_base.setValue(0)
        self._it8_allow.setValue(0)

    def _on_record(self, data: object) -> None:
        if not isinstance(data, dict):
            return
        if "it0001_department" not in data:
            return
        self._it1_dept.setText(data.get("it0001_department") or "")
        self._it1_pos.setText(data.get("it0001_position") or "")
        self._it2_fn.setText(data.get("it0002_first_name") or "")
        self._it2_ln.setText(data.get("it0002_last_name") or "")
        bd = data.get("it0002_birth_date")
        if bd:
            self._it2_bd.setDate(QDate.fromString(str(bd), Qt.DateFormat.ISODate))
        else:
            self._it2_bd.setDate(QDate.currentDate())
        self._it8_base.setValue(float(data.get("it0008_base_salary") or 0))
        self._it8_allow.setValue(float(data.get("it0008_allowances") or 0))

    def _on_err(self, msg: str) -> None:
        QMessageBox.warning(self, "Données", msg)

    def _save_clicked(self) -> None:
        if not self._can_write:
            return
        eid = self._current_employee_id
        if not eid:
            QMessageBox.information(self, "Enregistrer", "Sélectionnez un employé.")
            return
        vf = self._valid_from.date().toPython()
        if not isinstance(vf, date):
            vf = date.today()
        bd_q = self._it2_bd.date()
        birth: date | None = bd_q.toPython() if self._it2_bd.date().isValid() else None
        payload = {
            "department": self._it1_dept.text().strip(),
            "position_title": self._it1_pos.text().strip(),
            "first_name": self._it2_fn.text().strip(),
            "last_name": self._it2_ln.text().strip(),
            "birth_date": birth,
            "base_salary": self._it8_base.value(),
            "allowances": self._it8_allow.value(),
            "valid_from": vf,
        }
        if not payload["department"] or not payload["position_title"]:
            QMessageBox.warning(self, "Validation", "IT0001 : service et poste requis.")
            return
        if not payload["first_name"] or not payload["last_name"]:
            QMessageBox.warning(self, "Validation", "IT0002 : prénom et nom requis.")
            return
        run_update_master(self._database_url, eid, payload, self._sig)

    def _on_save_ok(self) -> None:
        QMessageBox.information(self, "Enregistrer", "Tranche enregistrée.")
        if self._current_employee_id:
            run_get_employee(self._database_url, self._current_employee_id, self._sig)
