AIFC — AI Football Commentator

Windows Beta - User Guide

AIFC provides live AI-generated football commentary using a compatible external native-audio AI provider. This beta requires a compatible game build and Sider integration. Python and Ollama are not required for the packaged application.

1. Install AIFC

1. Close the game and Sider.
2. Download the AIFC application archive and the separate AIFC Sider Integration archive.
3. Extract the complete AIFC folder into the Sider folder containing sider.exe and sider.ini. Do not move the EXE alone. Choose a location where your Windows account has write permission.
4. Verify the following layout:

Sider folder/
  sider.exe
  sider.ini
  modules/
    aifc_native_capture.lua
  AIFC/
    AIFC.exe
    README.txt
    _internal/
    runtime/
    backend/data/
    pesdb/decoded/

2. Install Sider integration

Copy aifc_native_capture.lua into the existing Sider modules folder. Back up sider.ini, then add the following line to its Lua module list:

lua.module = "aifc_native_capture.lua"

Disable older AIFC capture modules; do not run two AIFC native hooks together. Keep your other mods. The integration derives its runtime path from Sider's directory. Sider may be installed inside or outside the game directory. AIFC must be beside sider.exe, not inside modules. It requires AIFC/runtime to exist and be writable before Sider starts. The native hook is build-specific; compatibility with other game versions is not guaranteed.

3. Prepare game data

Open AIFC.exe and select Game. Use Import decoded database to import Coach.raw, Player.raw, Team.raw, PlayerAssignment.raw, Tactics.raw and TacticsFormation.raw from your own compatible game data. Use Import player profiles to select the matching player_profiles.json. Automatic extraction and profile generation are not included in this beta. If you do not already have these files, obtain or generate them from your own game before continuing. Do not distribute game data without permission.

The default runtime directory is beside AIFC.exe. If an older saved configuration points elsewhere, use Choose runtime directory and select the AIFC/runtime folder beside AIFC.exe. Run Check environment while commentary is stopped. Missing database files should be zero and player profiles should be present. This check alone does not verify live capture.

4. Configure AI Engine

Select a supported provider, enter your own API key, a valid native-audio model and a supported voice. Select Vietnamese or English. Leave Custom Prompt empty to use the default. Click Test Connection, confirm the request and then Save Settings. API requests may incur charges. The API key is session-only; enter it again after restarting AIFC. Never share it in logs or screenshots.

5. Configure Audio and play

Select an output device, adjust volume and disable mute. Cached reactions may be prepared automatically while idle; keep compatible caches to avoid unnecessary API requests. Start the game with Sider, then click Start Commentary on Dashboard before starting a new match. Check that runtime activity appears. Click Stop Commentary to stop the live runner. Close AIFC and the game when finished.

6. Application pages

Dashboard: Match status and statistics, start/stop commentary
Game: Runtime selection, database import, environment check and offline tools
AI Engine: Provider, model, voice, language and custom prompt
Audio: Output device, volume, mute and cache controls
Performance: Available CPU, RAM, AI latency and audio metrics
Settings: Application preferences
Logs: Search, filter and export diagnostic logs
About: Application information

Prompt and language changes apply to subsequent requests; existing speech may finish first. FPS and GPU metrics may be unavailable. Offline tools are disabled while live commentary is running.

7. Troubleshooting

- No capture: verify the module is enabled, only one AIFC capture module is loaded, and the runtime directory is writable. Inspect sider.log for the AIFC runtime path or hook guard errors.
- No audio: test the AI connection, check the output device, volume and mute, and inspect Logs.
- Missing database: import matching local data and run Check environment again.
- Incorrect score or player name: stop after the match and preserve runtime files and application logs before starting another match. Score accuracy remains under investigation in this beta.
- Do not delete _internal, database files or player profiles. Do not share credentials.

Project: https://github.com/quoc136/AI-Football-Commentator

See LICENSE and THIRD_PARTY_NOTICES.md for licensing information. Sider and game data are separate from the AIFC application.
