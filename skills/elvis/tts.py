#!/usr/bin/env python3
"""Lesson TTS agent: text -> mp3 (ElevenLabs OR local Kokoro) -> optional Notion audio attach.

Usage:
  tts.py --voice teacher --text "Hello class" --out lesson.mp3
  tts.py --voice francais --file /tmp/script.txt --out lesson-fr.mp3
  tts.py --engine kokoro --voice teacher --file /tmp/script.txt --out lesson.mp3
  tts.py --voice teacher --file /tmp/script.txt --out lesson.mp3 --attach <notion-page-id>

Voices (ElevenLabs): teacher (American Teacher), francais (Prof de français), or raw voice ID.
Voices (Kokoro): teacher -> af_heart (en-us), francais -> ff_siwis (fr-fr), or raw Kokoro voice.
Key: read from /Users/maria/.config/elevenlabs_key (chmod 600, never printed).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, urllib.request, urllib.error
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
HOME = Path.home()
KEY_FILE = str(HOME / ".config" / "elevenlabs_key")
VOICES = {
    "teacher": "ygJ6KeHyX2fupNmZ7V8m",   # American Teacher (EN lessons)
    "francais": "eKxxLqrrIIlLJm9gHteO",  # Prof de français (FR lessons)
}
KOKORO_MAP = {
    "teacher": ("af_heart", "en-us"),   # closest free EN female
    "francais": ("ff_siwis", "fr-fr"),  # free FR female
}
KOKORO_GEN = str(BASE_DIR / "kokoro_gen.py")
KOKORO_VENV = BASE_DIR / ".venv-kokoro" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
KOKORO_PYTHON = str(KOKORO_VENV) if KOKORO_VENV.exists() else sys.executable
FFMPEG = shutil.which("ffmpeg") or "ffmpeg"
NTN = shutil.which("ntn") or "ntn"   # on Windows shutil.which resolves ntn.cmd via PATHEXT
API = "https://api.elevenlabs.io/v1"


def read_key():
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if key:
        return key
    if os.path.exists(KEY_FILE):
        return open(KEY_FILE).read().strip()
    sys.exit("ElevenLabs key missing. Set ELEVENLABS_API_KEY or create ~/.config/elevenlabs_key.")


def api_post(path, key, payload):
    req = urllib.request.Request(
        API + path, data=json.dumps(payload).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"ElevenLabs error {e.code}: {e.read().decode()[:300]}")


def run_elevenlabs(a, text):
    voice = VOICES.get(a.voice, a.voice)
    key = read_key()
    status, audio = api_post(f"/text-to-speech/{voice}", key, {
        "text": text, "model_id": a.model,
        "voice_settings": {"stability": 0.5, "similarity_boost": 0.75,
                           "speed": a.speed},
    })
    with open(a.out, "wb") as f:
        f.write(audio)
    print(f"Saved {a.out} ({len(audio)} bytes, ~{len(text)} chars) [elevenlabs]")


def run_kokoro(a, text):
    default_voice, default_lang = KOKORO_MAP.get(a.voice, (a.voice, "en-us"))
    k_voice = a.kokoro_voice or default_voice
    k_lang = a.lang or default_lang
    # If --voice was a raw ElevenLabs ID, fall back to teacher mapping
    if len(k_voice) > 12 and "_" not in k_voice:
        k_voice, k_lang = KOKORO_MAP["teacher"]
        if a.lang:
            k_lang = a.lang
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        tmp_wav = tf.name
    with tempfile.NamedTemporaryFile(mode="w", suffix=".txt", delete=False, encoding="utf-8") as tf2:
        tf2.write(text)
        tmp_txt = tf2.name
    try:
        cmd = [KOKORO_PYTHON, KOKORO_GEN, "--voice", k_voice, "--lang", k_lang,
               "--file", tmp_txt, "--out", tmp_wav, "--speed", str(a.speed)]
        r = subprocess.run(cmd, capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode != 0:
            sys.exit(f"Kokoro failed: {(r.stderr or r.stdout)[-800:]}")
        print(r.stderr.strip().splitlines()[-1] if r.stderr.strip() else r.stdout.strip())
        if a.out.lower().endswith(".mp3"):
            if not shutil.which("ffmpeg"):
                sys.exit("ffmpeg not found. Install it and add it to PATH "
                         "(macOS: brew install ffmpeg, Windows: winget install Gyan.FFmpeg).")
            c = subprocess.run([FFMPEG, "-y", "-v", "error", "-i", tmp_wav,
                                "-codec:a", "libmp3lame", "-b:a", "192k", a.out],
                               capture_output=True, text=True,
                               encoding="utf-8", errors="replace")
            if c.returncode != 0:
                sys.exit(f"ffmpeg mp3 convert failed: {c.stderr[-500:]}")
        else:
            shutil.copy(tmp_wav, a.out)
        size = os.path.getsize(a.out)
        print(f"Saved {a.out} ({size} bytes, ~{len(text)} chars) [kokoro voice={k_voice} lang={k_lang}]")
    finally:
        for p in (tmp_wav, tmp_txt):
            try:
                os.unlink(p)
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="teacher")
    ap.add_argument("--text")
    ap.add_argument("--file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="eleven_multilingual_v2")
    ap.add_argument("--attach", help="Notion page ID to attach the mp3 to")
    ap.add_argument("--engine", default="elevenlabs", choices=["elevenlabs", "kokoro"],
                    help="elevenlabs (paid API) or kokoro (free local)")
    ap.add_argument("--kokoro-voice", default=None, help="Override Kokoro voice (e.g. af_heart, ff_siwis)")
    ap.add_argument("--lang", default=None, help="Override Kokoro lang (e.g. en-us, fr-fr)")
    ap.add_argument("--speed", type=float, default=1.0, help="Kokoro speech speed")
    a = ap.parse_args()

    text = a.text
    if a.file:
        text = open(a.file, encoding="utf-8").read()
    if not text or not text.strip():
        sys.exit("No text provided (--text or --file).")

    if a.engine == "kokoro":
        run_kokoro(a, text.strip())
    else:
        run_elevenlabs(a, text.strip())

    if a.attach:
        page = a.attach.replace("-", "")
        up = subprocess.run(
            [NTN, "files", "create", "--filename", os.path.basename(a.out),
             "--content-type", "audio/mpeg", "--json"],
            stdin=open(a.out, "rb"), capture_output=True, text=True,
            encoding="utf-8", errors="replace")
        if up.returncode != 0:
            sys.exit(f"ntn files create failed: {up.stderr[-500:]}")
        uid = json.loads(up.stdout).get("id")
        if not uid:
            sys.exit(f"Could not parse upload id: {up.stdout[:200]}")
        block = {"children": [{"object": "block", "type": "audio",
                "audio": {"type": "file_upload", "file_upload": {"id": uid}}}]}
        ch = subprocess.run(
            [NTN, "api", f"v1/blocks/{page}/children", "-X", "PATCH",
             "-d", json.dumps(block)],
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if ch.returncode != 0:
            sys.exit(f"attach failed: {ch.stderr[-500:]}")
        print(f"Attached audio to Notion page {a.attach}")


if __name__ == "__main__":
    main()
