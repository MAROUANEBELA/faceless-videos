# Faceless video pipeline

Each JSON file in `scripts/` describes videos (scenes: voice text, on-screen lines, image search). Pushing a script makes GitHub Actions render every new video and upload it to the `videos` release.

- Images: Pexels (free licence), then Cloudflare Workers AI FLUX as fallback.
- Voice: Edge TTS (free), Arabic voice `ar-SA-HamedNeural`.
- Music: synthesised in `pipeline/beat.py` (no copyright issues).
- Render: `pipeline/template.html` drawn frame by frame with Playwright, encoded with ffmpeg.

Secrets to add in Settings → Secrets and variables → Actions: `PEXELS_API_KEY`, `CF_ACCOUNT_ID`, `CF_API_TOKEN`.

Local test: `pip install -r requirements.txt && python -m playwright install chromium && python pipeline/make_video.py scripts/test.json`
