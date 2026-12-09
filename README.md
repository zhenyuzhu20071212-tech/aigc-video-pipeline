# AIGC Video Pipeline

Tooling and notes from producing a 3-minute-20-second AIGC promotional video ("Innovation for Strength, Serving the North") with AI-generated shots and a digital-human presenter.

## Pipeline

1. **Shot generation** — 20 AI-generated clips (10s each, 1280x720, 24fps) across 6 segments, all composed with the visual focus on the left and a clean right third reserved for the presenter
2. **Digital human** — green-screen presenter clips keyed and composited on the right side for the full runtime
3. **Subtitles** — narration text timed proportionally (~200 chars/min), rendered as styled ASS subtitles and burned in
4. **BGM** — a synthesized warm pad bed (numpy) mixed under the voice, later swapped for licensed music
5. **Assembly & QA** — ffmpeg concat/re-encode, segment-boundary alignment checks, frame sampling to verify watermark, logos, and faces before delivery

## Scripts

- `make_subs_bgm.py` — generates the subtitle file and the BGM bed from the narration text and segment timings
- `blur_logo.py` — template-tracking blur used to remove a brand logo from a moving shot
- `build.sh` — the ffmpeg assembly script (keying, overlay, subtitles, watermark, mix)
- `qa-checklist.md` — the frame-sampling QA checklist run on every final encode

## Lessons learned

- Generated clips come back at fixed 10s durations regardless of the requested length — plan segment boundaries around measured durations, not requested ones
- Verify compliance items (watermark, logos, faces) by sampling frames from the final encode, never from the build log
- Keep a counting-placeholder voice track so the picture can be locked before the real dub is recorded


## Subtitle alignment

`subtitle_align.py` re-anchors subtitle cues to measured narration segment boundaries and merges orphan cues under 0.8s; run with `--demo` for the production-data walkthrough.
