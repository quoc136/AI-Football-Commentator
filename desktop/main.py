# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
"""Desktop dashboard; offline tasks only, no automatic external requests."""
import json
import sys
from pathlib import Path
from PySide6.QtCore import QProcess, Qt
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QPlainTextEdit, QStackedWidget, QListWidget, QFrame)

ROOT = Path(__file__).resolve().parents[1]
STYLE = '''
QWidget { background: #11151c; color: #e5e7eb; font-size: 14px; }
QFrame#card { background: #1d2530; border: 1px solid #303b48; border-radius: 10px; }
QFrame#card QLabel { background: transparent; }
QLabel#heading { font-size: 26px; font-weight: bold; }
QLabel#score { font-size: 38px; font-weight: bold; color: #86efac; }
QLabel#muted { color: #a6b1c1; }
QPushButton { background: #263343; border: 1px solid #39495b; border-radius: 7px; padding: 10px; }
QPushButton:hover { background: #35465b; }
QPushButton:disabled { color: #778393; background: #1c242e; }
QListWidget { background: #171e27; border: none; outline: none; }
QListWidget::item { padding: 12px; border-radius: 6px; }
QListWidget::item:selected { background: #234438; color: #86efac; }
QPlainTextEdit { background: #0c1118; border: 1px solid #303b48; font-family: Consolas; }
'''

def label(text, name=''):
    w = QLabel(text); w.setTextFormat(Qt.TextFormat.PlainText)
    w.setWordWrap(True); w.setObjectName(name); return w

def card(layout):
    frame = QFrame(); frame.setObjectName('card'); inner = QVBoxLayout(frame)
    inner.setContentsMargins(16, 14, 16, 14); layout.addWidget(frame); return inner

class Window(QWidget):
    def __init__(self):
        super().__init__(); self.setWindowTitle('AIFC Desktop — V379 Phase 2'); self.resize(1000, 680)
        self.setMinimumSize(760, 540); self.setStyleSheet(STYLE)
        root = QVBoxLayout(self); root.setContentsMargins(18,18,18,12)
        root.addWidget(label('AIFC  /  Football Commentator', 'heading'))
        body = QHBoxLayout(); root.addLayout(body, 1)
        self.nav = QListWidget(); self.nav.setFixedWidth(170); body.addWidget(self.nav)
        self.pages = QStackedWidget(); body.addWidget(self.pages, 1)
        self.status = label('Ready • Offline development', 'muted'); root.addWidget(self.status)
        dash = self.page('Dashboard', 'Offline development dashboard — no live game connection')
        self.game_status = label('Game: not connected'); self.ai_status = label('AI: disabled • Custom AI preview')
        top = card(dash); top.addWidget(self.game_status); top.addWidget(self.ai_status)
        match = card(dash); self.match_title = label('Waiting for offline demo', 'muted'); match.addWidget(self.match_title)
        self.score = label('— : —', 'score'); self.score.setAlignment(Qt.AlignmentFlag.AlignCenter); match.addWidget(self.score)
        self.clock = label('No match data', 'muted'); self.clock.setAlignment(Qt.AlignmentFlag.AlignCenter); match.addWidget(self.clock)
        self.stats = label('Shots: —   |   Passes: —'); match.addWidget(self.stats)
        self.commentary = label('No commentary yet'); match.addWidget(self.commentary)
        row = QHBoxLayout(); dash.addLayout(row)
        self.demo = QPushButton('Run offline demo'); self.check = QPushButton('Check environment'); self.stop = QPushButton('Stop task')
        for b in (self.demo,self.check,self.stop): row.addWidget(b)
        dash.addStretch()
        game = self.page('Game', 'Local prerequisites — not a live connection test')
        self.environment = label('Run Check environment to inspect local files.'); card(game).addWidget(self.environment); game.addStretch()
        ai = self.page('AI Engine', 'Provider selection will be implemented in a later phase.')
        c = card(ai); c.addWidget(label('AIFC Native — coming soon')); c.addWidget(label('Custom AI — disabled; no external requests')); ai.addStretch()
        for title, desc in [('Audio','Voice, language and playback settings are not implemented.'),('Performance','No CPU/GPU monitoring or FPS measurement is implemented.'),('Settings','Configuration editing is planned.')]:
            p = self.page(title, desc); p.addStretch()
        logs = self.page('Logs','Backend process output'); self.log = QPlainTextEdit(); self.log.setReadOnly(True); self.log.document().setMaximumBlockCount(2000); logs.addWidget(self.log,1)
        about = self.page('About','AI Football Commentator • V379 Phase 2'); c = card(about); c.addWidget(label('Created by Quốc Nguyễn\nGPL-3.0-or-later\nIndependent open-source project\nVoluntary donations are optional.')); link = QLabel('<a style="color:#86efac" href="https://github.com/quoc136/AI-Football-Commentator">GitHub repository</a>'); link.setOpenExternalLinks(True); c.addWidget(link); about.addStretch()
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex); self.nav.setCurrentRow(0)
        self.process = QProcess(self); self.process.setWorkingDirectory(str(ROOT/'backend'))
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self.read_output); self.process.readyReadStandardError.connect(self.read_error)
        self.process.finished.connect(self.finished); self.process.errorOccurred.connect(self.failed)
        self.demo.clicked.connect(lambda: self.start('app.demo')); self.check.clicked.connect(lambda: self.start('app.environment_check')); self.stop.clicked.connect(self.process.kill)
        self.output = bytearray(); self.module = ''; self.busy(False)
    def page(self, title, description):
        self.nav.addItem(title); w = QWidget(); layout = QVBoxLayout(w); layout.addWidget(label(title,'heading')); layout.addWidget(label(description,'muted')); self.pages.addWidget(w); return layout
    def busy(self, active):
        self.demo.setEnabled(not active); self.check.setEnabled(not active); self.stop.setEnabled(active)
    def start(self, module):
        if self.process.state() != QProcess.ProcessState.NotRunning: return
        self.module = module; self.output.clear(); self.log.clear(); self.status.setText('Running '+module); self.busy(True)
        self.process.start(sys.executable,['-X','utf8','-u','-m',module])
    def read_output(self):
        data = bytes(self.process.readAllStandardOutput()); self.output.extend(data); self.log.appendPlainText(data.decode('utf8',errors='replace').rstrip()) if data else None
    def read_error(self):
        data = bytes(self.process.readAllStandardError()); self.log.appendPlainText(data.decode('utf8',errors='replace').rstrip()) if data else None
    def finished(self, code, status):
        self.read_output(); self.read_error(); self.busy(False)
        if code != 0 or status != QProcess.ExitStatus.NormalExit:
            self.status.setText(f'Task stopped or failed (exit {code}) — see Logs'); return
        try:
            data,_ = json.JSONDecoder().raw_decode(self.output.decode('utf8').lstrip())
            if self.module == 'app.demo': self.show_demo(data)
            else: self.show_environment(data)
            self.status.setText('Task completed • Offline only')
        except (ValueError, KeyError, TypeError) as exc:
            self.status.setText('Unable to display result — see Logs'); self.log.appendPlainText(str(exc))
    def show_demo(self, data):
        if data.get('synthetic') is not True: raise ValueError('Expected synthetic demo')
        ctx = data['context']; match = data['commentary_request']['current_match']; teams = match['teams']; score = ctx['score']; stats = ctx['team_statistics']
        self.match_title.setText(f"OFFLINE DEMO • {teams['home']} vs {teams['away']}")
        self.score.setText(f"{score['team_0']} : {score['team_1']}")
        self.clock.setText(f"{match['current_score_and_clock']['minute']}' • {ctx['phase'].replace('_',' ').title()} • Synthetic")
        h,a = stats.get('0',{}),stats.get('1',{}); self.stats.setText(f"Shots: {h.get('shots',0)} : {a.get('shots',0)}   |   Passes: {h.get('passes',0)} : {a.get('passes',0)}")
        self.commentary.setText('Mock commentary: '+data['mock_commentary']+' (no audio)')
    def show_environment(self, data):
        missing = data['missing_database_files']; profiles = data['player_profiles_present']; runtime = data['runtime_directory_present']
        self.environment.setText(f"Missing database files: {len(missing)}\nPlayer profiles: {'present' if profiles else 'missing'}\nRuntime directory: {'present' if runtime else 'missing'}\nLive capture: not verified\n"+'\n'.join(missing))
        self.game_status.setText('Game: not connected • Local prerequisites checked'); self.nav.setCurrentRow(1)
    def failed(self, error):
        self.log.appendPlainText(self.process.errorString()); self.status.setText('Process error — see Logs')
        if self.process.state() == QProcess.ProcessState.NotRunning: self.busy(False)
    def closeEvent(self,event):
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill(); self.process.waitForFinished(2000)
        super().closeEvent(event)

def main():
    app = QApplication(sys.argv); window = Window(); window.show(); return app.exec()

if __name__ == '__main__': sys.exit(main())
