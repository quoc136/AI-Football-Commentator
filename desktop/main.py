# AI Football Commentator (AIFC)
# Copyright (c) 2026 Quốc Nguyễn
# SPDX-License-Identifier: GPL-3.0-or-later
"""Desktop dashboard; offline tasks only, no automatic external requests."""
import json
import sys
from pathlib import Path
from PySide6.QtCore import QProcess, Qt, QTimer
from PySide6.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QPlainTextEdit, QStackedWidget, QListWidget, QFrame, QFileDialog, QMessageBox)
from .runtime_monitor import RuntimeMonitor
from .ai_page import AIPage
from .integration import Integration

from app.release_paths import PROJECT_ROOT as ROOT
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
        super().__init__(); self.setWindowTitle('AIFC Desktop — V381 Beta'); self.resize(1000, 680)
        self.setMinimumSize(760, 540); self.setStyleSheet(STYLE)
        root = QVBoxLayout(self); root.setContentsMargins(18,18,18,12)
        root.addWidget(label('AIFC  /  Football Commentator', 'heading'))
        body = QHBoxLayout(); root.addLayout(body, 1)
        self.nav = QListWidget(); self.nav.setFixedWidth(170); body.addWidget(self.nav)
        self.pages = QStackedWidget(); body.addWidget(self.pages, 1)
        self.status = label('Ready • Configure AI and game', 'muted'); root.addWidget(self.status)
        dash = self.page('Dashboard', 'Live match and commentary controls')
        self.game_status = label('Game: not connected'); self.ai_status = label('AI: disabled • Custom AI preview')
        top = card(dash); top.addWidget(self.game_status); top.addWidget(self.ai_status)
        match = card(dash); self.match_title = label('Waiting for match', 'muted'); match.addWidget(self.match_title)
        self.score = label('— : —', 'score'); self.score.setAlignment(Qt.AlignmentFlag.AlignCenter); match.addWidget(self.score)
        self.clock = label('No match data', 'muted'); self.clock.setAlignment(Qt.AlignmentFlag.AlignCenter); match.addWidget(self.clock)
        self.stats = label('Shots: —   |   Passes: —'); match.addWidget(self.stats)
        self.commentary = label('No commentary yet'); match.addWidget(self.commentary)
        row = QHBoxLayout(); dash.addLayout(row)
        self.demo = QPushButton('Run offline demo'); self.check = QPushButton('Check environment'); self.stop = QPushButton('Stop task')
        self.start_commentary = QPushButton("Start Commentary"); self.stop_commentary = QPushButton("Stop Commentary")
        for b in (self.start_commentary,self.stop_commentary): row.addWidget(b)
        self.live = QPushButton("Monitor live runtime"); dash.addStretch()
        game = self.page('Game', 'Local prerequisites and runtime monitor')
        self.environment = label('Run Check environment to inspect local files.'); card(game).addWidget(self.environment); self.runtime_path = label(str(ROOT / "runtime")); game.addWidget(self.runtime_path); choose = QPushButton("Choose runtime directory"); game.addWidget(choose); 
        self.import_db = QPushButton("Import decoded database"); self.import_profiles = QPushButton("Import player profiles")
        for b in (self.import_db,self.import_profiles,self.check,self.live,self.demo,self.stop): game.addWidget(b)
        self.import_db.clicked.connect(self.import_database); self.import_profiles.clicked.connect(self.import_player_profiles)
        game.addStretch()
        ai = self.page('AI Engine', 'External AI configuration'); self.ai_page = AIPage(); ai.addWidget(self.ai_page, 1)
        audio = self.page('Audio','Playback and reaction cache')
        performance = self.page('Performance','Measured process resource usage')
        settings = self.page('Settings','Application preferences')
        logs = self.page('Logs','Backend process output'); self.log = QPlainTextEdit(); self.log.setReadOnly(True); self.log.document().setMaximumBlockCount(2000); logs.addWidget(self.log,1)
        about = self.page('About','AI Football Commentator • V381 Beta'); c = card(about); c.addWidget(label('Created by Quốc Nguyễn\nGPL-3.0-or-later\nIndependent open-source project\nVoluntary donations are optional.')); link = QLabel('<a style="color:#86efac" href="https://github.com/quoc136/AI-Football-Commentator">GitHub repository</a>'); link.setOpenExternalLinks(True); c.addWidget(link); about.addStretch()
        self.nav.currentRowChanged.connect(self.pages.setCurrentIndex); self.nav.setCurrentRow(0)
        self.process = QProcess(self); self.process.setWorkingDirectory(str(ROOT/'backend'))
        self.process.setProcessChannelMode(QProcess.ProcessChannelMode.SeparateChannels)
        self.process.readyReadStandardOutput.connect(self.read_output); self.process.readyReadStandardError.connect(self.read_error)
        self.process.finished.connect(self.finished); self.process.errorOccurred.connect(self.failed)
        self.demo.clicked.connect(lambda: self.start('app.demo')); self.check.clicked.connect(lambda: self.start('app.environment_check')); self.stop.clicked.connect(self.process.kill)
        self.output = bytearray(); self.module = ''; self.busy(False)
        self.monitor = RuntimeMonitor(ROOT / 'runtime'); self.last_snapshot = None
        self.timer = QTimer(self); self.timer.setInterval(1000); self.timer.timeout.connect(self.refresh_runtime)
        self.live.clicked.connect(self.toggle_monitor); choose.clicked.connect(self.choose_runtime)
        self.integration = Integration(self,audio,performance,settings,logs)
        saved=self.integration.prefs.value('runtime',str(ROOT/'runtime'))
        if Path(saved).is_dir(): self.monitor=RuntimeMonitor(saved); self.runtime_path.setText(saved)
        self.start_commentary.clicked.connect(lambda: self.integration.start(False)); self.stop_commentary.clicked.connect(self.integration.stop)
        self.controls = QTimer(self); self.controls.setInterval(250); self.controls.timeout.connect(self.update_controls); self.controls.start(); self.update_controls()
    def update_controls(self):
        worker = self.integration.worker
        task = self.process.state() != QProcess.ProcessState.NotRunning
        self.start_commentary.setEnabled(not worker and not task and not self.ai_page.worker)
        self.stop_commentary.setEnabled(bool(worker))
        for b in (self.demo,self.check,self.import_db,self.import_profiles): b.setEnabled(not worker and not task)
        self.live.setEnabled(not worker or not self.timer.isActive())
        self.stop.setEnabled(task)
    def import_database(self):
        from .database_import import import_database
        path = QFileDialog.getExistingDirectory(self, "Select decoded PESDB directory")
        if path:
            try: import_database(Path(path), ROOT / "pesdb/decoded"); self.environment.setText("Database imported. Run Check environment.")
            except Exception as exc: QMessageBox.warning(self,"Database import",str(exc))
    def import_player_profiles(self):
        from .database_import import import_profiles
        path, _ = QFileDialog.getOpenFileName(self,"Select player_profiles.json", "", "JSON (*.json)")
        if path:
            try: import_profiles(Path(path), ROOT / "backend/data/player_profiles.json"); self.environment.setText("Player profiles imported. Run Check environment.")
            except Exception as exc: QMessageBox.warning(self,"Profile import",str(exc))
    def choose_runtime(self):
        if self.integration.worker: return
        path = QFileDialog.getExistingDirectory(self, 'Select runtime directory', str(self.monitor.directory))
        if path:
            self.integration.prefs.setValue("runtime",path); self.monitor = RuntimeMonitor(path); self.runtime_path.setText(path); self.last_snapshot = None
            if self.timer.isActive(): self.refresh_runtime()
    def toggle_monitor(self):
        if self.timer.isActive():
            if self.integration.worker and not self.integration.worker.cache_only: return
            self.timer.stop(); self.live.setText('Monitor live runtime'); self.game_status.setText('Game: monitoring stopped')
        else:
            self.last_snapshot = None; self.timer.start(); self.live.setText('Stop runtime monitor'); self.refresh_runtime()
    def refresh_runtime(self):
        snap = self.monitor.poll()
        if snap == self.last_snapshot: return
        self.last_snapshot = snap
        self.game_status.setText('Runtime: '+snap['state'])
        stats = snap.get('stats', {})
        if not self.integration.worker: self.match_title.setText(f"RUNTIME • Team {snap.get('home_team','—')} vs Team {snap.get('away_team','—')}")
        self.score.setText(f"{stats.get('home_score','—')} : {stats.get('away_score','—')}")
        minute, second = stats.get('minute'), stats.get('second')
        clock = f'{minute}:{second:02d}' if isinstance(minute,int) and isinstance(second,int) else 'Clock unavailable'
        self.clock.setText(clock+' • '+snap['state']+(' • Reading history' if snap.get('catching_up') else ''))
        if self.integration.worker and not self.integration.worker.cache_only: return
        self.stats.setText(f"Penalties: {stats.get('pk_home_score','—')} : {stats.get('pk_away_score','—')}" if snap.get('shootout') else 'Shots / passes: not available from lifecycle')
        self.commentary.setText('Read-only monitor • No AI or audio')
    def page(self, title, description):
        self.nav.addItem(title); w = QWidget(); layout = QVBoxLayout(w); layout.addWidget(label(title,'heading')); layout.addWidget(label(description,'muted')); self.pages.addWidget(w); return layout
    def busy(self, active):
        self.demo.setEnabled(not active); self.check.setEnabled(not active); self.stop.setEnabled(active)
    def start(self, module):
        if self.integration.worker or self.process.state() != QProcess.ProcessState.NotRunning: return
        if module == 'app.demo' and self.timer.isActive(): self.toggle_monitor()
        self.module = module; self.output.clear(); self.log.clear(); self.status.setText('Running '+module); self.busy(True)
        self.process.start(sys.executable, ['--offline-task', module] if getattr(sys, 'frozen', False) else ['-X','utf8','-u','-m',module])
    def read_output(self):
        data = bytes(self.process.readAllStandardOutput()); self.output.extend(data); self.integration.log(data.decode('utf8',errors='replace').rstrip()) if data else None
    def read_error(self):
        data = bytes(self.process.readAllStandardError()); self.integration.log(data.decode('utf8',errors='replace').rstrip()) if data else None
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
            self.status.setText('Unable to display result — see Logs'); self.integration.log(type(exc).__name__)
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
        if not self.timer.isActive(): self.game_status.setText('Game: local prerequisites checked')
        self.nav.setCurrentRow(1)
    def failed(self, error):
        self.integration.log(self.process.errorString()); self.status.setText('Process error — see Logs')
        if self.process.state() == QProcess.ProcessState.NotRunning: self.busy(False)
    def closeEvent(self,event):
        if self.integration.worker is not None:
            self.integration.stop(); self.integration.worker.finished.connect(self.close); event.ignore(); return
        if self.ai_page.worker is not None:
            self.status.setText("Wait for the AI connection test to finish before closing."); event.ignore(); return
        if self.process.state() != QProcess.ProcessState.NotRunning:
            self.process.kill(); self.process.waitForFinished(2000)
        super().closeEvent(event)

def main():
    app = QApplication(sys.argv); window = Window(); window.show(); return app.exec()

if __name__ == '__main__': sys.exit(main())
