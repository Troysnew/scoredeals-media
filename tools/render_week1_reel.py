#!/usr/bin/env python3
"""ScoreDeals "X, Scored" Reel renderer (Jan 2 "Week 1 of 2027, forecast by Recon").

Usage: python3 render.py BRAND_REPO OUT_DIR [--frames t1,t2,...]
Builds 1080x1920 30 fps H.264 (veryfast) + AAC with an original synth beat.
Mechanic: a 5-day weather-style forecast strip (MON to FRI). Each card is one workday;
its forecast icon flips in (storm/rain/cloud on the low Scores, sun on Friday).
Recon Scores each. Optional voiceover segments via the VO env var (see audio()).
"""
import math, os, random, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BRAND = sys.argv[1]
OUT = sys.argv[2]
FRAMES_ONLY = None
if len(sys.argv) > 4 and sys.argv[3] == "--frames":
    FRAMES_ONLY = [float(x) for x in sys.argv[4].split(",")]
os.makedirs(OUT, exist_ok=True)
W, H, FPS = 1080, 1920, 30
DUR = 30.0
# Timeline set from the voiceover take (Luke, eleven_v4, 1.2x, silence-split).
VO_DIR = os.environ.get("VO_DIR", "")
import json
_TL = json.load(open(os.environ["TIMELINE"]))
VO_AT = _TL["VO_AT"]; DUR = _TL["DUR"]
ASK_T, END_T = VO_AT[6], VO_AT[7]
NAVY = (11, 45, 107); LIME = (183, 255, 0); SKY = (110, 193, 255); WHITE = (255, 255, 255)
DEEP = (4, 29, 73)
SAFE_X, SAFE_Y = 930, 1520
F800 = os.path.join(BRAND, "assets/og/poppins-latin-800-normal.woff")
F700 = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
_fc = {}
def font(sz, w=800):
    k = (sz, w)
    if k not in _fc:
        _fc[k] = ImageFont.truetype(F800 if w == 800 else F700, sz)
    return _fc[k]

MASCOT = os.path.join(BRAND, "docs/brand/originals/mascot")
def load_png(name, h):
    im = Image.open(os.path.join(MASCOT, name)).convert("RGBA")
    bb = im.getbbox(); im = im.crop(bb)
    r = h / im.height
    im = im.resize((int(im.width * r), h), Image.LANCZOS)
    # thin white outline + drop shadow
    a = im.split()[3]
    pad = 30
    big = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    A = Image.new("L", big.size, 0); A.paste(a, (pad, pad))
    outline = A.filter(ImageFilter.MaxFilter(7))
    shadow = A.filter(ImageFilter.GaussianBlur(12)).point(lambda v: int(v * 0.55))
    out = Image.new("RGBA", big.size, (0, 0, 0, 0))
    sh = Image.new("RGBA", big.size, (0, 0, 0, 255)); sh.putalpha(shadow)
    out.alpha_composite(sh, (6, 14))
    wl = Image.new("RGBA", big.size, WHITE + (255,)); wl.putalpha(outline)
    out.alpha_composite(wl)
    out.alpha_composite(im, (pad, pad))
    return out

TAGS = os.path.join(BRAND, "public/score-tags")
def svg(path, w):
    png = os.path.join(OUT, os.path.basename(path) + f".{w}.png")
    if not os.path.exists(png):
        subprocess.run(["rsvg-convert", "-w", str(w), "-o", png, path], check=True)
    return Image.open(png).convert("RGBA")

BANDS = [(9, "insane", "Insane Deal", NAVY), (8, "great", "Great Deal", WHITE), (6, "solid", "Solid Deal", NAVY),
         (4, "good", "Good Deal", NAVY), (0, "decent", "Decent Deal", NAVY)]
TAG_W = 330
def score_tag(score):
    mn, tier, label, ink = next(b for b in BANDS if score >= b[0])
    tag = svg(os.path.join(TAGS, f"tag-{tier}.svg"), TAG_W).copy()
    d = ImageDraw.Draw(tag)
    x0, y0 = int(TAG_W * 0.15), int(tag.height * 0.20)
    nf = font(int(TAG_W * 0.25)); df = font(int(TAG_W * 0.25 * 0.45)); wf = font(int(TAG_W * 0.08))
    num = str(score)
    d.text((x0, y0), num, font=nf, fill=ink, anchor="lt")
    nw = d.textlength(num, font=nf)
    d.text((x0 + nw + 2, y0 + int(TAG_W * 0.25 * 0.52)), "/10", font=df, fill=ink, anchor="lt")
    sx = x0; sy = y0 + int(TAG_W * 0.25) + 12
    for ch in "SCORE":
        d.text((sx, sy), ch, font=wf, fill=ink, anchor="lt"); sx += d.textlength(ch, font=wf) + TAG_W * 0.08 * 0.12
    return tag, label

# ---------- background ----------
def make_bg():
    bg = Image.new("RGB", (W, H), NAVY)
    glow = Image.new("L", (W, H), 0); g = ImageDraw.Draw(glow)
    g.ellipse((-200, 200, 1280, 1500), fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(220))
    sky = Image.new("RGB", (W, H), SKY)
    bg = Image.composite(sky, bg, glow.point(lambda v: int(v * 0.45)))
    d = ImageDraw.Draw(bg, "RGBA")
    rnd = random.Random(7)
    for i in range(11):  # faint price-tag outlines
        cx, cy = rnd.randint(40, 1040), rnd.randint(60, 1860)
        s = rnd.randint(60, 120); ang = rnd.uniform(-30, 30)
        pts = [(-s, -s * .45), (s * .55, -s * .45), (s, 0), (s * .55, s * .45), (-s, s * .45)]
        r = math.radians(ang)
        P = [(cx + x * math.cos(r) - y * math.sin(r), cy + x * math.sin(r) + y * math.cos(r)) for x, y in pts]
        d.line(P + [P[0]], fill=(255, 255, 255, 26), width=4)
        hx, hy = cx + (s * .55) * math.cos(r), cy + (s * .55) * math.sin(r)
        d.ellipse((hx - 9, hy - 9, hx + 9, hy + 9), outline=(255, 255, 255, 26), width=3)
    return bg.convert("RGBA")
BG = make_bg()

def lime_circle(r):
    s = int(r * 2.8)
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    gl = Image.new("L", (s, s), 0); ImageDraw.Draw(gl).ellipse((s/2 - r*1.15, s/2 - r*1.15, s/2 + r*1.15, s/2 + r*1.15), fill=170)
    gl = gl.filter(ImageFilter.GaussianBlur(r * 0.25))
    lay = Image.new("RGBA", (s, s), LIME + (0,)); lay.putalpha(gl)
    im.alpha_composite(lay)
    ImageDraw.Draw(im).ellipse((s/2 - r, s/2 - r, s/2 + r, s/2 + r), fill=LIME + (255,))
    return im
CIRC = lime_circle(230)
CIRC_HOOK = lime_circle(260)

# ---------- easing / helpers ----------
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def pop(u, dur=0.32):
    if u <= 0: return 0.0
    x = clamp(u / dur)
    return 1 + 0.12 * math.sin(math.pi * x) * (1 - x) * 2.2 if x < 1 else 1.0
def popscale(u, dur=0.32):
    if u <= 0: return 0.0
    x = clamp(u / dur)
    return (0.55 + 0.45 * ease_out(x)) + 0.1 * math.sin(math.pi * x)

BOXES = []  # every text box drawn, for the safe-area check
def paste_center(frame, im, cx, cy, scale=1.0, alpha=1.0, rot=0.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if scale != 1.0:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    if rot: im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
    if alpha < 1:
        a = im.split()[3].point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    frame.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def text_img(s, sz, color, w=800, maxw=820):
    f = font(sz, w)
    while f.getlength(s) > maxw and sz > 30:
        sz -= 2; f = font(sz, w)
    bb = f.getbbox(s)
    im = Image.new("RGBA", (int(f.getlength(s)) + 8, bb[3] + 10), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((4, 0), s, font=f, fill=color)
    return im

def shadowed(im, off=5, blur=6, op=0.5):
    pad = 16
    out = Image.new("RGBA", (im.width + 2*pad, im.height + 2*pad), (0, 0, 0, 0))
    a = Image.new("L", out.size, 0); a.paste(im.split()[3], (pad, pad))
    a = a.filter(ImageFilter.GaussianBlur(blur)).point(lambda v: int(v * op))
    sh = Image.new("RGBA", out.size, (0, 0, 0, 255)); sh.putalpha(a)
    out.alpha_composite(sh, (0, off)); out.alpha_composite(im, (pad, pad))
    return out

def pill(s, sz, fg, bg, padx=34, pady=16, maxw=820):
    t = text_img(s, sz, fg, maxw=maxw - 2*padx)
    im = Image.new("RGBA", (t.width + 2*padx, t.height + 2*pady), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=im.height // 2, fill=bg)
    im.alpha_composite(t, (padx, pady - 2))
    return im

def put_text(frame, im, cx, cy, u, dur=0.3, shadow=True):
    s = popscale(u, dur)
    if s <= 0: return
    if shadow: im = shadowed(im)
    w, h = im.width * s, im.height * s
    BOXES.append((cx - w/2, cy - h/2, cx + w/2, cy + h/2))
    paste_center(frame, im, cx, cy, s)

# ---------- content ----------
C = _TL["CUES"]
MOMENTS = [
    dict(t=VO_AT[1], day="MON", what="The 5 AM alarm.", real="Snoozed it into next week.", wx="storm", score=2, pose="recon-hibernation.png"),
    dict(t=VO_AT[2], day="TUE", what="The gym bag.", real="Rode in the car all day.", wx="cloud", score=4, pose="raccoon-looking.png"),
    dict(t=VO_AT[3], day="WED", what="Meal prep.", real="Became one sad salad.", wx="rain", score=3, pose="recon-empty-pawed.png"),
    dict(t=VO_AT[4], day="THU", what="Your new password.", real="Remembered it on try four.", wx="partly", score=6, pose="raccoon-main.png"),
    dict(t=VO_AT[5], day="FRI", what="The first weekend of 2027.", real="Clear skies.", wx="sun", score=10, pose="raccoon-deal-win.png", best=True),
]
for _i, _m in enumerate(MOMENTS):
    _m["wu"], _m["ru"], _m["su"] = C[_i]
POSES = {}
def pose(name, h=470):
    k = (name, h)
    if k not in POSES: POSES[k] = load_png(name, h)
    return POSES[k]
TAGCACHE = {}

CX0, CX1, CY0, CY1 = 90, 900, 905, 1225
def card_img():
    im = Image.new("RGBA", (CX1 - CX0 + 40, CY1 - CY0 + 40), (0, 0, 0, 0))
    a = Image.new("L", im.size, 0); ImageDraw.Draw(a).rounded_rectangle((20, 26, im.width - 20, im.height - 14), 34, fill=140)
    a = a.filter(ImageFilter.GaussianBlur(10)); sh = Image.new("RGBA", im.size, (0, 0, 0, 255)); sh.putalpha(a)
    im.alpha_composite(sh)
    ImageDraw.Draw(im).rounded_rectangle((20, 20, im.width - 20, im.height - 20), 34, fill=WHITE)
    return im
CARD = card_img()

ICONS = {}
def wx_icon(kind, sz=96):
    k = (kind, sz)
    if k in ICONS: return ICONS[k]
    S = sz * 3
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    YEL = (255, 196, 30); CL = SKY; DK = (88, 110, 150)
    def sun(cx, cy, r):
        for i in range(8):
            a_ = i * math.pi / 4
            d.line((cx + r*1.25*math.cos(a_), cy + r*1.25*math.sin(a_), cx + r*1.6*math.cos(a_), cy + r*1.6*math.sin(a_)), fill=YEL, width=int(S*0.05))
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=YEL)
    def cloud(cx, cy, w, col):
        d.ellipse((cx - w*0.5, cy - w*0.2, cx - w*0.05, cy + w*0.25), fill=col)
        d.ellipse((cx - w*0.25, cy - w*0.42, cx + w*0.22, cy + w*0.08), fill=col)
        d.ellipse((cx + 0.0, cy - w*0.25, cx + w*0.5, cy + w*0.25), fill=col)
        d.rounded_rectangle((cx - w*0.5, cy, cx + w*0.5, cy + w*0.25), radius=int(w*0.12), fill=col)
    c = S / 2
    if kind == "sun": sun(c, c, S*0.22)
    elif kind == "partly": sun(c + S*0.12, c - S*0.12, S*0.15); cloud(c - S*0.04, c + S*0.08, S*0.62, CL)
    elif kind == "cloud": cloud(c, c, S*0.78, CL)
    elif kind == "rain":
        cloud(c, c - S*0.12, S*0.72, DK)
        for i in range(4):
            x = c - S*0.24 + i * S*0.16
            d.line((x, c + S*0.2, x - S*0.05, c + S*0.36), fill=SKY, width=int(S*0.05))
    elif kind == "storm":
        cloud(c, c - S*0.14, S*0.74, DK)
        d.polygon([(c + S*0.02, c + S*0.08), (c - S*0.12, c + S*0.26), (c - S*0.01, c + S*0.26), (c - S*0.08, c + S*0.44), (c + S*0.12, c + S*0.2), (c + S*0.01, c + S*0.2)], fill=YEL)
    im = im.resize((sz, sz), Image.LANCZOS); ICONS[k] = im
    return im

STRIP_Y = 800; BOX_W, BOX_H, GAP = 150, 132, 15
def forecast(frame, idx, u, final=False):
    """5-day forecast strip. Past days keep their icon, today's flips in, future days show '?'."""
    x0 = 470 - (5 * BOX_W + 4 * GAP) / 2
    ov = Image.new("RGBA", frame.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
    fills = []
    for j, m in enumerate(MOMENTS):
        bx = x0 + j * (BOX_W + GAP); by = STRIP_Y - BOX_H / 2
        cur = (j == idx) and not final
        if j < idx or final or (cur and u > 0.9):
            fill = (255, 255, 255, 235) if not (m.get("best") and (final or j == idx)) else LIME + (255,)
        else:
            fill = (255, 255, 255, 40)
        fills.append(fill)
        od.rounded_rectangle((bx, by, bx + BOX_W, by + BOX_H), 22, fill=fill, outline=(LIME if cur else WHITE), width=6 if cur else 2)
    frame.alpha_composite(ov)
    d = ImageDraw.Draw(frame)
    for j, m in enumerate(MOMENTS):
        bx = x0 + j * (BOX_W + GAP); by = STRIP_Y - BOX_H / 2
        cur = (j == idx) and not final
        fill = fills[j]
        dl = font(30)
        d.text((bx + BOX_W / 2, by + 22), m["day"], font=dl, fill=NAVY if fill[3] > 100 else WHITE, anchor="mm")
        if j < idx or final:
            ic = wx_icon(m["wx"]); frame.alpha_composite(ic, (int(bx + BOX_W/2 - ic.width/2), int(by + 36)))
        elif cur:
            k = popscale(u - 0.9, 0.3)
            if k > 0:
                ic = wx_icon(m["wx"]); paste_center(frame, ic, bx + BOX_W/2, by + 36 + ic.height/2, k)
            else:
                d.text((bx + BOX_W/2, by + 82), "?", font=font(56), fill=WHITE, anchor="mm")
        else:
            d.text((bx + BOX_W/2, by + 82), "?", font=font(56), fill=WHITE, anchor="mm")
    BOXES.append((x0, STRIP_Y - BOX_H/2, x0 + 5*BOX_W + 4*GAP, STRIP_Y + BOX_H/2))

def header(frame, s, u, best=False):
    p = pill(s, 40, NAVY, LIME if best else SKY)
    put_text(frame, p, 470, 150, u)

STAMPS = {}
def stamp_img(v):
    t = text_img(v, 50, NAVY)
    im = Image.new("RGBA", (t.width + 60, t.height + 26), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 16, fill=LIME if v == "KEEP" else SKY, outline=NAVY, width=5)
    im.alpha_composite(t, (30, 10))
    return im

def draw_moment(frame, m, idx, u, glob_t):
    best = m.get("best")
    header(frame, ("THE BEST ONE \u00b7 5 OF 5" if best else f"WEEK 1 FORECAST \u00b7 {idx+1} OF 5"), u, best)
    if u > 0:
        k = ease_out(u / 0.35)
        paste_center(frame, CARD, (CX0 + CX1) / 2 + 900 * (1 - k), (CY0 + CY1) / 2)
    lab = text_img({"MON": "MONDAY", "TUE": "TUESDAY", "WED": "WEDNESDAY", "THU": "THURSDAY", "FRI": "FRIDAY"}[m["day"]], 38, SKY)
    put_text(frame, lab, 495, 965, u - 0.15, shadow=False)
    t1 = text_img(m["what"], 56, NAVY, maxw=740)
    put_text(frame, t1, 495, 1050, u - max(0.3, m["wu"] - 0.1), shadow=False)
    t2 = text_img(m["real"], 44, (62, 92, 143), w=700, maxw=760)
    put_text(frame, t2, 495, 1145, u - (m["ru"] - 0.1), shadow=False)
    cs = popscale(u, 0.3)
    paste_center(frame, CIRC, 470, 470, cs * 0.85)
    bob = 6 * math.sin(glob_t * 3.2)
    paste_center(frame, pose(m["pose"], 400), 470, 470 + bob, popscale(u - 0.08, 0.32))
    forecast(frame, idx, u)
    if m["score"] not in TAGCACHE: TAGCACHE[m["score"]] = score_tag(m["score"])
    tag, label = TAGCACHE[m["score"]]
    us = u - m["su"]
    if us > 0:
        k = ease_out(us / 0.3)
        tx = -200 + (90 + TAG_W / 2 + 200) * k
        paste_center(frame, tag, tx, 1385, popscale(us, 0.3))
        BOXES.append((tx - TAG_W/2, 1385 - 100, tx + TAG_W/2, 1385 + 100))
        lab = text_img(label, 58, LIME if best else WHITE)
        put_text(frame, lab, 90 + TAG_W + 30 + lab.width / 2, 1385, us - 0.12)

def confetti(frame, u, seed=3):
    if u <= 0 or u > 2.2: return
    d = ImageDraw.Draw(frame)
    rnd = random.Random(seed)
    for i in range(70):
        x0 = rnd.uniform(40, 1040); vy = rnd.uniform(380, 700); vx = rnd.uniform(-80, 80)
        y = -40 + vy * u + rnd.uniform(-200, 0); x = x0 + vx * u + 20 * math.sin(u * 5 + i)
        if 880 < y < 1500 or (100 < y < 205 and 180 < x < 760): continue  # keep it out of text and the header pill
        if y > 1900: continue
        c = [LIME, SKY, WHITE][i % 3]
        s = rnd.uniform(9, 16); a = u * 6 + i
        d.polygon([(x + s * math.cos(a + k * math.pi / 2), y + s * 0.5 * math.sin(a + k * math.pi / 2)) for k in range(4)], fill=c)

def draw_hook(frame, u, t):
    put_text(frame, pill("WEEK 1 OF 2027, SCORED", 40, NAVY, SKY), 470, 150, u)
    paste_center(frame, CIRC_HOOK, 470, 540, popscale(u, 0.3))
    paste_center(frame, pose("recon-on-the-case.png", 470), 470, 550 + 6 * math.sin(t * 3.2), popscale(u - 0.1, 0.32))
    put_text(frame, text_img("Jan 4 to Jan 8.", 64, WHITE), 470, 900, u - 0.3)
    put_text(frame, text_img("The forecast.", 96, LIME), 470, 1015, u - 0.6)
    put_text(frame, text_img("Recon is taking notes. Early.", 56, WHITE), 470, 1130, u - 0.95)
    put_text(frame, text_img("Day by day, Scored 1 to 10.", 44, SKY), 470, 1225, u - 1.3)

def draw_ask(frame, u, t):
    put_text(frame, pill("YOUR TURN", 44, NAVY, LIME), 470, 150, u)
    paste_center(frame, CIRC, 470, 520, popscale(u, 0.3) * 0.9)
    paste_center(frame, pose("recon-stakeout.png", 440), 470, 520 + 6 * math.sin(t * 3.2), popscale(u - 0.08, 0.32))
    put_text(frame, text_img("Week 1.", 58, WHITE), 470, 800, u - 0.2)
    put_text(frame, text_img("Be honest:", 58, WHITE), 470, 870, u - 0.25)
    put_text(frame, text_img("ON TRACK", 104, LIME), 470, 975, u - 0.5)
    put_text(frame, text_img("or OFF TRACK?", 96, LIME), 470, 1080, u - 0.7)
    put_text(frame, text_img("Comment one.", 58, WHITE), 470, 1175, u - 1.0)
    put_text(frame, text_img("Recon\u2019s answer: Friday.", 48, SKY), 470, 1275, u - 1.4)

LOGO = None
def draw_end(frame, u, t):
    global LOGO
    if LOGO is None:
        LOGO = svg(os.path.join(BRAND, "public/brand/scoredeals-logo-dark.svg"), 640)
    put_text(frame, LOGO, 470, 150, u, shadow=False)
    paste_center(frame, CIRC, 470, 520, popscale(u - 0.1, 0.3) * 0.85)
    paste_center(frame, pose("raccoon-newsletter.png", 420), 470, 520 + 6 * math.sin(t * 3.2), popscale(u - 0.18, 0.32))
    put_text(frame, text_img("Recon\u2019s 2027 forecast:", 62, WHITE), 470, 830, u - 0.15)
    put_text(frame, text_img("Deals, Scored 1 to 10. With jokes.", 46, SKY), 470, 920, u - 0.3)
    put_text(frame, pill("Free deal alerts by Recon", 46, NAVY, LIME), 470, 1040, u - 0.45)
    put_text(frame, text_img("Link in bio: scoredeals.net", 56, WHITE), 470, 1160, u - 0.6)
    put_text(frame, text_img("Chance of snacks: 100%.", 46, SKY), 470, 1250, u - 0.8)

def render(t):
    frame = BG.copy()
    shake = (0, 0)
    if t < MOMENTS[0]["t"]:
        draw_hook(frame, t, t)
    elif t < ASK_T:
        i = max(j for j in range(5) if MOMENTS[j]["t"] <= t); m = MOMENTS[i]; u = t - m["t"]
        draw_moment(frame, m, i, u, t)
        if m.get("best"):
            us = u - m["su"]
            if 0 < us < 0.5:
                a = 14 * (1 - us / 0.5); shake = (int(a * math.sin(us * 70)), int(a * math.cos(us * 55)))
            confetti(frame, us)
    elif t < END_T:
        draw_ask(frame, t - ASK_T, t)
    else:
        draw_end(frame, t - END_T, t)
    if shake != (0, 0):
        f2 = BG.copy(); f2.alpha_composite(frame, (0, 0)); frame = Image.new("RGBA", (W, H)); frame.alpha_composite(BG)
        frame.alpha_composite(f2.crop((max(0, -shake[0]), max(0, -shake[1]), W - max(0, shake[0]), H - max(0, shake[1]))), (max(0, shake[0]), max(0, shake[1])))
    return frame.convert("RGB")

# ---------- audio ----------
SR = 44100
def audio(path):
    n = int(SR * DUR); A = np.zeros(n)
    tt = np.arange(n) / SR
    bpm = 100; beat = 60 / bpm
    def add(sig, at, g=1.0):
        i = int(at * SR); j = min(n, i + len(sig))
        if i < n: A[i:j] += g * sig[: j - i]
    def env(d, a=0.005, r=None):
        m = int(d * SR); e = np.ones(m); ai = max(1, int(a * SR)); e[:ai] = np.linspace(0, 1, ai)
        e *= np.exp(-np.linspace(0, 1, m) * (r if r else 5)); return e
    def tone(f, d, r=5, typ="sine"):
        x = np.arange(int(d * SR)) / SR
        s = np.sin(2 * np.pi * f * x) if typ == "sine" else np.sign(np.sin(2 * np.pi * f * x)) * 0.4
        return s * env(d, r=r)
    kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-np.arange(int(.25*SR))/SR*30)) * np.arange(int(.25*SR))/SR) * env(.25, r=8)
    hat = np.random.RandomState(1).randn(int(.05*SR)) * env(.05, a=.001, r=12) * 0.3
    t0 = 0.0
    k = 0
    while t0 < DUR - 0.5:
        if k % 2 == 0: add(kick, t0, 0.5)
        add(hat, t0 + beat / 2, 0.25); t0 += beat; k += 1
    # chord pad, C F Am G per bar
    chords = [[261.6, 329.6, 392.0], [349.2, 440.0, 523.3], [220.0, 261.6, 329.6], [196.0, 246.9, 293.7]]
    bar = beat * 4; b = 0; t0 = 0
    while t0 < DUR:
        d = min(bar, DUR - t0)
        x = np.arange(int(d * SR)) / SR
        e = np.minimum(1, x / 0.3) * np.minimum(1, (d - x) / 0.3)
        s = sum(np.sin(2*np.pi*f*x) + 0.3*np.sin(2*np.pi*2*f*x) for f in chords[b % 4]) * e * 0.05
        add(s, t0); t0 += bar; b += 1
    # bells sparkle melody lightly each bar
    def chime(at, f=1318.5, g=0.35):
        add(tone(f, .6, r=6) + 0.5 * tone(f * 2.01, .6, r=9), at, g)
    def pop_s(at): add(tone(660, .08, r=20) * np.linspace(1.4, 0.6, int(.08*SR)), at, 0.35)
    def ding(at, f=1568): add(tone(f, .5, r=7) + .4 * tone(f * 2, .5, r=10), at, 0.4)
    def womp(at):
        x = np.arange(int(.6*SR))/SR; f = 220 * np.exp(-x * 1.5)
        add(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)) * 0.25 * env(.6, r=3), at, 0.45)
    def rip(at):
        r = np.random.RandomState(int(at * 10)).randn(int(.35*SR))
        r = np.convolve(r, np.ones(6)/6, "same") * env(.35, a=.01, r=6) * (1 + 0.6*np.sign(np.sin(np.arange(len(r))/SR*2*np.pi*35)))
        add(r * 0.35, at)
    def sweep(at, up):
        x = np.arange(int(.8*SR))/SR; f = (300 + 700 * x/.8) if up else (900 - 600 * x/.8)
        add(np.sign(np.sin(2*np.pi*np.cumsum(f)/SR)) * 0.12 * env(.8, a=.02, r=2), at)
    def riser(at, d):
        x = np.arange(int(d*SR))/SR; f = 200 + 900 * (x/d)**2
        add(np.sin(2*np.pi*np.cumsum(f)/SR) * (x/d) * 0.18, at)
    def fanfare(at):
        for i, f in enumerate([523.3, 659.3, 784.0, 1046.5]): add(tone(f, .5, r=4, typ="sq"), at + i * 0.12, 0.35)
    chime(0.0); [pop_s(x) for x in (0.0, 0.3, 0.6, 0.95, 1.3)]
    for m in MOMENTS:
        t = m["t"]; su = m["su"]; pop_s(t); pop_s(t + 0.15); pop_s(t + max(0.3, m["wu"] - 0.1)); pop_s(t + m["ru"] - 0.1)
        for q in range(6): add(tone(1200 + 80 * q, .03, r=25), t + 0.9 + q * 0.08, 0.25)
        if m.get("best"): sweep(t + 0.9, False)
        if m["score"] == 10:
            riser(t + su - 0.9, 0.9); add(kick, t + su, 0.9); ding(t + su, 2093); chime(t + su + 0.05, 1568, .4)
        else:
            ding(t + su)
            if m["score"] <= 3: womp(t + su + 0.25)
    pop_s(ASK_T); ding(ASK_T + 0.6); ding(ASK_T + 0.8, 1760)
    fanfare(END_T + 0.1)
    fade = np.minimum(1, (DUR - tt) / 0.6); A *= fade
    A = A / np.max(np.abs(A)) * 0.6
    if VO_DIR:  # duck the beat under the voice and lay the VO segments on their slots
        A *= 0.42
        for i, at in enumerate(VO_AT):
            with wave.open(os.path.join(VO_DIR, f"s{i}.wav")) as w:
                v = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16) / 32768.0
            v = v / max(1e-6, np.max(np.abs(v))) * 0.85
            add(v, at)
        A = A / max(1.0, np.max(np.abs(A)) / 0.95)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((A * 32767).astype(np.int16).tobytes())

if FRAMES_ONLY:
    for t in FRAMES_ONLY:
        BOXES.clear(); render(t).save(os.path.join(OUT, f"key_{t:05.2f}.jpg"), quality=85)
    sys.exit(0)

wav = os.path.join(OUT, "audio.wav"); audio(wav)
mp4 = os.path.join(OUT, "video.mp4")
p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-i", wav, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
                      "-movflags", "+faststart", "-shortest", mp4], stdin=subprocess.PIPE)
viol = 0
for fi in range(int(DUR * FPS)):
    BOXES.clear()
    t = fi / FPS
    im = render(t)
    for (x0, y0, x1, y1) in BOXES:
        if x0 < -1 and t > 0: pass
        if y1 > SAFE_Y or x1 > SAFE_X: viol += 1; print("VIOL", round(t, 2), (int(x0), int(y0), int(x1), int(y1)))
    p.stdin.write(im.tobytes())
    if fi == int(_TL.get("COVER", 2.3) * FPS): im.save(os.path.join(OUT, "cover.jpg"), quality=90)
p.stdin.close(); p.wait()
print("violations", viol)
