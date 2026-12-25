"""Shared visual system for the desktop application."""
from PySide6.QtGui import QFont

TOKENS = {
    "background": "#0D1520", "sidebar": "#141F2C", "card": "#172431",
    "accent": "#43C6B5", "text": "#F1F5F9", "secondary": "#A6B9C8",
    "border": "#293845", "danger": "#E5A0A6",
}

_STYLESHEET = """
QWidget { color: {text}; font-family: "Segoe UI"; font-size: 11pt; }
QMainWindow, QDialog, QWidget#appRoot, QWidget#pageSurface { background: {background}; }
QLabel, QCheckBox { background: transparent; border: 0; }
QFrame#appSidebar { background: {sidebar}; border-right: 1px solid {border}; }
QLabel#sidebarBrand { font-size: 11pt; font-weight: 700; }
QLabel#pageTitle, QLabel#brandTitle { font-size: 21pt; font-weight: 700; }
QLabel#cardTitle { font-size: 13pt; font-weight: 600; }
QLabel#mutedText, QLabel#brandSubtitle, QLabel#statusDetail,
QLabel#systemStatusLabel, QLabel#mlAvailabilitySummary { color: {secondary}; }
QLabel#runtimeStatus { color: {secondary}; font-size: 12pt; font-weight: 600; }
QLabel#runtimeStatus[runtimeState="on"] { color: {accent}; }
QLabel#runtimeStatus[runtimeState="error"], QLabel#runtimeStatus[runtimeState="recovery"] { color: {danger}; }
QLabel#runtimeStatus[runtimeState="bypass"], QLabel#runtimeStatus[runtimeState="starting"] { color: #F2C36D; }
QFrame#surfaceCard, QFrame#stabilizationCard, QFrame#panelCard {
    background: {card}; border: 1px solid {border}; border-radius: 12px;
}
QFrame#stabilizationCard[runtimeState="on"] { border-color: {accent}; }
QFrame#stabilizationCard[runtimeState="error"], QFrame#stabilizationCard[runtimeState="recovery"] { border-color: {danger}; }
QWidget#appFooter { background: {background}; border-top: 1px solid {border}; }
QPushButton {
    background: {card}; border: 1px solid {border}; border-radius: 8px;
    color: {text}; padding: 8px 14px; min-height: 26px; font-weight: 600;
}
QPushButton:hover { background: #223543; border-color: #49606E; }
QPushButton:pressed { background: #1B2B38; }
QPushButton:disabled { color: #8294A2; background: {card}; border-color: {border}; }
QPushButton#navigationButton {
    background: transparent; border: 1px solid transparent; text-align: left;
    padding: 8px 10px; min-height: 26px; font-weight: 500;
}
QPushButton#navigationButton:checked { background: #203B43; color: {accent}; }
QPushButton#navigationButton:hover:!checked { background: #1C2B39; }
QPushButton#primaryAction, QPushButton#stabilizationToggle, QPushButton#saveSettings {
    background: {accent}; color: #0D2024; border-color: {accent};
}
QPushButton#primaryAction:hover, QPushButton#stabilizationToggle:hover, QPushButton#saveSettings:hover { background: #67D7C8; }
QPushButton#primaryAction:disabled, QPushButton#saveSettings:disabled {
    background: {card}; color: #8294A2; border-color: {border};
}
QPushButton#stabilizationToggle[runtimeState="recovery"], QPushButton#emergencyBypass, QPushButton#resetPersonalization {
    background: #2D222B; color: {danger}; border-color: #744650;
}
QPushButton#emergencyBypass:hover { background: #402B34; border-color: {danger}; }
QLineEdit, QComboBox, QListWidget {
    background: {background}; border: 1px solid {border}; border-radius: 7px;
    padding: 6px 9px; min-height: 26px; selection-background-color: #24685F;
}
QComboBox::drop-down { border: 0; width: 24px; }
QComboBox QAbstractItemView { background: {card}; selection-background-color: #24685F; }
QCheckBox { spacing: 12px; min-height: 38px; }
QCheckBox::indicator { width: 22px; height: 22px; }
QCheckBox::indicator:unchecked { background: {background}; border: 1px solid {secondary}; border-radius: 5px; }
QCheckBox::indicator:checked { background: {accent}; border: 1px solid {accent}; border-radius: 5px; }
QSlider { min-height: 38px; }
QSlider::groove:horizontal { background: #344654; height: 6px; border-radius: 3px; }
QSlider::sub-page:horizontal { background: {accent}; border-radius: 3px; }
QSlider::handle:horizontal { background: #D5FFF7; border: 2px solid {accent}; width: 22px; margin: -9px 0; border-radius: 12px; }
QProgressBar { background: {background}; border: 1px solid {border}; border-radius: 7px; min-height: 16px; text-align: center; }
QProgressBar::chunk { background: {accent}; border-radius: 6px; }
QScrollArea { background: transparent; border: 0; }
QWidget#qt_scrollarea_viewport, QWidget#pageContent, QWidget#settingsSections { background: {background}; }
QScrollBar:vertical { background: transparent; width: 12px; margin: 2px; }
QScrollBar::handle:vertical { background: #415665; min-height: 28px; border-radius: 5px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
QToolTip { background: {card}; color: {text}; border: 1px solid {border}; padding: 6px; }
QPushButton:focus, QLineEdit:focus, QComboBox:focus, QListWidget:focus, QCheckBox:focus, QSlider:focus {
    border: 2px solid {accent};
}
QLabel#statusDot[indicatorState="ready"] { color: {accent}; }
QLabel#statusDot[indicatorState="fallback"] { color: #F2C36D; }
QLabel#statusDot[indicatorState="error"] { color: {danger}; }
QLabel#statusDot[indicatorState="off"], QLabel#statusDot[indicatorState="unavailable"] { color: {secondary}; }
QLabel#settingsFieldLabel, QLabel#profileName { font-weight: 600; }
QLabel#keyCap { background: {card}; border: 1px solid {border}; border-radius: 5px; padding: 4px 8px; font-weight: 600; }
QGroupBox { border: 1px solid {border}; border-radius: 10px; margin-top: 12px; padding: 12px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 4px; color: {secondary}; }
""".replace("{", "{{").replace("}", "}}")

# Expand tokens while retaining Qt's stylesheet braces.
for _name, _value in TOKENS.items():
    _STYLESHEET = _STYLESHEET.replace("{{" + _name + "}}", _value)
_STYLESHEET = _STYLESHEET.replace("{{", "{").replace("}}", "}")


def apply_application_theme(application):
    application.setFont(QFont("Segoe UI", 11))
    application.setStyleSheet(_STYLESHEET)
