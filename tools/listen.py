"""Second listening pass over the movies: what is heard outside the cues of docs/re/movies.tsv, and in each cue.

    PY -X utf8 tools/listen.py wav              STR/ -> work/asr/mov/*.wav (16 kHz mono; needs ffmpeg)
    PY -X utf8 tools/listen.py vad OUT.tsv      stretches with a voice (silero VAD of faster-whisper), in or out of a cue
    PY -X utf8 tools/listen.py lv3 OUT.tsv      Whisper large-v3 on every window (needs faster-whisper)
    PY -X utf8 tools/listen.py anime OUT.tsv    litagin/anime-whisper on every window (needs transformers + torch)

PY is the Python of a venv with those packages (docs/re/graphics.md). A window is a cue, a gap between cues, or a piece of a
long gap (4 s, every 2 s), so a cry near the end of a clip is heard by itself. The recognisers answer noise with invented
lines (ご視聴ありがとうございました): a hit counts only when both, or the VAD and the script, agree.
"""
import csv
import os
import site
import subprocess
import sys
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WAV = ROOT / "work/asr/mov"
RATE, PIECE, STEP, GAP = 16000, 4.0, 2.0, 0.6


def cues():
    """{wav stem: [(from, to, id)]} of the voiced cues; every movie has a key."""
    out = {}
    with open(ROOT / "docs/re/movies.tsv", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE):
            spans = out.setdefault("_".join(r["file"].split("/")[1:]), [])
            if r["kind"] in ("speech", "song"):
                spans.append((float(r["from"]), float(r["to"]), r["id"]))
    return out


def audio(name):
    import numpy as np
    with wave.open(str(WAV / f"{name}.wav")) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768


def windows(spans, end):
    """[(from, to, cue id or "gap")]"""
    out, last = [], 0.0
    for start, stop, ident in sorted(spans) + [(end, end, "")]:
        if start - last >= GAP:
            t = last
            while True:
                out.append((t, min(t + PIECE, start), "gap"))
                if t + PIECE >= start:
                    break
                t += STEP
        if ident:
            out.append((start, stop, ident))
        last = max(last, stop)
    return out


def wav():
    sys.path.append(str(ROOT / "tools"))
    from skill import SKILL
    WAV.mkdir(parents=True, exist_ok=True)
    for name in cues():
        raw = WAV / f"{name}.str"
        subprocess.run([sys.executable, str(Path(SKILL) / "scripts/str2352.py"),
                        str(ROOT / "work/tree/STR" / name.replace("_", "/")), str(raw)],
                       check=True, stdin=subprocess.DEVNULL)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "psxstr", "-i", str(raw), "-vn", "-ac", "1", "-ar", str(RATE),
                        str(WAV / f"{name}.wav")], check=True, stdin=subprocess.DEVNULL)
        raw.unlink()


def whisper_dlls():
    for d in site.getsitepackages():
        for p in Path(d).glob("nvidia/*/bin"):
            os.add_dll_directory(str(p))
            os.environ["PATH"] = str(p) + os.pathsep + os.environ["PATH"]


def vad(out):
    from faster_whisper.vad import VadOptions, get_speech_timestamps
    options = VadOptions(threshold=0.35, min_speech_duration_ms=100, min_silence_duration_ms=150, speech_pad_ms=0)
    for name, spans in cues().items():
        for s in get_speech_timestamps(audio(name), options):
            a, b = s["start"] / RATE, s["end"] / RATE
            inside = [i for x, y, i in spans if min(b, y) > max(a, x)]
            covered = sum(max(0, min(b, y) - max(a, x)) for x, y, _ in spans)
            print(name, f"{a:.2f}", f"{b:.2f}", f"{b - a - covered:.2f}", ",".join(inside) or "gap", sep="\t", file=out)


def recognise(hear, out):
    for name, spans in cues().items():
        a = audio(name)
        for start, stop, what in windows(spans, len(a) / RATE):
            cut = a[max(0, int((start - 0.1) * RATE)):int((stop + 0.1) * RATE)].copy()
            cut = cut / max(0.05, abs(cut).max()) * 0.9
            print(name, f"{start:.2f}", f"{stop:.2f}", what, hear(cut), sep="\t", file=out, flush=True)


def lv3(out):
    whisper_dlls()
    from faster_whisper import WhisperModel
    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16")

    def hear(cut):
        segments, _ = model.transcribe(cut, language="ja", vad_filter=False, beam_size=5, condition_on_previous_text=False)
        return " / ".join(f"{s.text.strip()} ({s.avg_logprob:.2f})" for s in segments)
    recognise(hear, out)


def anime(out):
    import torch
    from transformers import pipeline
    model = pipeline("automatic-speech-recognition", model="litagin/anime-whisper", device="cuda", torch_dtype=torch.float16)
    options = dict(language="Japanese", do_sample=False, num_beams=1, no_repeat_ngram_size=0, repetition_penalty=1.0,
                   max_new_tokens=80)
    recognise(lambda cut: model({"raw": cut, "sampling_rate": RATE}, generate_kwargs=options)["text"].strip()[:120], out)


if __name__ == "__main__":
    if sys.argv[1:] == ["wav"]:
        sys.exit(wav())
    if len(sys.argv) != 3 or sys.argv[1] not in ("vad", "lv3", "anime"):
        sys.exit(__doc__)
    with open(sys.argv[2], "w", encoding="utf-8", newline="\n") as f:
        {"vad": vad, "lv3": lv3, "anime": anime}[sys.argv[1]](f)
