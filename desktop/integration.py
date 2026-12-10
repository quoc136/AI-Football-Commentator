# SPDX-License-Identifier: GPL-3.0-or-later
import json, time, os, logging, re
from logging.handlers import RotatingFileHandler
from pathlib import Path
from PySide6.QtCore import QSettings, QTimer
from PySide6.QtWidgets import QLabel, QPushButton, QSlider, QComboBox, QLineEdit, QFileDialog, QMessageBox, QCheckBox
from PySide6.QtCore import Qt
from .live_worker import LiveWorker
from app.fast_reaction import LINES

class Integration:
    def __init__(self, window, audio, performance, settings, logs):
        self.w=window; self.worker=None; self.prefs=QSettings('AIFC','Desktop')
        self.entries=[]; self.telemetry={}; self.log_path=Path(os.environ.get('LOCALAPPDATA') or Path.home()/'.config')/'AIFC'/'logs'/'desktop.log'; self.log_path.parent.mkdir(parents=True,exist_ok=True)
        self.logger=logging.getLogger('aifc.desktop'); self.logger.setLevel(logging.INFO); self.logger.propagate=False
        if not self.logger.handlers:
            handler=RotatingFileHandler(self.log_path,maxBytes=1024*1024,backupCount=3,encoding='utf-8'); handler.setFormatter(logging.Formatter('%(asctime)s %(message)s')); self.logger.addHandler(handler)
        self.entries=[]; self.last_cpu=time.process_time(); self.last_wall=time.monotonic()
        self.device=QComboBox(); self.device.addItem('System default',None); audio.addWidget(self.device)
        refresh=QPushButton('Refresh output devices'); audio.addWidget(refresh); refresh.clicked.connect(self.devices)
        self.volume=QSlider(Qt.Orientation.Horizontal); self.volume.setRange(0,100); self.volume.setValue(int(self.prefs.value('volume',80))); audio.addWidget(QLabel('Commentary volume')); audio.addWidget(self.volume)
        self.mute=QCheckBox('Mute commentary'); self.mute.setChecked(self.prefs.value('mute',False,type=bool)); audio.addWidget(self.mute)
        self.volume.valueChanged.connect(self.gain); self.mute.toggled.connect(self.gain)
        self.playback=QLabel('Idle'); audio.addWidget(self.playback)
        for name,fn in [('Start commentary',lambda:self.start(False)),('Prepare missing cache',lambda:self.start(True)),('Stop commentary / cache',self.stop)]:
            b=QPushButton(name); audio.addWidget(b); b.clicked.connect(fn)
        audio.addStretch()
        self.metrics=QLabel('Waiting for measurements'); performance.addWidget(self.metrics); performance.addStretch()
        self.timer=QTimer(window); self.timer.setInterval(2000); self.timer.timeout.connect(self.measure); self.timer.start()
        reset=QPushButton('Reset audio preferences'); settings.addWidget(reset); reset.clicked.connect(self.reset);  settings.addStretch()
        self.level=QComboBox(); self.level.addItems(['All','INFO','WARNING','ERROR']); logs.addWidget(self.level); self.level.currentTextChanged.connect(self.render)
        self.filter=QLineEdit(); self.filter.setPlaceholderText('Filter logs'); logs.addWidget(self.filter); self.filter.textChanged.connect(self.render)
        export=QPushButton('Export visible logs'); logs.addWidget(export); export.clicked.connect(self.export)
        window.ai_page.apply.clicked.connect(self.apply)
        self.devices()
        idx=self.device.findText(self.prefs.value("device","System default")); self.device.setCurrentIndex(max(0,idx))
        self.device.currentTextChanged.connect(lambda name:self.prefs.setValue("device",name))
    def devices(self):
        if self.worker: return
        self.device.clear(); self.device.addItem('System default',None)
        try:
            import sounddevice as sd
            for i,d in enumerate(sd.query_devices()):
                if d['max_output_channels']>0:self.device.addItem(d['name'],i)
        except Exception: self.log('WARNING: Audio device enumeration unavailable')
    def gain(self,*_):
        self.prefs.setValue('volume',self.volume.value()); self.prefs.setValue("mute",self.mute.isChecked())
        if self.worker:self.worker.volume=0 if self.mute.isChecked() else self.volume.value()/100
    def reset(self):
        self.volume.setValue(80); self.mute.setChecked(False); self.device.setCurrentIndex(0)
    def apply(self):
        if self.worker and not self.worker.cache_only:
            a=self.w.ai_page; self.worker.settings=(a.language.currentData(),a.prompt.toPlainText())
    def start(self,cache):
        if self.worker or self.w.ai_page.worker or self.w.process.state().value != 0: return
        a=self.w.ai_page; values={k:e.text().strip() for k,e in a.fields.items()}
        if a.active_provider!='gemini' or not values.get('api_key') or not values.get('model'):
            self.log('WARNING: Configure AI Engine first'); QMessageBox.warning(self.w,'AI Engine','Configure provider, API key and model first.'); return
        if QMessageBox.question(self.w,'External AI','Send commentary or cache requests to the configured provider? Charges may apply.')!=QMessageBox.StandardButton.Yes:return
        self.telemetry.clear()
        self.worker=LiveWorker(self.w.monitor.directory,values,a.language.currentData(),a.prompt.toPlainText(),0 if self.mute.isChecked() else self.volume.value()/100,self.device.currentData(),cache)
        self.worker.message.connect(self.log); self.worker.snapshot.connect(self.snapshot); self.worker.finished.connect(self.finished)
        self.w.ai_status.setText('AI: cache preparation' if cache else 'AI: live runner started'); self.playback.setText('Preparing cache' if cache else 'Waiting for match'); self.worker.start()
        self.device.setEnabled(False); a.provider.setEnabled(False); a.test.setEnabled(False)
        for field in a.fields.values(): field.setEnabled(False)
        if not cache and not self.w.timer.isActive(): self.w.toggle_monitor()
    def stop(self):
        if self.worker:self.worker.stop(); self.playback.setText('Stopping…')
    def finished(self):
        self.worker.deleteLater(); self.worker=None; self.device.setEnabled(True); self.w.ai_page.provider.setEnabled(True); self.w.ai_page.test.setEnabled(True)
        for field in self.w.ai_page.fields.values(): field.setEnabled(True)
        self.playback.setText('Idle'); self.w.ai_status.setText('AI: stopped')
    def snapshot(self,data):
        self.playback.setText(f"{data['status']} | Active turn: {data['playing']} | Buffer: {data['buffer_bytes']} bytes")
        self.telemetry.update({k:v for k,v in data.items() if v is not None})
        self.w.commentary.setText(self.playback.text())
        stats=data.get('statistics') or {}; h=stats.get('home',{}); a=stats.get('away',{})
        self.w.stats.setText(f"Shots: {h.get('shots','—')} : {a.get('shots','—')} | Passes: {h.get('passes','—')} : {a.get('passes','—')}")
        meta=data.get('metadata') or {}
        if meta:
            self.w.match_title.setText('LIVE • '+ ' vs '.join(str(meta.get(k,{}).get('name') or meta.get(k,{}).get('id') or '—') for k in ('home','away')))
    def measure(self):
        now=time.monotonic(); cpu=time.process_time(); usage=100*(cpu-self.last_cpu)/max(.001,now-self.last_wall); self.last_cpu=cpu; self.last_wall=now
        ram='Unavailable'
        try:
            import psutil
            ram=f'{psutil.Process().memory_info().rss/1048576:.1f} MB'
        except (ImportError,OSError):
            if os.name=='nt':
                try:
                    import ctypes
                    from ctypes import wintypes
                    class Counters(ctypes.Structure):
                        _fields_=[('cb',wintypes.DWORD),('PageFaultCount',wintypes.DWORD)]+[(n,ctypes.c_size_t) for n in ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage','QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
                    c=Counters(); c.cb=ctypes.sizeof(c)
                    kernel=ctypes.windll.kernel32; kernel.GetCurrentProcess.restype=wintypes.HANDLE
                    from ctypes import wintypes

                    kernel.GetCurrentProcess.argtypes = []
                    kernel.GetCurrentProcess.restype = wintypes.HANDLE

                    get_memory_info = ctypes.windll.psapi.GetProcessMemoryInfo
                    get_memory_info.argtypes = [
                        wintypes.HANDLE,
                        ctypes.c_void_p,
                        wintypes.DWORD,
                    ]
                    get_memory_info.restype = wintypes.BOOL

                    if get_memory_info(
                        kernel.GetCurrentProcess(),
                        ctypes.byref(c),
                        c.cb,
                    ):
                        ram = f"{c.WorkingSetSize / 1048576:.1f} MB"
                except (OSError,AttributeError): pass
        self.metrics.setText(f'AIFC CPU (one-core scale): {usage:.1f}%\nRAM: {ram}\nAI first PCM: {self.telemetry.get("first_pcm_ms", "—")} ms\nCache hits: {self.telemetry.get("cache_hits", "—")} | Ready reactions: {self.telemetry.get("cache_ready", "—")} / {len(LINES)}\nGame FPS / GPU: unavailable (no verified measurement source)')
    def log(self,text):
        for field in self.w.ai_page.fields.values():
            if field is self.w.ai_page.fields.get('api_key') and field.text():text=text.replace(field.text(),'[REDACTED]')
        if self.worker and self.worker.values.get('api_key'):text=text.replace(self.worker.values['api_key'],'[REDACTED]')
        text=re.sub(r'(?i)(api[_ -]?key|authorization|bearer)([\s:=]+)[^\s,;]+',r'\1\2[REDACTED]',text)
        if not text.startswith(('INFO','WARNING','ERROR')): text=('ERROR: ' if 'ERROR' in text else 'INFO: ')+text
        self.logger.info(text)
        self.entries.extend(text.splitlines()); self.entries=self.entries[-2000:]; self.render()
    def render(self,*_):
        term=self.filter.text().lower(); self.w.log.setPlainText('\n'.join(x for x in self.entries if term in x.lower() and (self.level.currentText()=="All" or x.startswith(self.level.currentText()))))
    def export(self):
        path,_=QFileDialog.getSaveFileName(self.w,'Export logs','aifc.log','Log (*.log)')
        if path:
            try:Path(path).write_text(self.w.log.toPlainText(),encoding='utf-8')
            except OSError:self.log('ERROR: Export failed')
