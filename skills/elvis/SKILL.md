---
name: elvis
description: Use when the user says Elvis, gera audio, listening audio, ElevenLabs, TTS, narrar licao, voice over, or wants lesson audio attached to a Notion page.
---

# Skill: elvis

# Elvis — Lesson Voice Agent

Elvis generates lesson audio with ElevenLabs (paid) OR Kokoro (free local) and attaches it to Notion pages.

The skill folder can live anywhere. The installer puts it in `~/.agents/skills/elvis`, and the commands below assume that path.

## Script

`tts.py` inside this skill folder. Kokoro runs in `.venv-kokoro` (Python 3.12) with models in `models/`.

```bash
# English lesson (American Teacher) — ElevenLabs (default, paid)
python3 ~/.agents/skills/elvis/tts.py \
  --voice teacher --file /tmp/script.txt --out lesson.mp3

# French lesson — ElevenLabs
python3 ~/.agents/skills/elvis/tts.py \
  --voice francais --file /tmp/script-fr.txt --out lesson-fr.mp3

# FREE local version — Kokoro (teacher -> af_heart en-us, francais -> ff_siwis fr-fr)
python3 ~/.agents/skills/elvis/tts.py --engine kokoro \
  --voice teacher --file /tmp/script.txt --out lesson.mp3

python3 ~/.agents/skills/elvis/tts.py --engine kokoro \
  --voice francais --file /tmp/script-fr.txt --out lesson-fr.mp3

# Generate AND attach as audio block to a Notion page (works with both engines)
python3 ~/.agents/skills/elvis/tts.py --engine kokoro \
  --voice teacher --file /tmp/script.txt --out lesson.mp3 \
  --attach 00000000-0000-0000-0000-000000000000
```

## Rules

- Key comes from `ELEVENLABS_API_KEY` or `~/.config/elevenlabs_key` (chmod 600). Never print, log, or paste it. Only needed for `--engine elevenlabs`.
- Voices ElevenLabs: `teacher` = American Teacher (`ygJ6KeHyX2fupNmZ7V8m`), `francais` = Prof de français (`eKxxLqrrIIlLJm9gHteO`). A raw voice ID also works.
- Voices Kokoro: `teacher` = `af_heart` `en-us`, `francais` = `ff_siwis` `fr-fr`. Override with `--kokoro-voice` + `--lang`, speed with `--speed`.
- Model default `eleven_multilingual_v2` (handles EN + FR).
- Script text should be clean narration (no markdown, no blanks). Strip `________`, callouts, and tables before sending.
- Verify every mp3 with `ffprobe` (duration > 0) before attaching.
- Attach uses the `ntn` CLI (Notion). Skip `--attach` when it is not installed.
- Test changes on a scratch Notion page first, then trash it. Never test on real lesson pages.

## Windows

The same skill folder runs on Windows. Differences:

- Setup once with the repo installer: `powershell -ExecutionPolicy Bypass -File install.ps1`. It creates `.venv-kokoro` (`Scripts\python.exe`), installs `kokoro-onnx` + `soundfile`, and downloads the models.
- Dependencies: Python 3.12 via uv, `ffmpeg` in PATH (`winget install Gyan.FFmpeg`), `ntn` (`npm install -g @notionhq/cli`).
- Always pass the script with `--file`, not `--text`, so accents in French and Italian survive the console.
- `tts.py` already resolves `ffmpeg` and `ntn.cmd` on Windows. Do not call `cp`, use Python only.
- The key can stay in `%USERPROFILE%\.config\elevenlabs_key` or in `ELEVENLABS_API_KEY`. `chmod` does not apply.
- ElevenLabs needs internet. Kokoro works offline after setup.

## Layout in Notion (teacher preference, 2026-10-21 — use always unless told otherwise)

- Dialogue/listening pages are set to full width (page setting, done by hand).
- Audio goes BESIDE the text, not above or below: a two-column block right under the intro/bank callouts.
  Left column (~44%): spacer empty paragraphs first, then the audio block, so the player sits vertically centered next to the dialogue.
  Right column (~56%): the dialogue lines.
- The audio must sit in the MIDDLE of the dialogue height, never at the very top or bottom: use about half as many spacer empties as dialogue lines (e.g. 13 dialogue lines → ~7-8 spacers), so the player stays in view while the student reads and listens. This is the whole point of the side layout.
- Build via API with a `column_list` block (columns carry `width_ratio` ~0.44 / ~0.56). Never leave the audio stacked above or below the text.

## Studio

`studio.py` opens a small local page to generate Kokoro audio without the terminal: `python3 ~/.agents/skills/elvis/studio.py`, then open http://localhost:8765. It includes the voice mix Bella+Sarah and dialogue mode.
