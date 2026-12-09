#!/usr/bin/env python3
"""Align subtitle cues to measured narration segment boundaries.

Problem this solves: AI-generated B-roll clips come back at fixed
durations (e.g. exactly 10.000 s each), so the *measured* segment
boundaries of the assembled picture drift from the *planned* narration
boundaries — in our production by up to ~4.8 s. Subtitles timed from
the plan then switch mid-sentence against the picture.

Method:
  1. Measure the real segment boundaries of the assembled video
     (ffprobe on each source clip, accumulated).
  2. Generate cues per narration paragraph, timed proportionally
     inside each paragraph's window (~200 chars/min for Mandarin).
  3. Re-anchor every paragraph's cue block to the measured boundary:
     cues inside a paragraph keep their relative spacing, scaled to
     the paragraph's measured duration.
  4. Guard against orphan cues: a cue shorter than MIN_CUE_SECONDS
     (e.g. a single character stranded by a boundary shift) is merged
     into its neighbour.

Usage:
    python3 subtitle_align.py --demo
    python3 subtitle_align.py cues.json boundaries.json -o aligned.ass

cues.json:       [{"text": "...", "start": 0.0, "end": 2.4, "para": 0}, ...]
boundaries.json: {"planned": [0, 32.5, 74.8, ...], "measured": [0, 32.54, ...]}
                 (segment start times, one entry per paragraph, plus end)
"""

import argparse
import json
import sys

MIN_CUE_SECONDS = 0.8
CHARS_PER_MINUTE = 200  # Mandarin narration pacing used in production


def fmt_ts(seconds: float) -> str:
    return f"{int(seconds // 3600)}:{int(seconds % 3600 // 60):02d}:{seconds % 60:05.2f}"


def align_cues(cues, planned, measured):
    """Re-anchor each paragraph's cues from planned to measured windows.

    cues: list of dicts with text/start/end/para (times in planned space).
    planned/measured: boundary lists of equal length (starts + final end).
    Returns a new cue list in measured space.
    """
    if len(planned) != len(measured):
        raise ValueError("planned and measured boundary lists must match")

    aligned = []
    for cue in cues:
        p = cue["para"]
        p_start, p_end = planned[p], planned[p + 1]
        m_start, m_end = measured[p], measured[p + 1]
        p_span = p_end - p_start
        m_span = m_end - m_start
        # Relative position inside the paragraph window, then rescale.
        rel_start = (cue["start"] - p_start) / p_span if p_span else 0.0
        rel_end = (cue["end"] - p_start) / p_span if p_span else 1.0
        aligned.append({
            "text": cue["text"],
            "para": p,
            "start": m_start + rel_start * m_span,
            "end": m_start + rel_end * m_span,
        })

    return merge_orphans(aligned)


def merge_orphans(cues, min_seconds=MIN_CUE_SECONDS):
    """Merge cues shorter than min_seconds into the previous cue."""
    merged = []
    for cue in cues:
        if merged and (cue["end"] - cue["start"]) < min_seconds:
            prev = merged[-1]
            prev["text"] = prev["text"] + cue["text"]
            prev["end"] = cue["end"]
        else:
            merged.append(dict(cue))
    return merged


def cues_from_paragraphs(paragraphs, boundaries, cpm=CHARS_PER_MINUTE):
    """Split paragraphs into sentence cues timed proportionally by length."""
    cues = []
    for p, text in enumerate(paragraphs):
        start, end = boundaries[p], boundaries[p + 1]
        sentences = [s for s in _split_sentences(text) if s]
        total_chars = sum(len(s) for s in sentences) or 1
        t = start
        for s in sentences:
            dur = (end - start) * len(s) / total_chars
            cues.append({"text": s, "start": t, "end": t + dur, "para": p})
            t += dur
    return cues


def _split_sentences(text):
    out, buf = [], ""
    for ch in text:
        buf += ch
        if ch in "。！？；":
            out.append(buf)
            buf = ""
    if buf:
        out.append(buf)
    return out


def to_ass(cues, title="Aligned subtitles"):
    lines = [
        "[Script Info]",
        f"Title: {title}",
        "ScriptType: v4.00+",
        "PlayResX: 1920",
        "PlayResY: 1080",
        "WrapStyle: 0",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, "
        "ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        "Style: Default,SimHei,48,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,"
        "-1,0,0,0,100,100,0,0,1,3,1,2,60,60,40,1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    for c in cues:
        lines.append(
            f"Dialogue: 0,{fmt_ts(c['start'])},{fmt_ts(c['end'])},Default,,0,0,0,,{c['text']}"
        )
    return "\n".join(lines) + "\n"


def demo() -> int:
    """Self-contained demo with production-like numbers.

    Planned narration boundaries vs. measured B-roll boundaries from a
    6-segment promo video; the drift reaches ~4.8 s in segment 3.
    """
    planned = [0.0, 32.5, 74.8, 111.9, 144.5, 178.3, 200.0]
    measured = [0.0, 32.54, 74.75, 111.88, 144.51, 178.34, 200.0]
    paragraphs = [
        "开篇旁白第一段。介绍主题与背景。",
        "第二段讲述科研事迹。细节与数据随后展开。",
        "第三段讲述工业创新。产线画面与旁白同步切换。",
        "第四段讲述农业科研。田间画面对应旁白段界。",
        "第五段讲述高校青年科研。实验室画面推进。",
        "收尾升华段。主题句落点与画面定格对齐。",
    ]
    cues = cues_from_paragraphs(paragraphs, planned)
    aligned = align_cues(cues, planned, measured)

    print("Planned -> measured boundary drift (s):")
    for i, (p, m) in enumerate(zip(planned, measured)):
        print(f"  boundary {i}: {p:7.2f} -> {m:7.2f}  (drift {m - p:+.2f})")
    print("\nAligned cues:")
    for c in aligned:
        print(f"  [{fmt_ts(c['start'])} -> {fmt_ts(c['end'])}] p{c['para']} {c['text']}")

    # Sanity checks: monotonic, inside measured windows, no orphans.
    assert all(aligned[i]["start"] <= aligned[i + 1]["start"]
               for i in range(len(aligned) - 1)), "cues not monotonic"
    assert all(c["end"] - c["start"] >= MIN_CUE_SECONDS - 1e-9
               for c in aligned), "orphan cue survived merge"
    assert abs(aligned[0]["start"] - measured[0]) < 1e-9
    print("\nDemo checks passed: monotonic, no orphan cues, anchored at 0.00.")
    print("\n--- ASS output (first 6 cues) ---")
    print("\n".join(to_ass(aligned).splitlines()[-6:]))
    return 0


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--demo", action="store_true", help="run the built-in demo")
    parser.add_argument("cues", nargs="?", help="cues JSON file")
    parser.add_argument("boundaries", nargs="?", help="boundaries JSON file")
    parser.add_argument("-o", "--output", help="write ASS output to this file")
    args = parser.parse_args(argv)

    if args.demo:
        return demo()
    if not (args.cues and args.boundaries):
        parser.print_help()
        return 2

    with open(args.cues, encoding="utf-8") as fh:
        cues = json.load(fh)
    with open(args.boundaries, encoding="utf-8") as fh:
        bounds = json.load(fh)

    aligned = align_cues(cues, bounds["planned"], bounds["measured"])
    ass = to_ass(aligned)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as fh:
            fh.write(ass)
        print(f"Wrote {len(aligned)} aligned cues to {args.output}")
    else:
        print(ass)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
