"""Sidebar navigation and bounded page surfaces."""
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup, QFrame, QHBoxLayout, QLabel, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

from . import __version__
from .resources import resource_path

_ICONS = {
    "Overview": '<path d="M3 10 12 3l9 7v10h-6v-7H9v7H3z"/>',
    "Settings": '<path d="M4 7h16M4 17h16"/><circle cx="9" cy="7" r="2.5"/><circle cx="15" cy="17" r="2.5"/>',
    "ML Assistance": '<rect x="5" y="5" width="14" height="14" rx="3"/><path d="M9 1v4m6-4v4M9 19v4m6-4v4M1 9h4m-4 6h4m14-6h4m-4 6h4"/><path d="m9 12 2 2 4-5"/>',
    "Help / About": '<circle cx="12" cy="12" r="9"/><path d="M9 9a3 3 0 0 1 6 0c0 3-3 3-3 6m0 3h.01"/>',
    "Diagnostics": '<path d="M2 12h5l3-7 4 14 3-7h5"/>',
}


def navigation_icon(name):
    paths = _ICONS.get(name, "")
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24" viewBox="0 0 24 24">'
           f'<g fill="none" stroke="#A6B9C8" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{paths}</g></svg>')
    pixmap = QPixmap()
    pixmap.loadFromData(svg.encode(), "SVG")
    return QIcon(pixmap)


class SidebarPages(QWidget):
    currentChanged = Signal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("appRoot")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        sidebar = QFrame(self)
        sidebar.setObjectName("appSidebar")
        sidebar.setFixedWidth(190)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(14, 22, 14, 18)
        side.setSpacing(8)
        logo = QLabel(sidebar)
        pixmap = QPixmap(str(resource_path("assets/tremorshield.svg")))
        logo.setPixmap(pixmap.scaled(30, 30, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
        logo.setAlignment(Qt.AlignmentFlag.AlignLeft)
        brand = QLabel("TREMORSHIELD", sidebar)
        brand.setObjectName("sidebarBrand")
        identity = QHBoxLayout()
        identity.setSpacing(6)
        identity.addWidget(logo)
        identity.addWidget(brand)
        side.addLayout(identity)
        side.addSpacing(22)
        self.buttons = []
        self.pages = []
        self.names = []
        self.group = QButtonGroup(self)
        self.group.setExclusive(True)
        self.side_layout = side
        side.addStretch(1)
        version = QLabel(f"Version {__version__}", sidebar)
        version.setObjectName("mutedText")
        side.addWidget(version)
        self.stack = QStackedWidget(self)
        self.stack.setObjectName("pageSurface")
        layout.addWidget(sidebar)
        content = QWidget(self)
        content.setObjectName("pageSurface")
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(0)
        self.content_layout.addWidget(self.stack, 1)
        layout.addWidget(content, 1)
        self.side_layout.setStretchFactor(version, 0)

    def addTab(self, widget, name):
        index = len(self.pages)
        self.pages.append(widget)
        self.names.append(name)
        button = QPushButton(name, self)
        button.setObjectName("navigationButton")
        button.setIcon(navigation_icon(name))
        button.setCheckable(True)
        button.setAccessibleName(name)
        button.clicked.connect(lambda checked=False, i=index: self.setCurrentIndex(i))
        self.group.addButton(button, index)
        self.buttons.append(button)
        self.side_layout.insertWidget(index + 2, button)
        wrapper = QWidget()
        wrapper.setObjectName("pageSurface")
        row = QHBoxLayout(wrapper)
        row.setContentsMargins(0, 0, 0, 0)
        widget.setMaximumWidth(1040)
        row.addWidget(widget, 1)
        self.stack.addWidget(wrapper)
        if index == 0:
            button.setChecked(True)
        return index

    def count(self):
        return len(self.pages)

    def tabText(self, index):
        return self.names[index]

    def indexOf(self, widget):
        return self.pages.index(widget) if widget in self.pages else -1

    def currentIndex(self):
        return self.stack.currentIndex()

    def currentWidget(self):
        index = self.currentIndex()
        return self.pages[index] if index >= 0 else None

    def setCurrentIndex(self, index):
        if 0 <= index < self.count():
            changed = index != self.currentIndex()
            self.stack.setCurrentIndex(index)
            self.buttons[index].setChecked(True)
            if changed:
                self.currentChanged.emit(index)
