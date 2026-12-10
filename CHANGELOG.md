# Changelog

All notable changes to AI Football Commentator (AIFC) will be documented in this file.

## [Unreleased] — V379

### Added

- Desktop foundation, dashboard and navigation.
- Read-only runtime monitor and live match status display.
- AI settings page, persistent configuration and custom prompt editor.
- Vietnamese and English language settings.
- Development roadmap.

### Changed

- Initial release targets compatible external AI services.
- Desktop interface remains English; Vietnamese is the default commentary language.
- Custom local AI and AIFC Native are deferred.

### In Progress

- External AI connectivity and secure credential handling.
- Dynamic prompt and language switching, automatic reaction cache management.
- Live desktop commentary, audio playback and performance validation.

## [V378] - 2026-12-09

### Added

- Offline development demo.
- Synthetic football match data.
- Automated Windows setup scripts.
- Environment validation.
- Installation documentation.
- System architecture documentation.
- Third-party license review.

### Changed

- Separated core and development dependencies.
- Improved missing-data error handling.
- Prepared legacy experimental scripts for archival.
- Standardized repository documentation.

### Validated

- Clean local Git clone installation.
- Offline demo execution.
- Offline test execution.

## [V377] - 2026-12-09

### Added

- Modular AI Provider Interface.
- AI Provider Registry.
- Optional AI provider configuration.

### Changed

- Disabled external AI integration by default.
- Separated optional AI dependencies from core dependencies.

## [V376] - 2026-12-09

### Added

- Initial open-source development foundation.
- Real-time football commentary backend.
- Match context processing.
- Player identification.
- Commentary scheduling.
- Multilingual commentary support.
- GPL-3.0-or-later licensing.

## V380 integration preview
- Added desktop live runner, audio controls, explicit reaction-cache preparation, process CPU measurement and searchable/exportable task logs.
- Windows end-to-end validation and remaining performance telemetry are pending.

### V380 integration update (unreleased)
- Fix canonical backend imports from desktop entry point.
- Add idle reaction preparation, runner diagnostics, first PCM latency, cache metrics, persisted runtime/audio preferences, and bounded rotating logs.
- Preserve capture and scheduler; Windows end-to-end validation pending.
