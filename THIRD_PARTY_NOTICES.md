# Third-party notices and reuse register

This register distinguishes source material used as design reference from code actually copied into JARVIS. Update it whenever code, assets, models, fonts, audio, or other third-party material is copied or redistributed.

## samukbg/Jarvis-Live

Repository: https://github.com/samukbg/Jarvis-Live

The root application declares MIT. Retain its copyright notice and full license text with any substantial copied code. Its `live_avatar/` directory is expressly excluded from the root MIT grant and has separate AVTR-1, model, patent, and third-party terms. JARVIS does not copy or bundle that directory or its assets.

JARVIS currently uses this project's real-time speech, barge-in, wake-word, and agent orchestration designs as technical references. No Jarvis Live source files or visual assets have been copied.

## eadmin2/jarvis_ai

Repository: https://github.com/eadmin2/jarvis_ai

The repository declares MIT. Retain its copyright notice and full license text with any substantial copied code.

The JARVIS voice transport event contract in `jarvis/voice/realtime_protocol.py` is an independent implementation informed by the upstream documented WebSocket event protocol. It does not import upstream code. The upstream server, HUD, client, worker, and Hermes plugin have not been copied.

## AmitKor-09/Jarvis-Project

Repository: https://github.com/AmitKor-09/Jarvis-Project

The repository contains distinct licensing scopes:
- `core/` describes OpenJarvis, whose README identifies Apache-2.0 licensing. Any direct reuse must retain Apache-2.0 notices and include required NOTICE material.
- `interface/` states personal, non-commercial use and says commercial use requires a separate license. JARVIS will not copy or redistribute interface source, UI assets, or its implementation unless the intended use is expressly permitted.
- The repository's root license and exact per-component files must be reviewed before any additional reuse.

JARVIS currently uses the OpenJarvis local-first primitives, evaluation, and learning-loop concepts as architecture references only. No files from this repository have been copied.

## Current reuse status

- One new JARVIS-owned voice protocol module and its tests have been added. The module is an independent implementation of a documented event contract, not a copied upstream file.
- No upstream application source files, avatar models, images, sounds, fonts, or other assets have been copied.
- Every future direct reuse must record the exact upstream path, commit, license, copyright notice, modifications, and dependency/asset terms here.
