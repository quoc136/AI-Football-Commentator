# SPDX-License-Identifier: GPL-3.0-or-later
import asyncio
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QFormLayout, QComboBox,
    QLineEdit, QPlainTextEdit, QLabel, QPushButton, QHBoxLayout, QMessageBox)
from backend.app.providers.catalog import PROVIDERS, get_provider
from .ai_connection import probe
from .ai_settings import load, save, settings_path, DEFAULTS

class ConnectionWorker(QThread):
    result = Signal(bool, str)
    def __init__(self, args, parent=None):
        super().__init__(parent); self.args = args
    def run(self):
        try: result = asyncio.run(probe(*self.args))
        except Exception: result = False, 'Connection test failed.'
        finally: self.args = ()
        self.result.emit(*result)

class AIPage(QWidget):
    def __init__(self):
        super().__init__(); self.path = settings_path(); self.worker = None
        self.fields = {}; self.active_provider = 'none'; self.preferences = {}
        layout = QVBoxLayout(self); layout.addWidget(QLabel('External Native Audio'))
        form = QFormLayout(); layout.addLayout(form)
        self.provider = QComboBox(); self.provider.addItem('Not configured', 'none')
        for spec in PROVIDERS: self.provider.addItem(spec.label, spec.id)
        form.addRow('AI Provider', self.provider)
        self.dynamic = QFormLayout(); layout.addLayout(self.dynamic)
        self.language = QComboBox(); self.language.addItem('Vietnamese (Default)', 'vi'); self.language.addItem('English', 'en')
        form2 = QFormLayout(); layout.addLayout(form2); form2.addRow('Commentary Language', self.language)
        self.prompt = QPlainTextEdit(); self.prompt.setPlaceholderText('Leave empty to use the existing default AIFC prompt.')
        layout.addWidget(QLabel('Custom Commentary Prompt')); layout.addWidget(self.prompt, 1)
        self.status = QLabel('Live commentary is not connected yet.'); self.status.setWordWrap(True); layout.addWidget(self.status)
        row = QHBoxLayout(); layout.addLayout(row)
        reset = QPushButton('Reset Prompt'); self.apply = QPushButton('Save Settings'); self.test = QPushButton('Test Connection')
        for button in (reset, self.apply, self.test): row.addWidget(button)
        reset.clicked.connect(self.prompt.clear); self.apply.clicked.connect(self.persist); self.test.clicked.connect(self.test_connection)
        try: data = load(self.path)
        except (OSError, ValueError): data = DEFAULTS.copy(); self.status.setText('Could not read settings; defaults shown.')
        self.preferences = dict(data['provider_settings']); self.language.setCurrentIndex(self.language.findData(data['language']))
        self.prompt.setPlainText(data['custom_prompt']); self.provider.setCurrentIndex(max(0, self.provider.findData(data['provider'])))
        self.provider.currentIndexChanged.connect(self.render_fields); self.render_fields(); self.language.currentIndexChanged.connect(lambda _: self.status.setText('Settings changed — test again.'))
    def remember_fields(self):
        spec = get_provider(self.active_provider)
        if spec: self.preferences[spec.id] = {f.name:self.fields[f.name].text().strip() for f in spec.fields if not f.secret}
    def render_fields(self):
        self.remember_fields()
        while self.dynamic.rowCount(): self.dynamic.removeRow(0)
        self.fields = {}; self.active_provider = self.provider.currentData(); spec = get_provider(self.active_provider)
        if spec:
            for field in spec.fields:
                edit = QLineEdit(); self.fields[field.name] = edit
                if field.secret:
                    edit.setEchoMode(QLineEdit.EchoMode.Password); edit.setPlaceholderText('Session only — not saved')
                    wrapper = QWidget(); row = QHBoxLayout(wrapper); row.setContentsMargins(0,0,0,0); row.addWidget(edit)
                    reveal = QPushButton('Show / Hide'); row.addWidget(reveal)
                    reveal.clicked.connect(lambda checked=False, e=edit: e.setEchoMode(QLineEdit.EchoMode.Normal if e.echoMode()==QLineEdit.EchoMode.Password else QLineEdit.EchoMode.Password))
                    self.dynamic.addRow(field.label, wrapper)
                else:
                    edit.setText(self.preferences.get(spec.id, {}).get(field.name,'')); self.dynamic.addRow(field.label, edit)
                edit.textChanged.connect(lambda _: self.status.setText('Settings changed — test again.'))
        self.test.setEnabled(spec is not None); self.status.setText('Not tested — live commentary not connected.')
    def test_connection(self):
        if self.worker is not None: return
        spec = get_provider(self.active_provider)
        if not spec: return
        values = {k:e.text().strip() for k,e in self.fields.items()}
        if any(not values[f.name] for f in spec.fields if f.required): self.status.setText('Complete required provider fields.'); return
        if QMessageBox.question(self,'External service','Generate a short synthetic audio sample? Provider charges may apply. No match data will be sent.') != QMessageBox.StandardButton.Yes: return
        self.worker = ConnectionWorker((spec.id,values,self.language.currentData()),self)
        self.worker.result.connect(self.show_result); self.worker.finished.connect(self.connection_finished)
        for widget in (self.provider,self.language,self.test,self.apply,*self.fields.values()): widget.setEnabled(False)
        self.status.setText('Testing native audio...'); self.worker.start()
    def show_result(self, ok, message): self.status.setText(message)
    def connection_finished(self):
        self.worker.deleteLater(); self.worker = None
        for widget in (self.provider,self.language,self.test,self.apply,*self.fields.values()): widget.setEnabled(True)
    def persist(self):
        self.remember_fields()
        try:
            save(self.path,dict(provider=self.active_provider,provider_settings=self.preferences,language=self.language.currentData(),custom_prompt=self.prompt.toPlainText()))
            self.status.setText('Settings saved. Credentials are not saved.')
        except (OSError,ValueError): self.status.setText('Unable to save settings.')
