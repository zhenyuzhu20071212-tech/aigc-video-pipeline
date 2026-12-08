import re
import numpy as np

paras = [
 ("开篇", "白山松水，沃土吉林。在这片辽阔的黑土地上，一代代建设者扎根北疆，默默耕耘，践行着“创新图强、兴北报国”的精神。吉林，是东北振兴的关键阵地，也是无数科研人、产业人、青年学子追逐报国理想的热土。今天，我们一同讲述这片土地上，创新不息、矢志报国的吉林故事。"),
 ("黄大年事迹", "提起吉林的报国故事，我们一定会想起黄大年教授。他放弃海外优渥条件，毅然回到吉林大学，投身深地探测科研事业。心有大我，至诚报国，是他一生的写照。他争分夺秒带领团队攻坚克难，填补国内多项技术空白，把全部心血和生命献给祖国的科研事业。黄大年的精神，深深扎根在吉大校园，感召着一届又一届吉林学子，把个人理想融入国家需要。"),
 ("一汽工业创新", "工业振兴，是吉林创新图强的重要底色。中国一汽扎根吉林七十余载，从自力更生造出第一辆国产汽车，到如今持续攻坚自主核心技术，不断突破技术壁垒，坚持自主研发、守正创新。一代代汽车人埋头苦干，锻造民族汽车工业，以硬核创新助力制造业升级，为东北老工业基地焕发新生注入源源不断的动力。"),
 ("黑土地农业科研", "黑土地是我国宝贵的“耕地大熊猫”。吉林作为粮食大省，无数农业科研工作者常年扎根田野，守护黑土地肥力，研发优良作物品种，探索绿色高效耕作技术。他们以科技创新守护大国粮仓，稳住粮食安全底线，把论文写在吉林的大地上，用科研成果筑牢国家粮食安全防线。"),
 ("高校青年科研", "不止科研前辈与产业先锋，吉林各大高校里，一批批青年科研力量也在接续奋进。吉林大学等省内高校，在装备制造、新材料、农业、地质等多个领域持续攻关。青年学子们立足专业，积极参与科创项目，把课堂所学转化为创新力量，主动扛起时代责任，立志以所学所长服务东北振兴。"),
 ("升华收尾", "白山为证，松水为鉴。从黄大年式的科研先驱，到坚守一线的产业工人、田间科研人员，再到奋勇争先的青年学子，吉林大地上的奋斗者，有着共同的信念：创新图强，兴北报国。"),
]

def han(s): return len(re.findall(r'[\u4e00-\u9fff]', s))

def split_lines(text, maxhan=20):
    parts = re.findall(r'[^，。；：、]+[，。；：、]?', text)
    lines, cur = [], ""
    for p in parts:
        if han(cur) + han(p) <= maxhan:
            cur += p
        else:
            if cur: lines.append(cur)
            while han(p) > maxhan:
                cut = 0; cnt = 0
                for i, ch in enumerate(p):
                    if '\u4e00' <= ch <= '\u9fff': cnt += 1
                    if cnt == maxhan: cut = i + 1; break
                lines.append(p[:cut]); p = p[cut:]
            cur = p
    if cur: lines.append(cur)
    return [l.strip() for l in lines if l.strip()]

all_lines = []
for i, (name, t) in enumerate(paras):
    for l in split_lines(t):
        all_lines.append((i, l))

total_han = sum(han(l) for _, l in all_lines)
start, end = 0.5, 199.0
span = end - start
events = []
t = start
para_bounds = {}
for pi, l in all_lines:
    dur = span * han(l) / total_han
    events.append((t, t + dur, pi, l))
    if pi not in para_bounds: para_bounds[pi] = [t, t + dur]
    else: para_bounds[pi][1] = t + dur
    t += dur

def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60
    return f"{h}:{m:02d}:{s:05.2f}"

def mmss(x):
    return f"{int(x//60):02d}:{x%60:05.2f}"

ass = []
ass.append("[Script Info]")
ass.append("ScriptType: v4.00+")
ass.append("PlayResX: 1920")
ass.append("PlayResY: 1080")
ass.append("WrapStyle: 2")
ass.append("")
ass.append("[V4+ Styles]")
ass.append("Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding")
ass.append("Style: Sub,Noto Sans CJK SC,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,2.5,1,2,240,480,54,1")
ass.append("")
ass.append("[Events]")
ass.append("Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text")
for s, e, pi, l in events:
    ass.append(f"Dialogue: 0,{ts(s)},{ts(e)},Sub,,0,0,0,,{l}")
open("/home/hatch/workspace/jida_build/subs.ass", "w", encoding="utf-8").write("\n".join(ass) + "\n")

sr = 48000; dur = 203.0; N = int(sr * dur)
chords = [
 [130.81, 164.81, 196.00, 246.94],
 [110.00, 130.81, 164.81, 196.00],
 [87.31, 110.00, 130.81, 164.81],
 [98.00, 123.47, 146.83, 196.00],
]
seg = 10.0; xf = 2.5
out = np.zeros((N, 2), dtype=np.float64)
for ci in range(int(dur // seg) + 1):
    chord = chords[ci % len(chords)]
    s0 = int(ci * seg * sr); s1 = min(N, int((ci + 1) * seg * sr) + int(xf * sr))
    if s0 >= N: break
    tt = np.arange(s1 - s0) / sr
    env = np.ones_like(tt)
    a = int(xf * sr)
    env[:a] = np.linspace(0, 1, a) ** 1.5
    env[-a:] = np.linspace(1, 0, a) ** 1.5
    sig = np.zeros_like(tt)
    for f in chord:
        sig += np.sin(2 * np.pi * f * tt) + 0.35 * np.sin(2 * np.pi * f * 2 * tt) + 0.12 * np.sin(2 * np.pi * f * 3 * tt)
    sig *= env * (0.85 + 0.15 * np.sin(2 * np.pi * 0.07 * tt))
    out[s0:s1, 0] += sig
    out[s0:s1, 1] += sig * 0.96
out /= np.max(np.abs(out))
fade_in = int(3 * sr); fade_out = int(6 * sr)
out[:fade_in] *= np.linspace(0, 1, fade_in)[:, None]
out[-fade_out:] *= np.linspace(1, 0, fade_out)[:, None]
out *= 10 ** (-16 / 20)
pcm = (out * 32767).astype(np.int16)
import wave
with wave.open("/home/hatch/workspace/jida_build/bgm.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(pcm.tobytes())
print("lines", len(events), "total_han", total_han)
for i, (name, t) in enumerate(paras):
    s, e = para_bounds[i]
    print(name, mmss(s), mmss(e), han(t))
