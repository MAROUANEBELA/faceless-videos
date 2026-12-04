"""Render one short Gemini TTS sample per voice listed in samples/voices.txt -> out/voice_<name>.mp3"""
import os, sys, time, base64, pathlib, subprocess, requests
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
KEY = os.environ["GEMINI_API_KEY"]
TEXT = ("اقرأ بصوت راوٍ عربي واثق وحماسي، بإيقاع سريع مثل فيديوهات ريلز: "
        "تنقص وزنك بإبرة التنحيف؟ انتبه، ممكن تخسر عضلاتك. الحل؟ بروتين في كل وجبة.")
for name in (ROOT / "samples/voices.txt").read_text().split():
    try:
        r = requests.post("https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent",
                          headers={"x-goog-api-key": KEY}, timeout=120, json={"contents": [{"parts": [{"text": TEXT}]}],
                          "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": name}}}}})
        r.raise_for_status()
        pcm = base64.b64decode(r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        raw = OUT / f"{name}.pcm"; raw.write_bytes(pcm)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", str(raw), "-b:a", "128k", str(OUT / f"voice_{name}.mp3")], check=True)
        raw.unlink(); print("ok", name); time.sleep(25)  # free tier: 3 requests/minute
    except Exception as e:
        print("fail", name, type(e).__name__ + " " + str(getattr(getattr(e, "response", None), "status_code", "")))
