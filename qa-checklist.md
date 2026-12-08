# QA checklist (run on the final encode, not the build log)

Every version of the film is verified by sampling frames from the
finished file before delivery:

- [ ] Segment switch points match narration boundaries
      (32.54s / 74.75s / 111.88s / 144.51s / 178.34s)
- [ ] Digital-human presenter visible on the right for the full
      00:00-03:20 runtime, never covering the main subject
- [ ] Subtitles: white Heiti, bottom-centred, in sync with narration,
      no single-character orphan lines
- [ ] "Contains AI-generated digital human" watermark present in the
      bottom-right corner from 00:00 through the end card
- [ ] No readable school name on building signage (opening segment)
- [ ] No car logos, brand marks or readable text (industry segment)
- [ ] No front-facing faces in the agriculture segment (backs and
      distant silhouettes only)
- [ ] No real-person portraits anywhere; presenter is an original
      AI digital human
- [ ] Laptop brand logo tracking-blurred (youth research segment)
- [ ] Audio: narration placeholder clear, BGM below voice,
      integrated loudness about -16 LUFS, true peak <= -1.5 dB
- [ ] End card: 3s static freeze, team credits complete, watermark
      still visible

This checklist caught two real defects during production: a version
whose watermark was missing from the body of the film (caught by frame
sampling, re-rendered), and subtitle/segment drift of up to 4.8s
(fixed by micro-adjusting segment durations).
