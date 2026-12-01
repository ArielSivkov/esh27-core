"""BlueV3 CPU speed test + listening clips. Run from the BlueTTS checkout: uv run python <this> <outdir>"""
import json, sys, time
from pathlib import Path

import soundfile as sf

sys.path.insert(0, "src")
from blue_onnx import BlueTTS

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
SENT = [
    "שלום אריאל, כאן אליעזר. יש לי דבר אחד חשוב.",
    "הלקוח מרמת גן אישר את הצעת המחיר, והוא מבקש להתחיל ביום ראשון בבוקר.",
    "להזכיר לך: מחר בעשר יש פגישה עם רואת החשבון. לאשר או לדחות?",
]
VOICES = {"daniel": "bluev3_onnx/voices/daniel.json", "noa": "bluev3_onnx/voices/noa.json"}
res = []
for name, vj in VOICES.items():
    t0 = time.time(); tts = BlueTTS(onnx_dir="bluev3_onnx/onnx", style_json=vj); load = time.time() - t0
    tts.synthesize("בדיקה.", lang="he")  # warm-up (loads the Hebrew G2P)
    for i, s in enumerate(SENT, 1):
        t0 = time.time(); audio, sr = tts.synthesize(s, lang="he"); dt = time.time() - t0
        f = out / f"bluev3_{name}_{i}.wav"; sf.write(f, audio, sr)
        res.append(dict(voice=name, n=i, load_s=round(load, 2), gen_s=round(dt, 2), audio_s=round(len(audio) / sr, 2)))
        print(res[-1], flush=True)
    # time to first audio chunk when streaming the longest sentence
    t0 = time.time()
    for chunk in tts.stream(SENT[1] + " " + SENT[2], lang="he"):
        print(dict(voice=name, first_chunk_s=round(time.time() - t0, 2)), flush=True); break
json.dump(res, open(out / "tts_results.json", "w"), ensure_ascii=False, indent=1)
