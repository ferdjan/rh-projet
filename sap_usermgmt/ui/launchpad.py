from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QLabel, QPushButton, QScrollArea, QVBoxLayout, QWidget

from sap_usermgmt.ui.flow_layout import FlowLayout


class LaunchpadView(QWidget):
    """Fiori-style tile area."""

    def __init__(self, parent=None):
        super().__init__(parent)
        title = QLabel("Launchpad")
        title.setObjectName("LaunchpadTitle")
        title.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)

        self._flow_host = QWidget()
        self._flow = FlowLayout(self._flow_host, margin=8, h_spacing=12, v_spacing=12)
        self._flow_host.setLayout(self._flow)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self._flow_host)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.addWidget(title)
        root.addWidget(scroll, stretch=1)

        self._tiles: dict[str, QPushButton] = {}

    def set_tiles(
        self,
        specs: list[tuple[str, str, Callable[[], None]]],
    ) -> None:
        """specs: (key, label, on_click). Clears previous tiles."""
        while self._flow.count():
            item = self._flow.takeAt(0)
            if item and item.widget():
                item.widget().deleteLater()
        self._tiles.clear()

        for key, label, handler in specs:
            btn = QPushButton(label)
            btn.setObjectName("TileButton")
            btn.setMinimumSize(160, 96)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(handler)
            self._flow.addWidget(btn)
            self._tiles[key] = btn

    def set_tile_visible(self, key: str, visible: bool) -> None:
        b = self._tiles.get(key)
        if b:
            b.setVisible(visible)
