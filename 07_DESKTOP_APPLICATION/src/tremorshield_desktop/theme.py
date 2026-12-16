"""Shared accessible dark theme for the TREMORSHIELD desktop UI."""

from __future__ import annotations

from PySide6.QtGui import QFont


_STYLESHEET = """
QWidget {
    background: #0b1320;
    color: #e8eef6;
    font-family: "Segoe UI";
    font-size: 10pt;
}
QMainWindow, QTabWidget::pane { background: #0b1320; border: 0; }
QTabBar::tab {
    background: transparent;
    color: #a9b8ca;
    padding: 11px 16px;
    margin: 2px 3px;
    border-radius: 8px;
    font-weight: 600;
}
QTabBar::tab:selected { background: #153342; color: #61e8dc; }
QTabBar::tab:hover:!selected { background: #162436; color: #edf5fb; }
QLabel#brandTitle { color: #f5f8fc; font-size: 21pt; font-weight: 700; }
QLabel#brandSubtitle { color: #b8c6d6; font-size: 11pt; }
QLabel#calibrationTaskTitle { color: #f5f8fc; font-size: 17pt; font-weight: 650; }
QLabel#calibrationStatus, QLabel#calibrationResultsStatus { color: #d9e4ef; font-size: 11pt; }
QLabel#runtimeStatus { color: #61e8dc; font-size: 28pt; font-weight: 700; }
QLabel#runtimeStatus[runtimeState="off"] { color: #a9b8ca; }
QLabel#runtimeStatus[runtimeState="starting"] { color: #f2c36d; }
QLabel#runtimeStatus[runtimeState="bypass"] { color: #f2c36d; }
QLabel#runtimeStatus[runtimeState="error"] { color: #ff8288; }
QLabel#runtimeStatus[runtimeState="recovery"] { color: #ff8288; font-size: 19pt; }
QLabel#statusDetail, QLabel#automaticFilteringInfo, QLabel#mutedText {
    color: #b9c6d6;
}
QLabel#scopeBadge {
    background: #152c35;
    border: 1px solid #28505a;
    border-radius: 10px;
    color: #79d9d0;
    font-size: 8pt;
    font-weight: 700;
    padding: 6px 10px;
}
QFrame#stabilizationCard {
    background: #111d2c;
    border: 1px solid #34475b;
    border-radius: 14px;
}
QFrame#stabilizationCard[runtimeState="on"] { border: 1px solid #278d85; }
QFrame#stabilizationCard[runtimeState="bypass"] { border: 1px solid #9a7944; }
QFrame#stabilizationCard[runtimeState="error"], QFrame#stabilizationCard[runtimeState="recovery"] {
    border: 1px solid #a34b56;
}
QLabel#eyebrow { color: #94a6ba; font-size: 8pt; font-weight: 700; }
QLabel#profileName { color: #edf4fa; font-size: 11pt; font-weight: 600; }
QLabel#systemStatusValue { color: #d6e0eb; font-size: 9pt; font-weight: 600; }
QLabel#mlAvailabilitySummary, QLabel#modelLifecycleStatus { color: #b9c6d6; font-size: 9pt; font-weight: 600; }
QLabel#systemStatusLabel { color: #9fb0c2; font-size: 8.5pt; }
QLabel#statusDot[indicatorState="ready"] { color: #61e8dc; }
QLabel#statusDot[indicatorState="off"] { color: #8493a5; }
QLabel#statusDot[indicatorState="fallback"] { color: #f2c36d; }
QLabel#statusDot[indicatorState="error"] { color: #ff8288; }
QLabel#statusDot[indicatorState="unavailable"] { color: #8493a5; }
QFrame#overviewSeparator { color: #26384c; max-height: 1px; }
QLabel#settingsFieldLabel { color: #d6e0eb; font-weight: 600; }
QFrame#surfaceCard, QGroupBox {
    background: #111d2c;
    border: 1px solid #26384c;
    border-radius: 12px;
}
QGroupBox { margin-top: 12px; padding: 16px 14px 12px; font-weight: 600; }
QGroupBox::title { subcontrol-origin: margin; left: 14px; padding: 0 6px; color: #61e8dc; }
QPushButton {
    background: #1a2a3c;
    border: 1px solid #344a60;
    border-radius: 8px;
    color: #edf4fa;
    padding: 9px 14px;
    min-height: 20px;
    font-weight: 600;
}
QPushButton:hover { background: #253a50; border-color: #547088; }
QPushButton:pressed { background: #142235; }
QPushButton:disabled { color: #8190a2; background: #121c29; border-color: #263342; }
QPushButton#primaryAction, QPushButton#stabilizationToggle, QPushButton#startCalibration, QPushButton#saveSettings {
    background: #18a99f;
    border-color: #36c6ba;
    color: #061a20;
}
QPushButton#stabilizationToggle[runtimeState="recovery"] {
    background: #9a3d49;
    border-color: #d46773;
    color: #fff4f4;
}
QPushButton#stabilizationToggle[runtimeState="recovery"]:hover { background: #b44b58; }
QPushButton#secondaryAction, QPushButton#textAction {
    background: transparent;
    border-color: #344a60;
    color: #c4d1de;
}
QPushButton#emergencyBypass {
    background: transparent;
    border-color: #62404a;
    color: #e0afb5;
}
QPushButton#emergencyBypass:hover { background: #241d28; border-color: #95606a; }
QPushButton#primaryAction:hover, QPushButton#stabilizationToggle:hover, QPushButton#startCalibration:hover, QPushButton#saveSettings:hover {
    background: #37c8bc;
}
QPushButton#emergencyBypass, QPushButton#resetPersonalization {
    background: #38242d;
    border-color: #75424d;
    color: #ffdadd;
}
QPushButton#emergencyBypass {
    background: #1b202b;
    border-color: #62404a;
    color: #d7aab0;
}
QPushButton#emergencyBypass:hover { background: #28222d; border-color: #95606a; }
QLineEdit, QComboBox, QListWidget, QStackedWidget {
    background: #0e1927;
    border: 1px solid #2c4055;
    border-radius: 7px;
    padding: 7px 9px;
    selection-background-color: #176d73;
}
QComboBox::drop-down { border: 0; width: 24px; }
QComboBox QAbstractItemView { background: #101c2a; selection-background-color: #176d73; }
QCheckBox { spacing: 9px; }
QCheckBox::indicator { width: 17px; height: 17px; }
QCheckBox::indicator:unchecked { background: #0e1927; border: 1px solid #61758a; border-radius: 4px; }
QCheckBox::indicator:checked { background: #18a99f; border: 1px solid #61e8dc; border-radius: 4px; }
QSlider::groove:horizontal { background: #26384c; height: 6px; border-radius: 3px; }
QSlider::sub-page:horizontal { background: #18a99f; border-radius: 3px; }
QSlider::handle:horizontal {
    background: #dffaf6;
    border: 2px solid #18a99f;
    width: 16px;
    margin: -7px 0;
    border-radius: 9px;
}
QProgressBar {
    background: #172638;
    border: 1px solid #30465c;
    border-radius: 7px;
    min-height: 14px;
    text-align: center;
    color: #edf4fa;
}
QProgressBar::chunk { background: #18a99f; border-radius: 6px; }
QScrollArea { background: transparent; border: 0; }
QScrollBar:vertical { background: #101b29; width: 11px; margin: 2px; border-radius: 5px; }
QScrollBar::handle:vertical { background: #41566c; min-height: 24px; border-radius: 5px; }
QToolTip { background: #172638; color: #f5f8fc; border: 1px solid #597187; padding: 5px; }
QMessageBox { background: #111d2c; }
"""


def apply_application_theme(application) -> None:
    """Apply consistent typography, contrast, controls, and card surfaces."""
    application.setFont(QFont("Segoe UI", 10))
    application.setStyleSheet(_STYLESHEET)
