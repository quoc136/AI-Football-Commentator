# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
"""Desktop foundation: offline diagnostics, no automatic AI or game connection."""
import sys
from pathlib import Path
from PySide6.QtCore import QProcess
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QPlainTextEdit, QComboBox, QGroupBox)

ROOT = Path(__file__).resolve().parents[1]

class Window(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('AIFC Desktop — V379 Alpha')
        self.resize(760, 540)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel('<h1>AI Football Commentator</h1>'))
        layout.addWidget(QLabel('Development dashboard • Offline tools'))
        group = QGroupBox('AI configuration (preview only)')
        settings = QVBoxLayout(group)
        self.mode = QComboBox()
        self.mode.addItems(['Custom AI', 'AIFC Native — coming soon'])
        self.mode.model().item(1).setEnabled(False)
        settings.addWidget(self.mode)
        settings.addWidget(QLabel('Provider: disabled • No external requests'))
        layout.addWidget(group)
        self.status = QLabel('Idle — live game connection not implemented')
        layout.addWidget(self.status)
        row = QHBoxLayout()
        self.demo = QPushButton('Run offline demo')
        self.check = QPushButton('Check environment')
        self.stop = QPushButton('Stop task')
        self.stop.setEnabled(False)
        for button in (self.demo, self.check, self.stop): row.addWidget(button)
        layout.addLayout(row)
        self.log = QPlainTextEdit(); self.log.setReadOnly(True)
        self.log.document().setMaximumBlockCount(2000)
        layout.addWidget(self.log)
        self.process = QProcess(self)
        self.process.setWorkingDirectory(str(ROOT / 'backend'))
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_output)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.failed)
        self.demo.clicked.connect(lambda: self.start('app.demo'))
        self.check.clicked.connect(lambda: self.start('app.environment_check'))
        self.stop.clicked.connect(self.process.kill)
    def busy(self, active):
        self.demo.setEnabled(not active); self.check.setEnabled(not active)
        self.stop.setEnabled(active)
    def start(self, module):
        if self.process.state() != QProcess.ProcessState.NotRunning: return
        self.log.clear(); self.status.setText('Running ' + module); self.busy(True)
        self.process.start(sys.executable, ['-X', 'utf8', '-u', '-m', module])
    def read_output(self):
        self.log.appendPlainText(bytes(self.process.readAllStandardOutput()).decode('utf-8', errors='replace').rstrip())
    def finished(self, code, status):
        self.read_output(); self.busy(False)
        self.status.setText(f'Task finished — exit code {code} ({status.name})')
    def failed(self, error):
        self.log.appendPlainText(self.process.errorString())
        if self.process.state() == QProcess.ProcessState.NotRunning: self.busy(False)
        self.status.setText('Process error')
    def closeEvent(self, event):
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill(); self.process.waitForFinished(2000)
        super().closeEvent(event)

def main():
    app = QApplication(sys.argv)
    window = Window(); window.show()
    return app.exec()

if __name__ == '__main__':
    sys.exit(main())
