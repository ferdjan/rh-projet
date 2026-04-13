from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QDialog

from sap_usermgmt.app.config import load_config
from sap_usermgmt.db.connection import connection_ctx
from sap_usermgmt.db.repository import get_user_by_username
from sap_usermgmt.ui.login_dialog import LoginDialog
from sap_usermgmt.ui.main_window import MainWindow


def main() -> int:
    try:
        cfg = load_config()
    except RuntimeError as e:
        print(e, file=sys.stderr)
        return 1

    app = QApplication(sys.argv)
    app.setApplicationName("SAP-style User Management")

    root = Path(__file__).resolve().parent.parent
    qss = root / "resources" / "theme.qss"
    if qss.is_file():
        app.setStyleSheet(qss.read_text(encoding="utf-8"))

    user = None
    if cfg.demo_user:
        try:
            with connection_ctx(cfg.database_url) as conn:
                user = get_user_by_username(conn, cfg.demo_user)
        except Exception:
            user = None

    if user is None:
        dlg = LoginDialog(cfg.database_url)
        if dlg.exec() != QDialog.DialogCode.Accepted or dlg.user is None:
            return 0
        user = dlg.user

    win = MainWindow(cfg, user)
    win.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
