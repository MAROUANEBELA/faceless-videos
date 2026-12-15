"""Compare Arabic TTS variants: generate mp3, transcribe with Whisper, print intelligibility score."""
import asyncio, subprocess, numpy as np, re, sys, pathlib, difflib, json
import edge_tts
from faster_whisper import WhisperModel
OUT = pathlib.Path("out_tts"); OUT.mkdir(exist_ok=True)
CTA_D = "كتب سمية وليدك ولا بنتك فالكومونتير، وتوصل بفيديو فيه كلمات مخصصة ليه بسميتو."
CTA_M = "اكتب اسم ابنك أو ابنتك في التعليق، وستصلك فيديو فيه كلمات مخصصة له باسمه."
CTA_H = "اكتب اسم ابنك ولا بنتك فالتعليق، وغادي توصلك فيديو فيه كلمات مخصصة ليه باسمو."
CTA_T = "اِكْتُبْ اِسْمَ اِبْنِكَ أَوْ اِبْنَتِكَ فِي التَّعْلِيقِ، وَسَتَصِلُكَ فِيدْيُو فِيهِ كَلِمَاتٌ مُخَصَّصَةٌ لَهُ بِاسْمِهِ."
V = {
 "darija_mouna": ("ar-MA-MounaNeural", CTA_D),
 "darija_jamal": ("ar-MA-JamalNeural", CTA_D),
 "hybrid_mouna": ("ar-MA-MounaNeural", CTA_H),
 "hybrid_jamal": ("ar-MA-JamalNeural", CTA_H),
 "msa_mouna": ("ar-MA-MounaNeural", CTA_M),
 "msa_tashkeel_mouna": ("ar-MA-MounaNeural", CTA_T),
 "msa_zariyah": ("ar-SA-ZariyahNeural", CTA_M),
 "msa_salma": ("ar-EG-SalmaNeural", CTA_M),
 "word_dar_mouna": ("ar-MA-MounaNeural", "دار"),
 "word_dar2_mouna": ("ar-MA-MounaNeural", "دَارْ."),
 "word_dar3_mouna": ("ar-MA-MounaNeural", "الدار"),
 "word_khobz_mouna": ("ar-MA-MounaNeural", "خبز"),
 "word_khobz2_mouna": ("ar-MA-MounaNeural", "خُبْزْ."),
 "word_ma_mouna": ("ar-MA-MounaNeural", "ماء"),
 "word_ma2_mouna": ("ar-MA-MounaNeural", "مَاءْ."),
}
norm = lambda s: re.sub(r"[ً-ْـ،.؟!]", "", s).replace("أ","ا").replace("إ","ا").replace("ة","ه").replace("ى","ي")
async def gen(k, voice, text, rate):
    c = edge_tts.Communicate(text, voice, rate=rate)
    await c.save(str(OUT / f"{k}.mp3"))
model = WhisperModel("small", device="cpu", compute_type="int8")
res = {}
for k, (voice, text) in V.items():
    try: asyncio.run(gen(k, voice, text, "-4%"))
    except Exception as e: print("FAIL", k, e); continue
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(OUT / f"{k}.mp3"),"-f","f32le","-ac","1","-ar","16000","-"])
    segs, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32), language="ar", beam_size=5)
    tr = " ".join(s.text for s in segs).strip()
    sc = difflib.SequenceMatcher(None, norm(tr), norm(text)).ratio()
    res[k] = (round(sc, 2), tr); print(f"{k:22s} {sc:.2f} | {tr}")
(OUT / "report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
