#!/usr/bin/env python3
"""Kokoro local TTS helper for Elvis. Runs inside .venv-kokoro (Python 3.12).
Usage:
  kokoro_gen.py --voice af_heart --lang en-us --file /tmp/script.txt --out /tmp/out.wav
  kokoro_gen.py --voice ff_siwis --lang fr-fr --text "Bonjour" --out /tmp/out.wav --speed 1.0
Chunks long texts to avoid model limits, concatenates with pauses.
"""
import argparse
import os
import re
import sys

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MODEL_DEFAULT = str(BASE_DIR / "models" / "kokoro-v1.0.onnx")
VOICES_DEFAULT = str(BASE_DIR / "models" / "voices-v1.0.bin")

def chunk_text(text, max_chars=400):
    text = re.sub(r"\s+", " ", text.strip())
    if len(text) <= max_chars:
        return [text]
    # split on sentence boundaries
    sentences = re.split(r"(?<=[.!?])\s+", text)
    chunks, cur = [], ""
    for s in sentences:
        if len(cur) + len(s) + 1 <= max_chars:
            cur = (cur + " " + s).strip()
        else:
            if cur:
                chunks.append(cur)
            # very long single sentence: hard split
            while len(s) > max_chars:
                chunks.append(s[:max_chars])
                s = s[max_chars:]
            cur = s
    if cur:
        chunks.append(cur)
    return [c for c in chunks if c]

def parse_dialogue(text):
    """Split dialogue text into [(speaker, utterance)]. Speaker is 'A' or 'B'.
    Accepts any 'Nome: fala' prefix. First name -> A, second name -> B.
    Names are never sent to the TTS, only the fala part.
    Lines without a marker continue the previous speaker.
    """
    lines = [ln.strip() for ln in text.replace("\r", "\n").split("\n")]
    lines = [ln for ln in lines if ln]
    if not lines:
        return []
    pat = re.compile(r"^\s*([A-Za-zÀ-ú0-9_][A-Za-zÀ-ú0-9_ ]{0,19})\s*[:\-\u2013\u2014]\s*(.+)$")
    segs = []
    name_order = []
    name_to_spk = {}
    has_marker = False
    cur_spk = "A"
    for ln in lines:
        m = pat.match(ln)
        if m and len(m.group(2).strip()) > 0:
            has_marker = True
            raw_name = m.group(1).strip()
            key = raw_name.lower()
            if key not in name_to_spk:
                if len(name_order) == 0:
                    name_to_spk[key] = "A"
                elif len(name_order) == 1:
                    name_to_spk[key] = "B"
                else:
                    name_to_spk[key] = "B"
                name_order.append(key)
            cur_spk = name_to_spk[key]
            utter = m.group(2).strip()
            if utter:
                segs.append((cur_spk, utter))
        else:
            if segs and not has_marker:
                segs.append(("A", ln))
            elif segs:
                prev_spk, prev_txt = segs[-1]
                segs[-1] = (prev_spk, prev_txt + " " + ln)
            else:
                segs.append(("A", ln))
    if not has_marker:
        joined = " ".join(u for _, u in segs)
        return [("A", joined)] if joined.strip() else []
    return [(s, u) for s, u in segs if u.strip()]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="af_heart")
    ap.add_argument("--lang", default="en-us")
    ap.add_argument("--voice-a", default=None)
    ap.add_argument("--voice-b", default=None)
    ap.add_argument("--lang-a", default=None)
    ap.add_argument("--lang-b", default=None)
    ap.add_argument("--text")
    ap.add_argument("--file")
    ap.add_argument("--out", required=True)
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--voices", default=VOICES_DEFAULT)
    a = ap.parse_args()

    text = a.text
    if a.file:
        text = open(a.file, encoding="utf-8").read()
    if not text or not text.strip():
        sys.exit("No text provided (--text or --file).")
    # clean narration like Elvis does
    text = text.replace("________", " ").strip()

    if not os.path.exists(a.model):
        sys.exit(f"Model not found: {a.model}")
    if not os.path.exists(a.voices):
        sys.exit(f"Voices not found: {a.voices}")

    from kokoro_onnx import Kokoro
    import numpy as np
    import soundfile as sf

    k = Kokoro(a.model, a.voices)

    def resolve_voice(name):
        if name == "blend_bella_sarah":
            b = k.get_voice_style("af_bella")
            s = k.get_voice_style("af_sarah")
            return ((b * 0.6 + s * 0.4).astype("float32"), "blend Bella+Sarah")
        return (name, name)

    voice_a = a.voice_a or a.voice
    voice_b = a.voice_b or a.voice
    lang_a = a.lang_a or a.lang
    lang_b = a.lang_b or a.lang
    dialogue_mode = bool(a.voice_b or a.voice_a)
    SENT_PAUSE = 0.35
    CLAUSE_PAUSE = 0.12

    if dialogue_mode:
        segments = parse_dialogue(text)
        if not segments:
            sys.exit("No dialogue segments found.")
        print(f"Kokoro dialogue: {len(segments)} turn(s), A={voice_a}/{lang_a} B={voice_b}/{lang_b} speed={a.speed}", file=sys.stderr)
        audios = []
        sr = 24000
        chunk_pause = np.zeros(int(sr * 0.25), dtype=np.float32)
        speaker_pause = np.zeros(int(sr * 0.5), dtype=np.float32)
        for si, (spk, utter) in enumerate(segments):
            v_raw = voice_a if spk == "A" else voice_b
            v, v_label = resolve_voice(v_raw)
            lg = lang_a if spk == "A" else lang_b
            utter = re.sub(r"\s+", " ", utter.strip())
            if utter and utter[-1] not in ".!?":
                utter += "."
            for ci, ch in enumerate(chunk_text(utter)):
                samples, sr = k.create(ch, voice=v, speed=a.speed, lang=lg, sentence_pause=SENT_PAUSE, clause_pause=CLAUSE_PAUSE)
                audios.append(samples)
                is_last_chunk = (ci == len(chunk_text(utter)) - 1)
                is_last_seg = (si == len(segments) - 1)
                if not (is_last_chunk and is_last_seg):
                    audios.append(speaker_pause if is_last_chunk else chunk_pause)
                print(f"  {spk} seg{si+1} chunk{ci+1}: {len(ch)} chars -> {len(samples)} samples [{v}]", file=sys.stderr)
        full = np.concatenate(audios) if len(audios) > 1 else audios[0]
        sf.write(a.out, full, sr)
        print(f"Saved {a.out} ({len(full)/sr:.1f}s @ {sr}Hz) dialogue")
        return

    text = re.sub(r"\n{2,}", ". ", text)
    chunks = chunk_text(text)
    print(f"Kokoro: {len(chunks)} chunk(s), voice={a.voice} lang={a.lang} speed={a.speed}", file=sys.stderr)

    audios = []
    sr = 24000
    pause = np.zeros(int(sr * 0.25), dtype=np.float32)  # 250ms between chunks
    v_single, _ = resolve_voice(a.voice)
    for i, ch in enumerate(chunks):
        samples, sr = k.create(ch, voice=v_single, speed=a.speed, lang=a.lang, sentence_pause=SENT_PAUSE, clause_pause=CLAUSE_PAUSE)
        audios.append(samples)
        if i < len(chunks) - 1:
            audios.append(pause)
        print(f"  chunk {i+1}/{len(chunks)}: {len(ch)} chars -> {len(samples)} samples", file=sys.stderr)

    full = np.concatenate(audios) if len(audios) > 1 else audios[0]
    sf.write(a.out, full, sr)
    print(f"Saved {a.out} ({len(full)/sr:.1f}s @ {sr}Hz)")

if __name__ == "__main__":
    main()
