# Desktop development (V379 Phase 2)

From the repository root, after setup:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-desktop.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_desktop.ps1
```

Dashboard displays synthetic demo results. Game displays local prerequisite checks, not live connectivity. Logs retains backend output. Stop task terminates the current offline subprocess. AI Engine, Audio, Performance and Settings are previews only. No external AI calls, live capture, audio playback or installer are implemented. Review Qt/PySide6 distribution obligations before bundling.

Test on Windows: run demo, verify 1:0 and mock commentary, check environment, inspect Logs, repeat both tasks, close the window. No game or API key is required.
