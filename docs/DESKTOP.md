# Desktop development (V379 phase 1)
From the repository root, after running setup.ps1:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-desktop.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_desktop.ps1
```

Run offline demo and Check environment execute the existing backend commands in a separate process. Stop task terminates that process. No AI requests, live capture, model selection or audio playback are implemented here. AIFC Native is disabled; Custom AI is a preview. No installer is included. PySide6/Qt license notices and distribution obligations must be reviewed before bundling.
