# AI Football Commentator (AIFC)

**Real-time AI-powered football commentary.**

AIFC is an independent, open-source project designed to bring dynamic, context-aware football commentary to compatible football games.

Created and maintained by Quốc Nguyễn.

## Features

- Real-time football event processing.
- Player and team identification.
- Match statistics and contextual analysis.
- Dynamic commentary scheduling.
- Multilingual commentary support.
- Modular AI provider architecture.
- Performance-oriented design.
- Offline development environment.

## Project Status

AIFC is currently under active development.

The backend and offline development demo are available. Public live-game installation, desktop integration, and additional AI providers are still being developed.

## Quick Start

### Requirements

- Windows
- Python
- Git
- Internet connection for initial dependency installation

### Installation

Clone this repository and open PowerShell in the project directory.

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1 -Development
```

### Run the Offline Demo

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_demo.ps1
```

The offline demo uses synthetic match data. No football game, proprietary database, AI model, or API key is required.

### Run Tests

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\run_tests.ps1
```

### Check Environment

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\check_environment.ps1
```

## Technology Stack

### Core Technologies

- Python
- Lua
- FastAPI
- SQLite
- Pydantic
- Pytest

### AI Architecture

- Modular AI Provider Interface
- Configurable AI models
- Multilingual commentary
- Provider-independent match processing

Third-party AI integrations are optional, disabled by default, and subject to their respective terms.

### Planned Technologies

- PySide6
- Ollama
- Local Text-to-Speech
- PyInstaller

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Third-Party License Review](docs/THIRD_PARTY_REVIEW.md)
- [Contribution Guide](CONTRIBUTING.md)
- [Contributors](CONTRIBUTORS.md)
- [Changelog](CHANGELOG.md)

## Contributing

Community contributions are welcome.

AIFC aims to provide an extensible platform for football commentary, AI integration, and game event processing.

Please read the contribution guidelines before submitting changes.

## Support the Project

AIFC is free and open-source software.

Voluntary donations are welcome to support independent development, research, testing, and maintenance.

Donations are entirely optional and are not required to access or use AIFC.

## License

AIFC is licensed under GPL-3.0-or-later.

Copyright © 2026 Quốc Nguyễn and AIFC contributors.

See [LICENSE](LICENSE) for details.

Third-party libraries, AI models, services, and game assets remain subject to their respective licenses and terms.

## Disclaimer

AIFC is an independent community project and is not affiliated with, endorsed by, or sponsored by KONAMI or other third-party service providers.

Proprietary game files, extracted game databases, commercial assets, and private credentials are not distributed as part of this project.