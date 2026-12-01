# קול אליעזר · שלב 1 · מדידות ואב-טיפוס (1.12.2026)

סקריפטים ותוצאות של המדידה הראשונה על מעבד בלי כרטיס גרפי (4 ליבות, 15GB).
מסמך ההחלטה: https://claude.ai/artifact/1epDMrNpK9ftRbMAqJdNAf

## רכיבים
- אוזניים: `thewh1teagle/zipformer2-66m-streaming-he` (CC-BY-4.0), דרך sherpa-onnx.
- מוח: `dicta-il/DictaLM-3.0-1.7B-Instruct` (Apache-2.0), המרה שלנו ל-GGUF Q4_K_M.
- פה: `notmax123/BlueV3-onnx` (MIT; מפענח השמע OpenRAIL-M), קוד `maxmelichov/BlueTTS`.

## שחזור
1. `git clone https://github.com/maxmelichov/BlueTTS && cd BlueTTS && uv sync --extra hebrew`
2. להוריד את `onnx/`, `voices/`, `frontend/` מ-BlueV3-onnx אל `bluev3_onnx/` (curl ישיר; `hf download` נתקע בסביבה הזו).
3. המרת המוח: `convert_hf_to_gguf.py <תיקיית המודל> --outtype f16` מתוך llama.cpp, ואז `scripts/quant.py`.
4. `scripts/tts_test.py`, `scripts/bench.py`, `scripts/cascade2.py`, `scripts/e2e2.py`.

## לקחים
- להריץ את llama-cpp בתהליך נפרד מ-onnxruntime. באותו תהליך הפלט השתבש מהקריאה השנייה (`llm_worker.py`).
- קובצי GGUF קהילתיים של Instruct חסרי תבנית שיחה ונותנים פלט ריק. להמיר מהמקור.
- המודל הקטן לא מנתב אמין בין שכבות. הניתוב הוא כלל פשוט.
- ריפוד שקט של 1.5 שניות בסוף הקלט ל-zipformer, אחרת סוף המשפט נחתך.

כל הנתונים בבדיקות מומצאים.
