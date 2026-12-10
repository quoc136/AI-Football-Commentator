# AIFC Development Roadmap

This roadmap tracks development, not release guarantees. Implemented components may still require validation.

## Implemented in development builds

- [x] Native event capture prototype, match lifecycle and identity processing.
- [x] Match context, derived statistics and commentary scheduling.
- [x] Offline synthetic demo and automated test foundation.
- [x] Modular AI provider interface and experimental external AI backend.
- [x] Vietnamese and English commentary and fast reaction cache prototypes.
- [x] V379 Phase 1: Desktop foundation.
- [x] V379 Phase 2: Dashboard and navigation.
- [x] V379 Phase 3: Read-only runtime monitoring.
- [x] V379 Phase 4.1: AI configuration interface and settings persistence.

## Current priority — V379 Phase 4

- [ ] Restrict available AI options to implemented external integrations; mark local AI and AIFC Native unavailable.
- [ ] Validate external connections, model and voice configuration, and secure credentials.
- [ ] Apply free-text custom prompts dynamically; empty input restores the existing default prompt.
- [ ] Support Vietnamese (default) and English only; English-only desktop UI.
- [ ] Switch reaction caches by language, voice, provider and compatible configuration; reuse valid caches and prepare missing ones without blocking gameplay or incurring unapproved API usage.
- [ ] Validate provider-specific prompt and language switching.

## Phase 5 — Live commentary and audio

- [ ] Desktop start/stop controls and audio playback.
- [ ] Connection recovery and error handling.
- [ ] Validate goal identity, own goals, extra time and penalty shootouts.

## Phase 6 — Performance and stability

- [ ] Measure CPU, GPU, memory, latency and FPS impact.
- [ ] Validate match transitions, compatibility and long-duration stability.

## Phase 7 — Public release

- [ ] Verify authorized game-data provisioning and capture installation.
- [ ] Review dependency licenses and distribution obligations.
- [ ] Windows installer, documentation, CI and public beta testing.
- [ ] First stable release.

## Future development

- Custom local AI integration and local text-to-speech.
- Dedicated AIFC Native model and offline AI commentary.
- Additional external providers, languages and game compatibility.

No release date is guaranteed. Local AI and AIFC Native are not currently supported.
