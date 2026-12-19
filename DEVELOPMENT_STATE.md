# OVARO LITE AI — Development State

## Mission boundary (this report)
- **Phase 2 + Phase 3 foundation work:** implemented/tested in this workspace (not committed).
- **Phase 4 (original trainable AI brain/tokenizer/datasets/training/checkpoints/inference model): NOT STARTED.**
- **Phase 5 (Android native Kotlin app/service): NOT STARTED.**

## Implemented (code + automated tests)
### Phase 2 (core architecture)
- Central orchestrator (`core/orchestrator.py`) as single text pipeline: session/wake/sleep/exit, timeout handling, confirmation gate, intent routing, action execution, memory-command routing, response generation.
- Shared types/contracts (`core/types.py`): `ActionStatus`, `ActionRequest/Result`, `AssistantResponse`, intent/action sets.
- Conversation adapter (`core/conversation/engine.py`) using existing `core/conversation/expression/ExpressionEngine` (no competing active personality system in pipeline).
- Safe action boundary (`core/actions/`): allowlisted registry + executor; no arbitrary shell/code execution; side-effect actions require explicit confirmation; unsupported actions return honest `UNSUPPORTED` (no fake success).
- Built-in handlers (`core/actions/builtin.py`): local time = real read-only OK; battery/internet/open/call/search = honest unsupported (Android/network integration not connected).
- Thin CLI adapter (`main.py`).

### Phase 3 (memory/privacy + voice pipeline scaffold)
- Local-first SQLite memory store (`core/memory/store.py`):
  - Permanent memory: explicit approval required before save; separate namespace/table; list/get/delete/export.
  - Temporary memory: separate namespace/table; 60-day retention; timestamps; expiration cleanup; duplicate detection; relevance lookup; clear/forget; export.
  - Cleanup safety: temporary cleanup never deletes permanent memory.
  - Basic sensitive-content guard refuses obvious secrets (password/api_key/token/secret/otp/private key markers).
- Memory command parsing (`core/memory/commands.py`) and orchestrator integration for: remember temporarily, show memory, forget temporary, clear temporary, export memory, delete permanent profile/key; destructive actions require explicit yes/no confirmation.
- Voice pipeline scaffold (`core/voice/`):
  - States: `IDLE` / `ACTIVE` / `DISABLED` (`core/voice/pipeline.py`).
  - Pluggable wake-word interface + unavailable/mock detectors (`core/voice/wakeword.py`).
  - Pluggable offline-first STT interface + unavailable/mock providers (`core/voice/stt.py`).
  - TTS adapter (`core/voice/tts.py`) wrapping existing `speech/tts.py` with safe integration behavior (lazy init, unavailable handling, unique output filename to avoid overwrite error, playback availability/timeout checks).
  - Pipeline routes `audio -> STT -> orchestrator -> optional TTS`, returns to IDLE; honest errors when STT/wake-word unavailable.

## Partially implemented / environment-limited
- Real wake-word detection: **interface only** (no compatible local wake-word model/detector configured). Mock tests pass.
- Real offline STT: **interface only** (no local STT model/provider configured). Mock tests pass.
- Real TTS playback/synthesis: adapter implemented; depends on existing local Kokoro assets and Termux:API `termux-media-player`. Not end-to-end verified in this run.
- Encryption at rest for memory DB: **not implemented** (no secure key management/encrypted SQLite dependency added). Limitation documented; DB is local but not claimed encrypted.

## Not implemented (future phases / blockers)
- Phase 4 original trainable AI brain, tokenizer, dataset pipeline, training, checkpoints, inference model.
- Phase 5 native Android app (Kotlin/Gradle/Manifest/service), real Android permissions/UI integration.
- Real Android action execution (open app/call/battery/internet) beyond honest unsupported stubs.
- Real microphone capture loop / foreground service / background wake-word on Android.

## Verification (actual)
- `python -m unittest discover -s tests -p "test_*.py"` → **Ran 70 tests, OK** (see completion report for command/output).
- Text-only orchestrator memory probe (measured): `ru_maxrss` before 13768 kB, after init 19824 kB, after 8 interactions 19824 kB; tracemalloc peak 2553.7 kB (no TTS/model load).
