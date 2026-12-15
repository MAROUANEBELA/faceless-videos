"""Try open Darija TTS models (CPU) and transcribe with Whisper. Usage: python tts_darija.py piper|outetts"""
import sys, re, pathlib, subprocess, difflib, wave, traceback
import numpy as np
OUT = pathlib.Path("out_darija"); OUT.mkdir(exist_ok=True)
TEXTS = {
 "cta": "ياسمين تعلمات اليوم... وولدك؟ كتب لينا سميتو، ونعلموه حتى هو كلمات بسميتو.",
 "q": "ياسمين! كيفاش كنقولو دار بالفرنسية؟",
 "dar": "دار", "khobz": "خبز", "ma": "الما",
}
def norm(s): return re.sub(r"[ً-ْـ،.؟!…]", "", s).replace("أ","ا").replace("إ","ا").replace("ة","ه").replace("ى","ي")
def fix(t): return t.replace("ڭ","ق").replace("گ","ق").replace("ڤ","ف")
def tomp3(w, k):
    subprocess.run(["ffmpeg","-y","-v","error","-i",str(w),"-ac","1","-ar","24000",str(OUT/f"darija-{k}.mp3")],check=True)
def run_piper():
    from huggingface_hub import hf_hub_download, list_repo_files
    from piper import PiperVoice
    files = list_repo_files("maromoya/piper-darija"); print("FILES", files)
    onnx = [f for f in files if f.endswith("v2.onnx")] or [f for f in files if f.endswith(".onnx")]
    m = hf_hub_download("maromoya/piper-darija", onnx[0]); c = hf_hub_download("maromoya/piper-darija", onnx[0] + ".json")
    v = PiperVoice.load(m, config_path=c)
    for k, t in TEXTS.items():
        w = OUT / f"piper_{k}.wav"
        with wave.open(str(w), "wb") as f: v.synthesize_wav(fix(t), f)
        tomp3(w, f"piper_{k}")
def run_outetts():
    import outetts
    from huggingface_hub import hf_hub_download
    mp = hf_hub_download("KandirResearch/DarijaTTS-v0.1-500M", "unsloth.Q8_0.gguf")
    cfg = outetts.GGUFModelConfig_v2(model_path=mp, tokenizer_path="KandirResearch/DarijaTTS-v0.1-500M")
    itf = outetts.InterfaceGGUF(model_version="0.3", cfg=cfg)
    for k, t in TEXTS.items():
        o = itf.generate(config=outetts.GenerationConfig(text=fix(t), temperature=0.3, repetition_penalty=1.1, max_length=4096))
        import soundfile as sf
        w = OUT / f"outetts_{k}.wav"; a = o.audio; a = a.squeeze().cpu().numpy() if hasattr(a, "cpu") else np.asarray(a).squeeze()
        sf.write(str(w), a, int(o.sr)); tomp3(w, f"outetts_{k}")
def asr():
    from faster_whisper import WhisperModel
    m = WhisperModel("small", device="cpu", compute_type="int8")
    for p in sorted(OUT.glob("darija-*.mp3")):
        raw = subprocess.check_output(["ffmpeg","-v","error","-i",str(p),"-f","f32le","-ac","1","-ar","16000","-"])
        segs,_ = m.transcribe(np.frombuffer(raw, dtype=np.float32), language="ar", beam_size=5)
        tr = " ".join(s.text for s in segs).strip(); key = p.stem.split("_",1)[1]
        print(f"ASR {p.stem:24s} {difflib.SequenceMatcher(None,norm(tr),norm(TEXTS[key])).ratio():.2f} | {tr}")
if __name__ == "__main__":
    which = sys.argv[1]
    try: {"piper": run_piper, "outetts": run_outetts, "asr": asr}[which]()
    except Exception: traceback.print_exc(); sys.exit(0)
