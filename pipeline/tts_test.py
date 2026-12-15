"""Compare Arabic TTS variants: generate mp3, transcribe with Whisper, print intelligibility score."""
import asyncio, subprocess, numpy as np, re, sys, pathlib, difflib, json
import edge_tts
from faster_whisper import WhisperModel
OUT = pathlib.Path("out_tts"); OUT.mkdir(exist_ok=True)
CTA_D = "كتب سمية وليدك ولا بنتك فالكومونتير، وتوصل بفيديو فيه كلمات مخصصة ليه بسميتو."
CTA_M = "اكتب اسم ابنك أو ابنتك في التعليق، وستصلك فيديو فيه كلمات مخصصة له باسمه."
CTA_H = "اكتب اسم ابنك ولا بنتك فالتعليق، وغادي توصلك فيديو فيه كلمات مخصصة ليه باسمو."
CTA_T = "اِكْتُبْ اِسْمَ اِبْنِكَ أَوْ اِبْنَتِكَ فِي التَّعْلِيقِ، وَسَتَصِلُكَ فِيدْيُو فِيهِ كَلِمَاتٌ مُخَصَّصَةٌ لَهُ بِاسْمِهِ."
M="ar-MA-MounaNeural"
V = {
 "h1": (M, "اكتب اسم ابنك ولا بنتك فالتعليق، وغادي توصلك فيديو فيه كلمات مخصصة ليه باسمو.", "-4%"),
 "h2_slow": (M, "اكتب اسم ابنك ولا بنتك فالتعليق، وغادي توصلك فيديو فيه كلمات مخصصة ليه باسمو.", "-12%"),
 "h3_kom": (M, "كتب سمية وليدك ولا بنتك في الكومونتير، وغادي توصلك فيديو فيه كلمات مخصصة ليه باسمو.", "-4%"),
 "h4_split": (M, "اكتب اسم ابنك ولا بنتك في التعليق. وغادي توصلك فيديو فيه كلمات مخصصة ليه، باسمو.", "-4%"),
 "dar_a": (M, "دَارْ.", "-4%"), "dar_b": (M, "دار.", "-4%"), "dar_c": (M, "دَارْ", "-4%"), "dar_d": (M, "الدَّارْ.", "-4%"),
 "khobz_a": (M, "خبز", "-4%"), "khobz_b": (M, "خبز.", "-4%"), "khobz_c": (M, "الخبز.", "-4%"),
 "ma_a": (M, "الماء", "-4%"), "ma_b": (M, "الما", "-4%"), "ma_c": (M, "ماء.", "-4%"), "ma_d": (M, "الماءْ.", "-4%"), "ma_e": (M, "مَاءْ", "-4%"), "ma_f": (M, "ماي", "-4%"),
}
norm = lambda s: re.sub(r"[ً-ْـ،.؟!]", "", s).replace("أ","ا").replace("إ","ا").replace("ة","ه").replace("ى","ي")
async def gen(k, voice, text, rate):
    c = edge_tts.Communicate(text, voice, rate=rate)
    await c.save(str(OUT / f"{k}.mp3"))
model = WhisperModel("small", device="cpu", compute_type="int8")
res = {}
for k, (voice, text, rate) in V.items():
    try: asyncio.run(gen(k, voice, text, rate))
    except Exception as e: print("FAIL", k, e); continue
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(OUT / f"{k}.mp3"),"-f","f32le","-ac","1","-ar","16000","-"])
    segs, _ = model.transcribe(np.frombuffer(raw, dtype=np.float32), language="ar", beam_size=5)
    tr = " ".join(s.text for s in segs).strip()
    sc = difflib.SequenceMatcher(None, norm(tr), norm(text)).ratio()
    res[k] = (round(sc, 2), tr); print(f"{k:22s} {sc:.2f} | {tr}")
(OUT / "report.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
