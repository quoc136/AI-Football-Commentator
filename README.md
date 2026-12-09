# AI Football Commentator (AIFC)

**Next-generation AI-powered football commentary.**

Developed by **Quốc Nguyễn**

## Overview

AI Football Commentator (AIFC) is an independent software project designed to bring dynamic, context-aware, real-time AI commentary to football simulation games.

Unlike traditional scripted commentary systems, AIFC aims to understand match events, player identities, team performance, and match context to generate natural and immersive football commentary.

## Core Features

- Real-time match event processing
- Dynamic AI-generated commentary
- Player and team identification
- Starting lineup announcements
- Goal and substitution commentary
- Match statistics and performance analysis
- Extra-time and penalty shootout commentary
- Context-aware storytelling
- Multilingual commentary
- Real-time AI voice generation
- Performance-oriented architecture

Some features remain experimental and are undergoing gameplay validation.

## AI Modes

### AIFC Native — Planned

A dedicated football commentary AI model designed and optimized specifically for AIFC.

### Custom AI

A flexible AI integration system designed to support compatible external and local AI models.

Gemini Live integration is currently under development and testing. Ollama integration is planned.

## Architecture

Game Integration → Event Processing → Match Intelligence → Commentary Scheduler → AI Engine → Audio Output

## Technology Stack

### Core Technologies

- Python — Backend and commentary engine
- Lua — Game integration and event capture
- FastAPI — Backend API
- SQLite — Local data storage
- Pytest — Automated testing

### AI Architecture

- Modular AI Provider Interface
- Provider-independent commentary engine
- Configurable AI models and languages

### Optional Experimental Integrations

- Google Gemini Live API

Third-party AI integrations are optional, disabled by default, and subject to their respective terms of service.

### Planned Technologies

- PySide6 — Desktop companion application
- Ollama — Local AI inference
- Local Text-to-Speech
- PyInstaller — Windows application packaging

### Licensing

AIFC is licensed under GPL-3.0-or-later.

Third-party libraries, AI models, services, and game assets remain subject to their respective licenses and terms.

## Development Status

**Current development milestone: V376**

AIFC is currently in active development and is not yet considered a production-ready application.

## Roadmap

- [x] Core backend architecture
- [x] Real-time event processing foundation
- [x] Match context engine
- [x] Player identity resolution foundation
- [x] AI commentary integration
- [x] Multilingual configuration
- [x] Complete extra-time and shootout validation
- [ ] Desktop companion application
- [ ] Ollama integration
- [ ] AIFC Native model
- [ ] Performance optimization and compatibility testing
- [ ] Public release

## Author

**Quốc Nguyễn**

Project Creator & Developer

## Contributing

Community contributions are welcome!

Please read [CONTRIBUTING.md](CONTRIBUTING.md) before submitting a pull request.

See [CONTRIBUTORS.md](CONTRIBUTORS.md) for project contributors.

## Disclaimer

AIFC is an independent open-source project and is not affiliated with, endorsed by, or sponsored by KONAMI.

Third-party software, trademarks, and game assets remain subject to their respective licenses and ownership.

## Support the Project

AI Football Commentator (AIFC) is free and open-source software.

If you enjoy the project and would like to support its continued development, voluntary donations are greatly appreciated.

Donations support independent software development, research, testing, and maintenance.

Donations are entirely optional and are not required to access or use AIFC.

## Quick Start — Offline Demo

AIFC provides an offline development demo using synthetic football match events.

No game installation, proprietary game database, AI API key, or live capture is required.

```bash
git clone YOUR_REPOSITORY_URL
cd AI-Football-Commentator/backend
python -m app.demo
```

The demo demonstrates match context processing, event statistics, commentary scheduling, and AI request generation.

Live game integration and AI audio playback require additional configuration.

## Documentation

- [Installation Guide](docs/INSTALLATION.md)
- [System Architecture](docs/ARCHITECTURE.md)
- [Third-Party License Review](docs/THIRD_PARTY_REVIEW.md)
- [Contribution Guide](CONTRIBUTING.md)

## Project Status

AIFC is currently under active development. Offline development is supported, while public live-game installation and additional AI providers are being prepared.