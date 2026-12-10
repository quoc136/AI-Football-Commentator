# Architecture (V379 development)

Live capture -> lifecycle/native reader -> event decoder -> match state -> commentary scheduler -> provider -> audio playback.

- `app/single_match.py`: active match orchestration, lifecycle, roster and scheduler integration.
- `app/realtime_native_reader.py`, `app/realtime_event_processor.py`, `app/unified_event_decoder.py`: native records and normalized events.
- `app/match_context_engine.py`: independent normalized-event context, deduplication, derived statistics; not authoritative game statistics.
- `app/match_metadata.py`, `app/pesdb/loader.py`, `app/player_profile_resolver.py`: local game identity data; do not redistribute unlicensed data.
- `app/commentary_scheduler.py`, `app/commentary_memory.py`: task priority and delivery ledger.
- `app/native_audio.py`: configuration and factual request envelope; compatibility import for Gemini remains.
- `app/providers/base.py`, `registry.py`: audio provider protocol and explicit selection. Registry currently only implements optional Gemini; external plugin loading is not implemented.
- `app/live_commentary.py`, `app/fast_reaction.py`: streaming, playback and reaction cache.
- `app/main.py`, `app/services.py`: FastAPI service path, currently loads local game database on import. Not required for offline demo.
- `app/demo.py`: synthetic normalized events -> real context engine -> real scheduler -> request envelope -> fixed mock text. Does not exercise native capture, live orchestration, provider streaming or playback.

Product AI modes remain AIFC Native (planned) and Custom AI. Offline demo is a development utility, not a third product mode. No changes to game capture or FPS-sensitive polling are planned for the documentation update.

## Desktop companion

- `desktop/main.py`: dashboard, navigation and development task controls.
- `desktop/runtime_monitor.py`: read-only match metadata and incremental lifecycle journal monitoring at one-second intervals.
- `desktop/ai_settings.py`, `desktop/ai_page.py`: configuration persistence and AI settings UI.

Desktop monitoring is independent of commentary scheduling. The current desktop build does not start live AI or play commentary audio.

## External AI integration target

The initial release targets compatible external services. Provider adapters remain optional; local AI and AIFC Native are future work. The existing registry limitation described above remains in effect.

The planned request path combines protected factual rules, existing default commentary instructions, optional user overrides and live match context. Empty custom input restores the default style. Scheduler-level frequency changes require explicit implementation, not just a prompt. Dynamic updates must be validated per provider.

Vietnamese is the default commentary language; English is the second target. UI text remains English. Language switching must preserve match identity and statistics without re-extracting game data. Reaction audio must use compatible language, voice, provider, model and prompt/cache version. Reuse valid entries; prepare missing entries asynchronously with user-authorized service usage. These desktop integrations are not yet complete.
