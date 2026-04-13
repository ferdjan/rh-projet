from __future__ import annotations

import hashlib
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal
from typing import Any
from uuid import UUID

from psycopg import Connection
from psycopg.rows import dict_row


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class AppUserRecord:
    id: UUID
    username: str
    role_id: int
    role_name: str
    permission_codes: frozenset[str]


@dataclass(frozen=True)
class EmployeeListItem:
    id: UUID
    personnel_number: str
    display_name: str


@dataclass(frozen=True)
class EmployeeCurrentRecord:
    employee_id: UUID
    personnel_number: str
    it0001_department: str | None
    it0001_position: str | None
    it0002_first_name: str | None
    it0002_last_name: str | None
    it0002_birth_date: date | None
    it0008_base_salary: Decimal | None
    it0008_allowances: Decimal | None


def authenticate(conn: Connection, username: str, password: str) -> AppUserRecord | None:
    h = _hash_password(password)
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT u.id, u.username, u.role_id, r.name AS role_name
            FROM app_users u
            JOIN roles r ON r.id = u.role_id
            WHERE u.username = %s AND u.password_hash = %s
            """,
            (username, h),
        )
        row = cur.fetchone()
        if not row:
            return None
        cur.execute(
            """
            SELECT p.code
            FROM role_permissions rp
            JOIN permissions p ON p.id = rp.permission_id
            WHERE rp.role_id = %s
            """,
            (row["role_id"],),
        )
        codes = frozenset(r["code"] for r in cur.fetchall())
        return AppUserRecord(
            id=row["id"],
            username=row["username"],
            role_id=row["role_id"],
            role_name=row["role_name"],
            permission_codes=codes,
        )


def get_user_by_username(conn: Connection, username: str) -> AppUserRecord | None:
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT u.id, u.username, u.role_id, r.name AS role_name
            FROM app_users u
            JOIN roles r ON r.id = u.role_id
            WHERE u.username = %s
            """,
            (username,),
        )
        row = cur.fetchone()
        if not row:
            return None
        cur.execute(
            """
            SELECT p.code
            FROM role_permissions rp
            JOIN permissions p ON p.id = rp.permission_id
            WHERE rp.role_id = %s
            """,
            (row["role_id"],),
        )
        codes = frozenset(r["code"] for r in cur.fetchall())
        return AppUserRecord(
            id=row["id"],
            username=row["username"],
            role_id=row["role_id"],
            role_name=row["role_name"],
            permission_codes=codes,
        )


def list_employees(conn: Connection) -> list[EmployeeListItem]:
    today = date.today()
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """
            SELECT e.id, e.personnel_number,
                   COALESCE(
                       (SELECT CONCAT(p2.first_name, ' ', p2.last_name)
                        FROM it0002_personal_data p2
                        WHERE p2.employee_id = e.id
                          AND p2.valid_from <= %s
                          AND (p2.valid_to IS NULL OR p2.valid_to >= %s)
                        ORDER BY p2.valid_from DESC
                        LIMIT 1),
                       e.personnel_number
                   ) AS display_name
            FROM employees e
            ORDER BY e.personnel_number
            """,
            (today, today),
        )
        return [
            EmployeeListItem(
                id=r["id"],
                personnel_number=r["personnel_number"],
                display_name=r["display_name"],
            )
            for r in cur.fetchall()
        ]


def get_employee_current(conn: Connection, employee_id: UUID) -> EmployeeCurrentRecord | None:
    today = date.today()
    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(
            "SELECT id, personnel_number FROM employees WHERE id = %s",
            (str(employee_id),),
        )
        base = cur.fetchone()
        if not base:
            return None

        def one_it0001() -> dict[str, Any] | None:
            cur.execute(
                """
                SELECT department, position_title
                FROM it0001_organizational_assignment
                WHERE employee_id = %s AND valid_from <= %s
                  AND (valid_to IS NULL OR valid_to >= %s)
                ORDER BY valid_from DESC
                LIMIT 1
                """,
                (str(employee_id), today, today),
            )
            return cur.fetchone()

        def one_it0002() -> dict[str, Any] | None:
            cur.execute(
                """
                SELECT first_name, last_name, birth_date
                FROM it0002_personal_data
                WHERE employee_id = %s AND valid_from <= %s
                  AND (valid_to IS NULL OR valid_to >= %s)
                ORDER BY valid_from DESC
                LIMIT 1
                """,
                (str(employee_id), today, today),
            )
            return cur.fetchone()

        def one_it0008() -> dict[str, Any] | None:
            cur.execute(
                """
                SELECT base_salary, allowances
                FROM it0008_compensation
                WHERE employee_id = %s AND valid_from <= %s
                  AND (valid_to IS NULL OR valid_to >= %s)
                ORDER BY valid_from DESC
                LIMIT 1
                """,
                (str(employee_id), today, today),
            )
            return cur.fetchone()

        i1 = one_it0001()
        i2 = one_it0002()
        i8 = one_it0008()
        return EmployeeCurrentRecord(
            employee_id=base["id"],
            personnel_number=base["personnel_number"],
            it0001_department=i1["department"] if i1 else None,
            it0001_position=i1["position_title"] if i1 else None,
            it0002_first_name=i2["first_name"] if i2 else None,
            it0002_last_name=i2["last_name"] if i2 else None,
            it0002_birth_date=i2["birth_date"] if i2 else None,
            it0008_base_salary=i8["base_salary"] if i8 else None,
            it0008_allowances=i8["allowances"] if i8 else None,
        )


def hire_employee(
    conn: Connection,
    *,
    personnel_number: str,
    department: str,
    position_title: str,
    first_name: str,
    last_name: str,
    birth_date: date | None,
    base_salary: Decimal,
    allowances: Decimal,
    valid_from: date,
) -> UUID:
    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO employees (personnel_number) VALUES (%s) RETURNING id",
            (personnel_number,),
        )
        row = cur.fetchone()
        assert row
        eid = row[0]
        cur.execute(
            """
            INSERT INTO it0001_organizational_assignment (employee_id, department, position_title, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, NULL)
            """,
            (str(eid), department, position_title, valid_from),
        )
        cur.execute(
            """
            INSERT INTO it0002_personal_data
                (employee_id, first_name, last_name, birth_date, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, %s, NULL)
            """,
            (str(eid), first_name, last_name, birth_date, valid_from),
        )
        cur.execute(
            """
            INSERT INTO it0008_compensation
                (employee_id, base_salary, allowances, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, NULL)
            """,
            (str(eid), base_salary, allowances, valid_from),
        )
        return eid


def update_infotypes_current(
    conn: Connection,
    employee_id: UUID,
    *,
    department: str,
    position_title: str,
    first_name: str,
    last_name: str,
    birth_date: date | None,
    base_salary: Decimal,
    allowances: Decimal,
    valid_from: date,
) -> None:
    """Close current open records and insert new rows (simple time-slice model)."""
    with conn.cursor() as cur:
        cur.execute(
            "SELECT id FROM employees WHERE id = %s",
            (str(employee_id),),
        )
        if not cur.fetchone():
            raise ValueError("Employee not found")

        # Close open segments (valid_to NULL) as of day before new valid_from
        boundary = valid_from
        prev_day = boundary - timedelta(days=1)

        cur.execute(
            """
            UPDATE it0001_organizational_assignment
            SET valid_to = %s
            WHERE employee_id = %s AND valid_to IS NULL AND valid_from < %s
            """,
            (prev_day, str(employee_id), boundary),
        )
        cur.execute(
            """
            UPDATE it0002_personal_data
            SET valid_to = %s
            WHERE employee_id = %s AND valid_to IS NULL AND valid_from < %s
            """,
            (prev_day, str(employee_id), boundary),
        )
        cur.execute(
            """
            UPDATE it0008_compensation
            SET valid_to = %s
            WHERE employee_id = %s AND valid_to IS NULL AND valid_from < %s
            """,
            (prev_day, str(employee_id), boundary),
        )

        cur.execute(
            """
            INSERT INTO it0001_organizational_assignment
                (employee_id, department, position_title, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, NULL)
            """,
            (str(employee_id), department, position_title, boundary),
        )
        cur.execute(
            """
            INSERT INTO it0002_personal_data
                (employee_id, first_name, last_name, birth_date, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, %s, NULL)
            """,
            (str(employee_id), first_name, last_name, birth_date, boundary),
        )
        cur.execute(
            """
            INSERT INTO it0008_compensation
                (employee_id, base_salary, allowances, valid_from, valid_to)
            VALUES (%s, %s, %s, %s, NULL)
            """,
            (str(employee_id), base_salary, allowances, boundary),
        )


def seed_demo_users(conn: Connection) -> None:
    users = [
        ("admin", "admin123", "admin"),
        ("hr_editor", "editor123", "hr_editor"),
        ("hr_viewer", "viewer123", "hr_viewer"),
    ]
    with conn.cursor() as cur:
        for username, password, role_name in users:
            h = _hash_password(password)
            cur.execute("SELECT id FROM roles WHERE name = %s", (role_name,))
            r = cur.fetchone()
            if not r:
                continue
            cur.execute(
                """
                INSERT INTO app_users (username, password_hash, role_id)
                VALUES (%s, %s, %s)
                ON CONFLICT (username) DO UPDATE SET password_hash = EXCLUDED.password_hash
                """,
                (username, h, r[0]),
            )
