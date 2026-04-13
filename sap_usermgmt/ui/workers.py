from __future__ import annotations

from dataclasses import asdict
from datetime import date
from decimal import Decimal
from uuid import UUID

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal, Slot

from sap_usermgmt.db.connection import connection_ctx
from sap_usermgmt.db.repository import (
    authenticate,
    get_employee_current,
    hire_employee,
    list_employees,
    update_infotypes_current,
)


class DbSignals(QObject):
    ok_list = Signal(list)
    err = Signal(str)
    ok_record = Signal(object)
    ok_void = Signal()
    ok_uuid = Signal(str)


_pool = QThreadPool.globalInstance()


class _ListEmployeesTask(QRunnable):
    def __init__(self, database_url: str, sig: DbSignals):
        super().__init__()
        self._url = database_url
        self._sig = sig

    @Slot()
    def run(self) -> None:
        try:
            with connection_ctx(self._url) as conn:
                rows = list_employees(conn)
            payload = [
                {
                    "id": str(r.id),
                    "personnel_number": r.personnel_number,
                    "display_name": r.display_name,
                }
                for r in rows
            ]
            self._sig.ok_list.emit(payload)
        except Exception as e:  # noqa: BLE001
            self._sig.err.emit(str(e))


class _AuthTask(QRunnable):
    def __init__(self, database_url: str, username: str, password: str, sig: DbSignals):
        super().__init__()
        self._url = database_url
        self._user = username
        self._pw = password
        self._sig = sig

    @Slot()
    def run(self) -> None:
        try:
            with connection_ctx(self._url) as conn:
                user = authenticate(conn, self._user, self._pw)
            if user is None:
                self._sig.err.emit("Identifiants invalides.")
                return
            self._sig.ok_record.emit(user)
        except Exception as e:  # noqa: BLE001
            self._sig.err.emit(str(e))


class _GetEmployeeTask(QRunnable):
    def __init__(self, database_url: str, employee_id: str, sig: DbSignals):
        super().__init__()
        self._url = database_url
        self._eid = employee_id
        self._sig = sig

    @Slot()
    def run(self) -> None:
        try:
            with connection_ctx(self._url) as conn:
                rec = get_employee_current(conn, UUID(self._eid))
            if rec is None:
                self._sig.err.emit("Employé introuvable.")
                return
            d = asdict(rec)
            d["employee_id"] = str(rec.employee_id)
            for k, v in list(d.items()):
                if isinstance(v, date):
                    d[k] = v.isoformat()
                elif isinstance(v, Decimal):
                    d[k] = str(v)
            self._sig.ok_record.emit(d)
        except Exception as e:  # noqa: BLE001
            self._sig.err.emit(str(e))


class _HireTask(QRunnable):
    def __init__(self, database_url: str, payload: dict, sig: DbSignals):
        super().__init__()
        self._url = database_url
        self._payload = payload
        self._sig = sig

    @Slot()
    def run(self) -> None:
        try:
            p = self._payload
            with connection_ctx(self._url) as conn:
                eid = hire_employee(
                    conn,
                    personnel_number=p["personnel_number"],
                    department=p["department"],
                    position_title=p["position_title"],
                    first_name=p["first_name"],
                    last_name=p["last_name"],
                    birth_date=p.get("birth_date"),
                    base_salary=Decimal(str(p["base_salary"])),
                    allowances=Decimal(str(p["allowances"])),
                    valid_from=p["valid_from"],
                )
            self._sig.ok_uuid.emit(str(eid))
        except Exception as e:  # noqa: BLE001
            self._sig.err.emit(str(e))


class _UpdateMasterTask(QRunnable):
    def __init__(self, database_url: str, employee_id: str, payload: dict, sig: DbSignals):
        super().__init__()
        self._url = database_url
        self._eid = employee_id
        self._payload = payload
        self._sig = sig

    @Slot()
    def run(self) -> None:
        try:
            p = self._payload
            with connection_ctx(self._url) as conn:
                update_infotypes_current(
                    conn,
                    UUID(self._eid),
                    department=p["department"],
                    position_title=p["position_title"],
                    first_name=p["first_name"],
                    last_name=p["last_name"],
                    birth_date=p.get("birth_date"),
                    base_salary=Decimal(str(p["base_salary"])),
                    allowances=Decimal(str(p["allowances"])),
                    valid_from=p["valid_from"],
                )
            self._sig.ok_void.emit()
        except Exception as e:  # noqa: BLE001
            self._sig.err.emit(str(e))


def run_list_employees(database_url: str, sig: DbSignals) -> None:
    _pool.start(_ListEmployeesTask(database_url, sig))


def run_auth(database_url: str, username: str, password: str, sig: DbSignals) -> None:
    _pool.start(_AuthTask(database_url, username, password, sig))


def run_get_employee(database_url: str, employee_id: str, sig: DbSignals) -> None:
    _pool.start(_GetEmployeeTask(database_url, employee_id, sig))


def run_hire(database_url: str, payload: dict, sig: DbSignals) -> None:
    _pool.start(_HireTask(database_url, payload, sig))


def run_update_master(database_url: str, employee_id: str, payload: dict, sig: DbSignals) -> None:
    _pool.start(_UpdateMasterTask(database_url, employee_id, payload, sig))
