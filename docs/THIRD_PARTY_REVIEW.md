# Third-party review checklist (not a completed legal audit)

AIFC source that contributors have rights to license is GPL-3.0-or-later. Preserve third-party notices. Review exact installed versions and transitive dependencies before redistribution.

Core: Python (PSF), Lua (MIT), FastAPI (MIT), SQLite (public domain), pytest (MIT). Uvicorn, Pydantic and python-dotenv also require version-specific review. Optional Google Gemini SDK and hosted API have separate software license and service terms. No API keys, generated reaction caches or game data in public releases by default.

Desktop development now uses PySide6 (module-specific LGPL/GPL/commercial terms); review the exact installed Qt modules, bindings and transitive packages before distribution. Planned: local AI runtimes (runtime and model licenses separate), PyInstaller (GPL with bootloader exception). Review bundled binaries and model/TTS licenses separately. Sider and game assets are not licensed by AIFC's GPL.

Official references: https://docs.python.org/3/license.html ; https://www.lua.org/license.html ; https://www.sqlite.org/copyright.html ; https://doc.qt.io/qtforpython-6/commercial/index.html ; https://ai.google.dev/gemini-api/terms ; https://github.com/ollama/ollama ; https://pyinstaller.org/en/stable/license.html .

The desktop Python package inventory was recorded on December 10, 2026 (see [Third-Party Notices](../THIRD_PARTY_NOTICES.md)). The reported Qt package license alternatives include GPL-3.0-only; this is compatible in principle with AIFC source licensed GPL-3.0-or-later when distributed under GPLv3-compatible terms. Verify actual module licenses, corresponding source obligations, license texts, notices, and bundled third-party components (including PDF and WebEngine if shipped). The redistribution review remains pending. No completed legal audit or packaging approval is implied.
