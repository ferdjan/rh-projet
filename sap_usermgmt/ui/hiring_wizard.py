from __future__ import annotations

from datetime import date

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QLineEdit,
    QMessageBox,
    QVBoxLayout,
    QWizard,
    QWizardPage,
)


class HiringWizard(QWizard):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Assistant d’embauche")
        self.setOption(QWizard.WizardOption.NoBackButtonOnStartPage, True)

        self._page_personal = QWizardPage()
        self._page_personal.setTitle("Données personnelles")
        self._pn = QLineEdit()
        self._fn = QLineEdit()
        self._ln = QLineEdit()
        self._bd = QDateEdit()
        self._bd.setCalendarPopup(True)
        self._bd.setSpecialValueText("")
        self._vf = QDateEdit()
        self._vf.setCalendarPopup(True)
        self._vf.setDate(QDate.currentDate())
        fp = QFormLayout()
        fp.addRow("Matricule", self._pn)
        fp.addRow("Prénom", self._fn)
        fp.addRow("Nom", self._ln)
        fp.addRow("Date de naissance", self._bd)
        fp.addRow("Début de validité (infotypes)", self._vf)
        w1 = QVBoxLayout(self._page_personal)
        w1.addLayout(fp)

        self._page_org = QWizardPage()
        self._page_org.setTitle("Affectation")
        self._dept = QLineEdit()
        self._pos = QLineEdit()
        fo = QFormLayout()
        fo.addRow("Service", self._dept)
        fo.addRow("Poste", self._pos)
        w2 = QVBoxLayout(self._page_org)
        w2.addLayout(fo)

        self._page_pay = QWizardPage()
        self._page_pay.setTitle("Rémunération")
        self._base = QDoubleSpinBox()
        self._base.setMaximum(1e12)
        self._base.setDecimals(2)
        self._allow = QDoubleSpinBox()
        self._allow.setMaximum(1e12)
        self._allow.setDecimals(2)
        f8 = QFormLayout()
        f8.addRow("Salaire de base", self._base)
        f8.addRow("Indemnités", self._allow)
        w3 = QVBoxLayout(self._page_pay)
        w3.addLayout(f8)

        self.addPage(self._page_personal)
        self.addPage(self._page_org)
        self.addPage(self._page_pay)

    def collect_payload(self) -> dict:
        pn = self._pn.text().strip()
        fn = self._fn.text().strip()
        ln = self._ln.text().strip()
        dept = self._dept.text().strip()
        pos = self._pos.text().strip()
        if not pn or not fn or not ln:
            raise ValueError("Matricule, prénom et nom sont requis.")
        if not dept or not pos:
            raise ValueError("Service et poste requis.")
        vf = self._vf.date().toPython()
        if not isinstance(vf, date):
            vf = date.today()
        birth = self._bd.date().toPython()
        birth_d: date | None = birth if self._bd.date().isValid() else None
        return {
            "personnel_number": pn,
            "first_name": fn,
            "last_name": ln,
            "birth_date": birth_d,
            "department": dept,
            "position_title": pos,
            "base_salary": self._base.value(),
            "allowances": self._allow.value(),
            "valid_from": vf,
        }

    def validateCurrentPage(self) -> bool:
        if self.currentPage() == self._page_personal:
            if not self._pn.text().strip() or not self._fn.text().strip() or not self._ln.text().strip():
                QMessageBox.warning(self, "Validation", "Renseignez matricule, prénom et nom.")
                return False
        if self.currentPage() == self._page_org:
            if not self._dept.text().strip() or not self._pos.text().strip():
                QMessageBox.warning(self, "Validation", "Renseignez service et poste.")
                return False
        return True
