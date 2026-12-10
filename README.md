# AI Football Commentator (AIFC)

**Real-time AI-powered football commentary.**

AIFC is an independent, open-source project designed to bring dynamic, context-aware football commentary to compatible football games.

Created and maintained by Quốc Nguyễn.

## Features

- Real-time football event processing.
- Player and team identification.
- Match statistics and contextual analysis.
- Dynamic commentary scheduling.
- Vietnamese and English commentary prototypes.
- Modular AI provider architecture.
- Performance-oriented design.
- Offline development environment.

## Project Status

AIFC is currently under active development and has not yet reached its first stable public release.

The core match-processing backend, native event capture, player identification, commentary scheduling, and offline development environment have been implemented.

Current development focuses on:

- Desktop companion application.
- External AI service integration.
- Custom commentary instructions.
- Vietnamese and English commentary.
- Automatic fast reaction audio caching.
- Real-time commentary and audio playback.
- Performance optimization.

Custom local AI integration and the dedicated AIFC Native commentary model are planned for future development and are not currently supported.

See [ROADMAP.md](ROADMAP.md) for detailed development progress and upcoming milestones.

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

### Run the Desktop Development Build

See [Desktop Development](docs/DESKTOP.md) for optional desktop dependencies and startup instructions. Live AI audio is not yet available through the desktop application.

## Technology Stack

### Core Technologies

- Python
- Lua
- FastAPI
- SQLite
- Pydantic
- Pytest
- PySide6 (desktop)

### AI Architecture

The following capabilities are development targets; live desktop AI and audio integration are not yet complete.

- Modular AI Provider Interface
- External AI service integration
- Configurable AI models and voices
- Vietnamese and English commentary
- Custom commentary instructions
- Provider-independent match processing

AIFC is designed to connect to compatible external AI services without depending on a specific AI provider.

Third-party AI integrations are optional, disabled by default, and subject to their respective terms.

Local AI integration and the dedicated AIFC Native commentary model are planned for future releases.

### Planned Technologies

- Local AI runtime
- Local Text-to-Speech
- PyInstaller

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Desktop Development](docs/DESKTOP.md)
- [Development Roadmap](ROADMAP.md)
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
