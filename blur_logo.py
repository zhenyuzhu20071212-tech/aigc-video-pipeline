#!/usr/bin/env python3
"""Track the Apple logo in S05-1 and blur it frame by frame.
Template NCC (FFT) with local search window + multi-scale, trajectory smoothing,
feathered elliptical gaussian blur. Outputs processed shot + tracking report.
"""
import subprocess, sys, json
import numpy as np
from PIL import Image, ImageFilter, ImageDraw

SRC = "/home/hatch/workspace/your_files/吉大宣讲视频/S05-1-青年学生小组实验室研讨侧影.mp4"
OUT = "/home/hatch/workspace/jida_build/preview_v4/S05-1-logo-blurred.mp4"
W, H, FPS = 1280, 720, 24
NFRAMES = 240  # 10s

def read_frames():
    cmd = ["ffmpeg", "-v", "error", "-i", SRC, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE)
    frames = []
    sz = W * H * 3
    while True:
        buf = p.stdout.read(sz)
        if len(buf) < sz:
            break
        frames.append(np.frombuffer(buf, np.uint8).reshape(H, W, 3).copy())
    p.wait()
    return frames

def gray(f):
    return f.astype(np.float64) @ np.array([0.299, 0.587, 0.114])

def ncc_map(img, tpl):
    """Normalized cross-correlation map of tpl over img (both float gray)."""
    th, tw = tpl.shape
    ih, iw = img.shape
    # FFT correlation
    fh, fw = ih + th, iw + tw
    FI = np.fft.rfft2(img, (fh, fw))
    FT = np.fft.rfft2(tpl[::-1, ::-1], (fh, fw))
    corr = np.fft.irfft2(FI * FT, (fh, fw))[th - 1:ih, tw - 1:iw]
    # local sums via integral image
    def integ(a):
        return np.pad(a.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    S = integ(img); S2 = integ(img * img)
    n = th * tw
    s = S[th:, tw:] - S[:-th, tw:] - S[th:, :-tw] + S[:-th, :-tw]
    s2 = S2[th:, tw:] - S2[:-th, tw:] - S2[th:, :-tw] + S2[:-th, :-tw]
    tmean = tpl.mean()
    tstd = tpl.std() * np.sqrt(n)
    numer = corr - s * tmean
    denom = np.sqrt(np.maximum(s2 - s * s / n, 1e-9)) * tstd
    return numer / np.maximum(denom, 1e-9)

frames = read_frames()
print("frames:", len(frames), flush=True)
grays = [gray(f) for f in frames]

# template from t=4.0s frame (index 96), logo center ~(597,608), size 24x30
tpl_frame = grays[96]
cx0, cy0 = 597, 608
tpl = tpl_frame[cy0 - 15:cy0 + 15, cx0 - 12:cx0 + 12].copy()
Image.fromarray(tpl.astype(np.uint8)).save("/home/hatch/workspace/jida_build/preview_v4/logo_template.png")

scales = [0.65, 0.8, 0.95, 1.1, 1.3, 1.55, 1.85, 2.2, 2.6]
def scaled_tpl(s):
    im = Image.fromarray(tpl.astype(np.uint8)).resize(
        (max(4, round(24 * s)), max(4, round(30 * s))), Image.BILINEAR)
    return np.asarray(im, dtype=np.float64)

tpls = {s: scaled_tpl(s) for s in scales}

tracks = []  # (cx, cy, scale, score)
prev = None
for i, g in enumerate(grays):
    best = None
    if prev is None:
        # global search in ROI
        roi = g[380:720, 250:1050]
        ox, oy = 250, 380
        cand_scales = scales
    else:
        pcx, pcy, ps = prev
        x0 = max(0, int(pcx - 90)); x1 = min(W, int(pcx + 90))
        y0 = max(0, int(pcy - 90)); y1 = min(H, int(pcy + 90))
        roi = g[y0:y1, x0:x1]
        ox, oy = x0, y0
        cand_scales = [s for s in scales if 0.7 * ps <= s <= 1.45 * ps] or scales
    for s in cand_scales:
        t = tpls[s]
        if roi.shape[0] < t.shape[0] or roi.shape[1] < t.shape[1]:
            continue
        m = ncc_map(roi, t)
        j = int(np.argmax(m))
        yy, xx = divmod(j, m.shape[1])
        score = float(m[yy, xx])
        cx = ox + xx + t.shape[1] / 2
        cy = oy + yy + t.shape[0] / 2
        if best is None or score > best[3]:
            best = (cx, cy, s, score)
    tracks.append(best)
    prev = best[:3]
    if i % 48 == 0:
        print(i, [round(v, 2) for v in best], flush=True)

# smooth trajectory (median filter width 5 on cx, cy; scale median width 9)
def medfilt(a, k):
    a = np.array(a, float); out = a.copy(); h = k // 2
    for i in range(len(a)):
        out[i] = np.median(a[max(0, i - h):i + h + 1])
    return out

cxs = medfilt([t[0] for t in tracks], 5)
cys = medfilt([t[1] for t in tracks], 5)
scs = medfilt([t[2] for t in tracks], 9)
scores = [t[3] for t in tracks]
print("score min/med:", round(min(scores), 3), round(float(np.median(scores)), 3))

report = [{"frame": i, "t": round(i / FPS, 3), "cx": round(float(cxs[i]), 1),
           "cy": round(float(cys[i]), 1), "scale": round(float(scs[i]), 2),
           "score": round(float(scores[i]), 3)} for i in range(len(frames))]
json.dump(report, open("/home/hatch/workspace/jida_build/preview_v4/logo_track.json", "w"), indent=1)

# blur pass
enc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-pix_fmt", "yuv420p", OUT],
    stdin=subprocess.PIPE)

for i, f in enumerate(frames):
    im = Image.fromarray(f)
    cx, cy, s = float(cxs[i]), float(cys[i]), float(scs[i])
    rx, ry = 20 * s + 6, 25 * s + 6
    x0, y0 = int(cx - rx * 2), int(cy - ry * 2)
    x1, y1 = int(cx + rx * 2), int(cy + ry * 2)
    x0c, y0c = max(0, x0), max(0, y0)
    x1c, y1c = min(W, x1), min(H, y1)
    patch = im.crop((x0c, y0c, x1c, y1c)).filter(ImageFilter.GaussianBlur(radius=7))
    mask = Image.new("L", (x1c - x0c, y1c - y0c), 0)
    d = ImageDraw.Draw(mask)
    d.ellipse([cx - rx - x0c, cy - ry - y0c, cx + rx - x0c, cy + ry - y0c], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=4))
    im.paste(patch, (x0c, y0c), mask)
    enc.stdin.write(np.asarray(im, np.uint8).tobytes())
enc.stdin.close(); enc.wait()
print("done", OUT)
