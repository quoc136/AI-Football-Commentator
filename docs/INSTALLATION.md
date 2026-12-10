# Installation (V379 development)

Install Python 3.11+ and Git. Windows PowerShell, from the repository root:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Development
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_demo.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_tests.ps1
powershell -NoProfile -ExecutionPolicy Bypass -File .\check_environment.ps1
```

The process-scoped execution policy does not change machine settings. Review scripts before running. Setup uses a separate backend/.venv, downloads core packages from pip, optionally installs development packages, checks dependencies and runs the demo. It creates runtime and backend/data directories without populating game data. No Gemini SDK or AI model is installed. Dependency ranges are not a lockfile. Existing backend/venv is untouched. No activation required.

Linux manual equivalent: from backend, run `python3 -m venv .venv`, `.venv/bin/python -m pip install -r requirements-dev.txt`, `.venv/bin/python -m app.demo`. The demo is synthetic text only, no audio or network. The selected test script is not the full legacy suite. Some legacy tests need real data or external services.

External AI integrations remain optional. The experimental backend adapter has separate dependencies and example configuration; consult its documentation and service terms before enabling it. Never commit credentials. Local AI is not currently supported.

## Live game prerequisites (not supplied by this repository)

- A compatible legally obtained game and capture integration. The capture module is not yet distributed in this repository; cloning alone cannot enable live commentary.
- Local `pesdb/decoded/` at repository root for game metadata. The full API loader expects Coach.raw, Player.raw, Team.raw, PlayerAssignment.raw, Tactics.raw, TacticsFormation.raw; Stadium.raw is optional.
- Local `backend/data/player_profiles.json` with schema_version=1, player_count and players keyed by player ID. Live SingleMatch currently requires this file.
- Local `runtime/` populated by the compatible capture producer. An empty directory is not a capture. Do not publish captures or game data without authorization.
- An explicitly configured supported AI provider. V377 defaults to disabled; Gemini is experimental, Ollama is not yet implemented. Do not share credentials. Consult provider terms before enabling external services.

The project does not yet provide a verified lawful end-to-end data provisioning procedure or public live-game installer. Do not substitute demo identities into live matches. See ARCHITECTURE.md.

## Desktop development build

After development setup, run from the repository root:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-desktop.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_desktop.ps1
```

The desktop can run the offline demo, inspect prerequisites, monitor an existing runtime and save AI settings. It does not yet provide live AI audio or a public game installation workflow. No local AI runtime or model is required. See [DESKTOP.md](DESKTOP.md).
