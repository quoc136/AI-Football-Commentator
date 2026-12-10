# Desktop development (V379 Phase 4.1)

From the repository root, after setup:

```powershell
.\backend\.venv\Scripts\python.exe -m pip install -r backend/requirements-desktop.txt
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_desktop.ps1
```

Dashboard displays synthetic demo results. Game displays local prerequisite checks, not live connectivity. Logs retains backend output. Stop task terminates the current offline subprocess. Audio, Performance and Settings are previews; AI Engine now has a configuration page (see Phase 4.1). Desktop does not start external AI calls, capture or audio playback; no installer is available. Review Qt/PySide6 distribution obligations before bundling.

Test on Windows: run demo, verify 1:0 and mock commentary, check environment, inspect Logs, repeat both tasks, close the window. No game or API key is required.

## Phase 3: runtime monitor

Select Monitor live runtime on Dashboard. Game page allows selecting the runtime directory (default: repository/runtime). Start the game with your existing authorized capture setup. The monitor reads match.json and incremental lifecycle.jsonl only, at one-second intervals. It does not start capture or AI. Old active metadata is marked stale after five seconds; ended captures are historical, not live. Team IDs are displayed until name resolution is implemented. Penalty scores remain separate from match scores. No shots, possession or player names are inferred from lifecycle. Large journals catch up in bounded chunks. Run offline demo stops monitoring. No runtime data is distributed.

## Phase 4.1: AI settings

Open AI Engine to configure provider, model, voice, commentary language and custom prompt. Save Settings persists configuration; Reset Prompt clears custom instructions. Vietnamese is the default; English is the other language. The interface remains English.

These settings are not yet connected to live AI. Local AI options visible in this development build are placeholders and are not supported. The next phase targets external AI only. Do not enter secrets into unverified configuration storage. Secure credential handling, connection tests, dynamic prompt updates and automatic cache switching remain pending.

Development tests (from repository root):

```powershell
.\backend\.venv\Scripts\python.exe -m pytest -q tests/test_ai_settings.py tests/test_runtime_monitor.py
```

## Phase 4.2: external connection test

Select an implemented external provider, enter a compatible model, optional voice and personal API key, then select Test Connection and confirm the external service notice. The optional provider dependencies must already be installed (see Installation Guide). The test opens and closes a provider session without sending match data or requesting audio. Provider charges or quotas may apply. Credentials remain in memory for the current desktop session and are not saved. Local AI is not selectable. Live commentary and persistent credential storage are not implemented in this step.

### Phase 4.2 revision: dynamic native-audio configuration

This supersedes the connection-only probe above. The explicit provider catalog in `backend/app/providers/catalog.py` defines supported providers and text/secret fields. Desktop renders these fields dynamically; only Gemini Live is registered. Other providers require a reviewed adapter and schema. No automatic plugin discovery. Existing settings migrate to per-provider preferences; secret fields are excluded from persistence. Switching providers clears entered credentials. Test Connection now requests a short synthetic audio response after consent, validates PCM chunks, and closes the session; charges may apply. It does not play audio or send match data. Live commentary remains pending. No dependency changes.

## V380 integration preview
Install optional native-audio dependencies with `python -m pip install -r backend/requirements-gemini.txt` in the existing virtual environment. Configure Gemini in AI Engine, choose the runtime directory in Game, then start commentary in Audio. Credentials remain session-only. Prepare missing cache explicitly; provider charges may apply. Stop before changing provider, model, voice or output device. Save Settings applies language and prompt at a turn boundary. CPU is measured on a one-core scale; RAM is available only if psutil is installed. FPS, GPU and latency are not measured. Windows GUI, live audio and game stability require validation. This is not a release candidate.

## V380 integration update

Run from the repository root with `python -m desktop.main`. The desktop uses the canonical `app` backend namespace. Install the existing optional native-audio requirements before starting commentary. Select the runtime directory produced by the existing capture module; local player profiles are required. Configure the provider and explicitly confirm external requests. Credentials remain session-only. Audio preferences and runtime path persist locally. Missing reaction clips are prepared while waiting for a match or after it ends, or manually using Prepare missing cache; existing compatible clips are retained. Live commentary takes precedence. Logs include runner diagnostics and offline subprocess output, with bounded rotating files under the local AIFC logs directory. CPU is measured on a one-core scale; RAM uses Windows working set or optional psutil. First PCM latency excludes cached reactions and is not event-to-speaker latency. FPS/GPU are unavailable until a verified source exists. No capture changes are included.

Validation: desktop non-GUI tests and backend import smoke test pass. Selected legacy backend tests have 16 failures also present in V379; Windows GUI, audio hardware, live provider and game performance require local validation. This update is not a release-ready build.
