#!/usr/bin/env python3
"""SANDESH.OS builder: profile.json + design-tokens.json -> assets/*.svg and README.md.
All type is shaped with HarfBuzz and written as vector paths, so no fonts load at runtime.
Run: pip install fonttools brotli uharfbuzz && python source/build.py
Optional email button: set CONTACT_EMAIL before running (or fill contact.Email in profile.json)."""
import io, json, math, os, random
from pathlib import Path
from xml.sax.saxutils import escape
import uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools.pens.svgPathPen import SVGPathPen

SRC = Path(__file__).resolve().parent
ROOT = SRC.parent
OUT = ROOT / "assets"
P = json.loads((SRC / "profile.json").read_text(encoding="utf-8"))
if os.environ.get("CONTACT_EMAIL"):
    P["contact"]["Email"] = "mailto:" + os.environ["CONTACT_EMAIL"].strip()
T = json.loads((SRC / "design-tokens.json").read_text(encoding="utf-8"))
C, L = T["color"], T["layout"]
BG, SURF, LINE, RED, FG, MUTE, LIME = (C[k] for k in ("bg", "surface", "line", "accent", "fg", "muted", "signal"))
HAIR = "#3A3A43"

# ---------- typography ----------
def load(file, **axes):
    f = TTFont(SRC / "fonts" / file)
    if axes:
        f = instantiateVariableFont(f, axes)
    f.flavor = None
    b = io.BytesIO()
    f.save(b)
    return f, hb.Font(hb.Face(b.getvalue()))

AR = "archivo-latin-wdth-normal.woff2"
FONTS = {
    "d": load(AR, wght=800, wdth=122),   # display
    "h": load(AR, wght=650, wdth=108),   # headings
    "b": load(AR, wght=420, wdth=100),   # body
    "m": load("ibm-plex-mono-latin-400-normal.woff2"),
    "mm": load("ibm-plex-mono-latin-500-normal.woff2"),
}

class Svg:
    def __init__(s, w, h, title, frame=True):
        s.w, s.h, s.title, s.defs, s.body, s.css = w, h, title, {}, [], []
        if frame:
            s.add(f'<path d="{cham(1, 1, w-2, h-2)}" fill="{BG}" stroke="{LINE}" stroke-width="1.5"/>')

    def add(s, x):
        s.body.append(x)

    def _shape(s, text, font, size, track):
        tt, hf = FONTS[font]
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(hf, buf, {"kern": True, "liga": False})
        sc = size / tt["head"].unitsPerEm
        x, out = 0.0, []
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            out.append((i.codepoint, x + p.x_offset * sc))
            x += p.x_advance * sc + track
        return out, (x - track if out else 0)

    def width(s, text, font, size, track=0):
        return s._shape(text, font, size, track)[1]

    def text(s, x, y, text, font="b", size=20, fill=FG, track=0, anchor="start"):
        glyphs, w = s._shape(text, font, size, track)
        tt = FONTS[font][0]
        sc = size / tt["head"].unitsPerEm
        x -= w if anchor == "end" else w / 2 if anchor == "middle" else 0
        uses = []
        for gid, gx in glyphs:
            key = f"{font}{gid}"
            if key not in s.defs:
                gs = tt.getGlyphSet()
                pen = SVGPathPen(gs)
                gs[tt.getGlyphOrder()[gid]].draw(pen)
                s.defs[key] = pen.getCommands()
            if s.defs[key]:
                uses.append(f'<use href="#{key}" transform="translate({x+gx:.1f} {y:.1f}) scale({sc:.5f} {-sc:.5f})"/>')
        s.add(f'<g fill="{fill}">{"".join(uses)}</g>')
        return w

    def fit(s, x, y, text, font, size, maxw, **k):
        w = s.width(text, font, size, k.get("track", 0))
        if w > maxw:
            size *= maxw / w
        return s.text(x, y, text, font, size, **k)

    def wrap(s, x, y, text, maxw, font="b", size=20, lh=1.45, fill=MUTE):
        line_ = ""
        for word in text.split():
            trial = (line_ + " " + word).strip()
            if line_ and s.width(trial, font, size) > maxw:
                s.text(x, y, line_, font, size, fill)
                y += size * lh
                line_ = word
            else:
                line_ = trial
        s.text(x, y, line_, font, size, fill)
        return y + size * lh

    def save(s, path):
        defs = "".join(f'<path id="{k}" d="{v}"/>' for k, v in s.defs.items() if v)
        css = "".join(s.css)
        if css:
            css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{s.w}" height="{s.h}" viewBox="0 0 {s.w} {s.h}" role="img">'
               f'<title>{escape(s.title)}</title><style>{css}</style><defs>{defs}</defs>{"".join(s.body)}</svg>')
        p = OUT / path
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(out, encoding="utf-8")

# ---------- geometry ----------
def cham(x, y, w, h, c=None):
    """Signature shape: a box with the top-right corner cut."""
    c = L["chamfer"] if c is None else c
    return f"M{x} {y}H{x+w-c}L{x+w} {y+c}V{y+h}H{x}Z"

def line(s, x1, y1, x2, y2, col=LINE, w=1.5, extra=""):
    s.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}" {extra}/>')

def rect(s, x, y, w, h, fill="none", stroke="none", sw=1.5):
    s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>')

def circ(s, x, y, r, fill="none", stroke="none", sw=1.5, extra=""):
    s.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}" {extra}/>')

def brackets(x, y, w, h, n, col, sw=2.5):
    return (f'<path fill="none" stroke="{col}" stroke-width="{sw}" d="M{x} {y+n}V{y}H{x+n}M{x+w-n} {y}H{x+w}V{y+n}'
            f'M{x+w} {y+h-n}V{y+h}H{x+w-n}M{x+n} {y+h}H{x}V{y+h-n}"/>')

def grid(s, x, y, w, h, step, col="#1D1D23"):
    for i in range(int(x+step), int(x+w), step):
        line(s, i, y, i, y+h, col, 1)
    for j in range(int(y+step), int(y+h), step):
        line(s, x, j, x+w, j, col, 1)

def monogram(s, x, y, size):
    """SK on a shared module: S is one orthogonal stroke, K a stem plus two 45 degree arms."""
    s.add(f'<g transform="translate({x} {y}) scale({size/10})" fill="none" stroke-width="1.2" stroke-linecap="square">'
          f'<path stroke="{FG}" d="M4 1H.6V5H4V9H.6"/><path stroke="{FG}" d="M5.8 1V9"/>'
          f'<path stroke="{RED}" d="M9.4 1.4L5.9 5L9.4 8.6"/></g>')

def head(s, m, index, label, right=""):
    s.text(m, 50, index, "mm", 20, RED, 1)
    x = m + s.width(index, "mm", 20, 1) + 16
    s.text(x, 50, label, "m", 20, FG, 2)
    if right:
        s.text(s.w - m - 10, 50, right, "m", 18, MUTE, 1, "end")
    line(s, 0, 76, s.w, 76)

def window(i, n, fade=2.0):
    """Keyframes: visible during slot i of n. Slot 0 is also the static state."""
    a, b = 100*i/n, 100*(i+1)/n
    if i == 0:
        return f"0%,{b-fade:.2f}%{{opacity:1}}{b:.2f}%,{100-fade:.2f}%{{opacity:0}}100%{{opacity:1}}"
    return f"0%,{a:.2f}%{{opacity:0}}{a+fade:.2f}%,{b-fade:.2f}%{{opacity:1}}{b:.2f}%,100%{{opacity:0}}"

def loop_seconds():
    return 2.4 * len(P["roles"])

# ---------- hero ----------
def scope(s, x, y, w, h):
    """A detector view: a small network graph; the bounding box locks on one node per role."""
    roles = P["roles"]
    n, dur = len(roles), loop_seconds()
    rect(s, x, y, w, h, SURF, LINE)
    grid(s, x, y, w, h, 40)
    cx, cy = x+w/2, y+h/2
    u = min(w, h)
    for r in (u*.20, u*.33):
        circ(s, cx, cy, r, stroke=LINE)
    s.add(f'<g class="orbit" style="transform-origin:{cx}px {cy}px"><circle cx="{cx}" cy="{cy}" r="{u*.40}" fill="none" stroke="{HAIR}" stroke-width="1.5" stroke-dasharray="2 10"/>'
          f'<circle cx="{cx+u*.40}" cy="{cy}" r="5" fill="{RED}"/></g>')
    rel = [(.50, .50), (.24, .27), (.76, .30), (.73, .73), (.27, .71)]
    pts = [(x+w*a, y+h*b) for a, b in rel][:n]
    for i, j in [(0, 1), (0, 2), (0, 3), (0, 4), (1, 2), (2, 3), (3, 4), (4, 1)]:
        line(s, *pts[i], *pts[j], HAIR, 1.2)
    for j in range(1, len(pts)):
        line(s, *pts[0], *pts[j], RED, 2, 'class="pulse" stroke-dasharray="14 400" stroke-dashoffset="14"')
    for px, py in pts:
        circ(s, px, py, 10, BG, FG, 2)
        circ(s, px, py, 3, FG)
    b = u*.19
    s.css.append(f".orbit{{animation:spin {dur*2}s linear infinite}}@keyframes spin{{to{{transform:rotate(360deg)}}}}"
                 ".pulse{animation:flow 3s linear infinite}@keyframes flow{from{stroke-dashoffset:14}to{stroke-dashoffset:-400}}")
    steps = []
    for i, (px, py) in enumerate(pts):
        a, e = 100*i/n, 100*(i+1)/n
        tr = f"transform:translate({px-pts[0][0]:.1f}px,{py-pts[0][1]:.1f}px)"
        steps.append(f"{a+3 if i else 0:.1f}%,{e-2:.1f}%{{{tr}}}")
    s.css.append(f".box{{animation:lock {dur}s cubic-bezier(.7,0,.2,1) infinite}}@keyframes lock{{{''.join(steps)}100%{{transform:translate(0px,0px)}}}}")
    px, py = pts[0]
    s.add(f'<g class="box">{brackets(px-b/2, py-b/2, b, b, b*.26, RED, 3)}</g>')
    s.text(x+18, y+32, "PERCEPTION / SCHEMATIC", "m", 18, MUTE, 1)
    for i, r in enumerate(roles):
        s.css.append(f".r{i}{{animation:r{i} {dur}s linear infinite}}@keyframes r{i}{{{window(i, n)}}}")
        hidden = "" if i == 0 else 'opacity="0"'
        s.add(f'<g class="r{i}" {hidden}>')
        s.text(x+18, y+h-20, f"LOCK {i+1:02d}/{n:02d}  {r['tag'].upper()}", "mm", 18, FG, 1)
        s.add("</g>")

def role_line(s, x, y, size, maxw):
    rect(s, x, y-size*.72, size*.5, size*.72, RED)
    for i, r in enumerate(P["roles"]):
        hidden = "" if i == 0 else 'opacity="0"'
        s.add(f'<g class="r{i}" {hidden}>')
        s.fit(x+size*.95, y, r["text"], "mm", size, maxw-size, track=1)
        s.add("</g>")

def boot_sweep(s, top, bottom):
    d = loop_seconds()
    s.add(f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{RED}" stop-opacity="0"/><stop offset="1" stop-color="{RED}" stop-opacity=".14"/></linearGradient>')
    s.add(f'<g class="sweep" opacity="0"><rect x="2" y="{top+46}" width="{s.w-4}" height="2" fill="{RED}"/><rect x="2" y="{top}" width="{s.w-4}" height="46" fill="url(#fade)"/></g>')
    s.css.append(f".sweep{{animation:sweep {d}s linear infinite}}@keyframes sweep{{0%{{opacity:0;transform:translateY(0)}}2%{{opacity:1}}15%{{opacity:1}}17%,100%{{opacity:0;transform:translateY({bottom-top-48}px)}}}}")

def topbar(s, m):
    monogram(s, m, 26, 40)
    s.text(m+58, 54, P["brand"], "h", 22, FG, 1)
    x = s.w - m - 10
    w = s.width(P["status"], "m", 19, 1)
    s.text(x, 53, P["status"], "m", 19, FG, 1, "end")
    circ(s, x-w-16, 47, 5.5, LIME, extra='class="live"')
    s.css.append(".live{animation:live 2.4s ease-in-out infinite}@keyframes live{50%{opacity:.3}}")
    line(s, 0, 92, s.w, 92)

def hero(mobile=False):
    W, H, m = (600, 1040, L["mobileMargin"]) if mobile else (1200, 660, L["desktopMargin"])
    s = Svg(W, H, f"{P['brand']}: {' '.join(P['name'])}. {' '.join(P['tagline'])} {P['education']}, {P['location']}.")
    topbar(s, m)
    nw = W-2*m if mobile else 620
    size = min(nw / s.width(n, "d", 100) * 100 for n in P["name"])
    y = 92 + (48 if mobile else 56)
    s.text(m, y, P["build"], "m", 21 if mobile else 18, MUTE, 3)
    y += size*.72 + 36
    s.text(m-3, y, P["name"][0], "d", size)
    y += size*.92
    wd = s.text(m-3, y, P["name"][1], "d", size)
    rect(s, m-3+wd+10, y-14, 14, 14, RED)
    y += 66 if mobile else 72
    for t in P["tagline"]:
        s.fit(m, y, t, "h", 28 if mobile else 30, nw, fill=MUTE, track=.5)
        y += 40
    y += 34
    role_line(s, m, y, 27, nw)
    if mobile:
        scope(s, m, y+40, W-2*m, H-(y+40)-92)
    else:
        scope(s, W-m-404, 124, 404, 440)
    line(s, 0, H-64, W, H-64)
    s.text(m, H-25, "MIT-WPU · PUNE, IN", "m", 20 if mobile else 18, MUTE, 1)
    s.text(W-m, H-25, "18.52°N  73.86°E", "m", 20 if mobile else 18, MUTE, 1, "end")
    boot_sweep(s, 94, H-66)
    s.save("hero-mobile.svg" if mobile else "hero.svg")

# ---------- navigation ----------
NAV = [("about", "ABOUT"), ("projects", "PROJECTS"), ("capabilities", "STACK"), ("activity", "RECORD"), ("contact", "CONTACT")]

def nav():
    for i, (slug, label) in enumerate(NAV):
        s = Svg(232, 80, f"Go to {label.title()}", False)
        s.add(f'<path d="{cham(1, 1, 230, 78, 18)}" fill="{SURF}" stroke="{HAIR}" stroke-width="1.5"/>')
        rect(s, 1, 75, 230, 4, RED)
        s.text(116, 32, f"{i+1:02d}", "m", 22, RED, 1, "middle")
        s.fit(116, 63, label, "h", 30, 208, anchor="middle")
        s.save(f"navigation/{slug}.svg")

# ---------- operator ----------
def operator(mobile=False):
    W, H, m = (600, 930, 36) if mobile else (1200, 630, 56)
    s = Svg(W, H, f"The human layer. {P['about']} {P['education']}. {P['location']}. Focus: {P['focus']}.")
    head(s, m, "01", "THE HUMAN LAYER", "" if mobile else "SYSTEM IDENTITY")
    lines = ["I want to build", "systems that see,", "reason and defend."]
    sz = 46 if mobile else 54
    y = 76+sz+34
    for i, t in enumerate(lines):
        s.fit(m, y, t, "h", sz, W-2*m if mobile else 640, fill=RED if i == 2 else FG)
        y += sz*1.14
    y = s.wrap(m, y+8, P["about"], W-2*m if mobile else 610, size=24 if mobile else 21)
    term = [("role", "cs engineering student"), ("location", "pune, india"),
            ("interests", "ai / ml / cybersecurity"), ("status", "building and experimenting")]
    tx, ty, tw = (m, y+14, W-2*m) if mobile else (744, 116, W-744-m)
    th = 250
    s.add(f'<path d="{cham(tx, ty, tw, th, 20)}" fill="{SURF}" stroke="{LINE}" stroke-width="1.5"/>')
    fs = 19 if mobile else 16
    s.text(tx+22, ty+40, "$ sandesh --identity", "mm", fs, LIME)
    line(s, tx, ty+62, tx+tw, ty+62)
    for i, (k, v) in enumerate(term):
        yy = ty+102+i*40
        s.text(tx+22, yy, k, "m", fs, MUTE)
        s.text(tx+(160 if mobile else 138), yy, v, "m", fs, FG)
    cells = [("EDUCATION", P["education"]), ("LOCATION", "Pune, India"), ("FOCUS", "AI / ML + Security")]
    if mobile:
        y0 = ty+th+22
        for i, (k, v) in enumerate(cells):
            yy = y0+i*52
            line(s, m, yy, W-m, yy)
            s.text(m, yy+34, k, "m", 19, MUTE, 2)
            s.text(W-m, yy+34, v, "h", 23, FG, 0, "end")
    else:
        line(s, 744, 394, W-m, 394)
        monogram(s, 744, 416, 60)
        s.text(830, 440, "OPERATOR", "m", 16, MUTE, 3)
        s.text(830, 470, " ".join(P["name"]), "h", 25)
        line(s, 0, H-108, W, H-108)
        for i, (k, v) in enumerate(cells):
            x = m+i*370
            if i:
                line(s, x-28, H-108, x-28, H)
            s.text(x, H-66, k, "m", 16, MUTE, 3)
            s.text(x, H-30, v, "h", 27)
    s.save(f"sections/operator{'-mobile' if mobile else ''}.svg")

# ---------- project art ----------
def art_sutra(s, x, y, w, h):
    grid(s, x, y, w, h, 40)
    hx, vx = y+h*.56, x+w*.5
    for d in (-38, 38):
        line(s, x, hx+d, vx-38, hx+d, "#4A4A55")
        line(s, vx+38, hx+d, x+w, hx+d, "#4A4A55")
        line(s, vx+d, y, vx+d, hx-38, "#4A4A55")
        line(s, vx+d, hx+38, vx+d, y+h, "#4A4A55")
    line(s, x, hx, x+w, hx, HAIR, 1.5, 'stroke-dasharray="12 12"')
    line(s, vx, y, vx, y+h, HAIR, 1.5, 'stroke-dasharray="12 12"')
    for cx, cy, bw, bh in [(x+w*.14, hx+8, 40, 22), (vx-30, y+h*.14, 22, 40), (vx+8, y+h*.80, 22, 40)]:
        rect(s, cx, cy, bw, bh, HAIR)
        s.add(brackets(cx-7, cy-7, bw+14, bh+14, 9, MUTE, 1.5))
    ax, ay = x+w*.70, hx-30
    s.add('<g class="amb">')
    rect(s, ax, ay, 52, 24, RED)
    s.add(brackets(ax-9, ay-9, 70, 42, 12, RED))
    s.text(ax-9, ay-18, "AMBULANCE", "mm", 17, RED, 1)
    s.add("</g>")
    for i in range(3):
        circ(s, vx+54+i*16, hx+56, 5, LIME if i == 2 else "#33333B")
    s.css.append(".amb{animation:amb 6s ease-in-out infinite}@keyframes amb{50%{transform:translateX(-46px)}}")

def art_acre(s, x, y, w, h):
    cx, cy = x+w/2, y+h/2
    R = min(w, h)*.46

    def shield(k):
        r = R*k
        return f"M{cx} {cy-r}L{cx+r*.82} {cy-r*.58}V{cy+r*.18}L{cx} {cy+r}L{cx-r*.82} {cy+r*.18}V{cy-r*.58}Z"

    for k, col in ((1, RED), (.68, "#4A4A55"), (.38, "#4A4A55")):
        s.add(f'<path d="{shield(k)}" fill="none" stroke="{col}" stroke-width="2"/>')
    for dx, dy in [(-1, -.5), (1, -.5), (-1, .2), (1, .2)]:
        px, py = cx+dx*R*1.35, cy+dy*R
        s.add(f'<path d="M{px} {py}H{cx+dx*R*.95}L{cx+dx*R*.26} {cy}" fill="none" stroke="#4A4A55" stroke-width="1.5"/>')
        circ(s, px, py, 6, BG, MUTE, 2)
    rect(s, cx-7, cy-7, 14, 14, FG)

def art_log(s, x, y, w, h):
    rnd = random.Random(7)
    n = 36
    step, base = w/n, y+h*.72
    for i in range(n):
        hot = 23 <= i <= 25
        bh = h*(.55 if i == 24 else .38) if hot else h*rnd.uniform(.06, .24)
        rect(s, x+i*step, base-bh, step*.5, bh, RED if hot else "#4A4A55")
    line(s, x, y+h*.42, x+w, y+h*.42, MUTE, 1, 'stroke-dasharray="4 7"')
    s.add(brackets(x+23*step-7, base-h*.55-9, 3*step+10, h*.55+18, 10, RED, 2))
    line(s, x, base+1, x+w, base+1)
    s.text(x, base+34, "EVENT STREAM → ANOMALY", "m", 16, MUTE, 1)

def art_bank(s, x, y, w, h):
    rnd = random.Random(11)
    line(s, x, y, x, y+h)
    line(s, x, y+h, x+w, y+h)
    n = 0
    while n < 70:
        a, b = rnd.random(), rnd.random()
        side = b - (.15 + .7*(1-a)**1.6)
        if abs(side) < .07:
            continue
        px, py = x+10+a*(w-20), y+h-10-b*(h-20)
        n += 1
        if side > 0:
            circ(s, px, py, 4.5, RED)
        else:
            circ(s, px, py, 4.5, stroke=MUTE)
    pts = " ".join(f"{x+10+a/30*(w-20):.1f},{y+h-10-(.15+.7*(1-a/30)**1.6)*(h-20):.1f}" for a in range(31))
    s.add(f'<polyline points="{pts}" fill="none" stroke="{FG}" stroke-width="2"/>')

def chips(s, x, y, items, maxx, size=17):
    cx = x
    for t in items:
        w = s.width(t, "m", size) + 24
        if cx+w > maxx:
            cx, y = x, y+size+28
        rect(s, cx, y, w, size+18, stroke=HAIR)
        s.text(cx+12, y+size+5, t, "m", size)
        cx += w+10

def projects():
    arts = {"sutra": art_sutra, "acre": art_acre, "ai-log-analysis": art_log, "bank-marketing": art_bank}
    for i, p in enumerate(P["projects"]):
        for mobile in (False, True):
            feat = i == 0
            alt = f"{p['name']} ({p['status'].lower()}): {p['line']}"
            if mobile:
                W, m = 600, 36
                H = 900 if feat else 720
                s = Svg(W, H, alt)
                head(s, m, f"M-{i+1:02d}", p["category"].split(" / ")[0])
                ah = 320 if feat else 210
                if feat:
                    art_sutra(s, 2, 77, W-4, ah)
                else:
                    arts[p["id"]](s, m+20, 108, W-2*m-40, ah-40)
                y = 77+ah
                line(s, 0, y, W, y)
                y += 68
                s.fit(m, y, p["name"], "d", 64 if feat else 44, W-2*m)
                y += 40
                y = s.wrap(m, y, p["title"], W-2*m, "h", 23, 1.35, FG)
                y = s.wrap(m, y+8, p["line"], W-2*m, size=24)
                chips(s, m, y, p["stack"], W-m, 19)
                line(s, 0, H-66, W, H-66)
                s.text(m, H-26, p["status"], "mm", 19, RED if p["url"] else MUTE, 1)
                if p["url"]:
                    s.text(W-m, H-26, "OPEN ↗", "mm", 19, FG, 1, "end")
            else:
                W, m = 1200, 56
                H = 560 if feat else 340
                s = Svg(W, H, alt)
                head(s, m, f"M-{i+1:02d}", p["category"], p["status"])
                if feat:
                    art_sutra(s, 668, 77, W-670, H-79)
                    line(s, 668, 76, 668, H)
                    s.fit(m-4, 188, p["name"], "d", 92, 560)
                    y = s.wrap(m, 240, p["title"], 560, "h", 27, 1.3, FG)
                    y = s.wrap(m, y+12, p["line"], 550, size=22)
                    chips(s, m, y+2, p["stack"], 640)
                    line(s, 0, H-72, 668, H-72)
                    s.text(m, H-28, "OPEN REPOSITORY  ↗" if p["url"] else p["status"], "mm", 20, RED, 2)
                else:
                    flip = i % 2 == 0
                    ax, tx = (m, 470) if flip else (820, m)
                    arts[p["id"]](s, ax, 112, 324, 188)
                    div = 430 if flip else 770
                    line(s, div, 76, div, H)
                    s.fit(tx-2, 148, p["name"], "d", 48, 680)
                    s.text(tx, 186, p["title"], "h", 22)
                    s.wrap(tx, 224, p["line"], 670, size=20)
                    chips(s, tx, H-70, p["stack"], tx+690)
            s.save(f"projects/{p['id']}{'-mobile' if mobile else ''}.svg")

# ---------- capabilities ----------
def capabilities(mobile=False):
    groups = P["capabilities"]
    W, m = (600, 36) if mobile else (1200, 56)
    rows, rh = max(len(g["items"]) for g in groups), 64
    if mobile:
        half = [math.ceil(len(g["items"])/2) for g in groups]
        H = 76 + sum(74 + r*62 for r in half) + 64
    else:
        H = 76 + 70 + rows*rh + 80
    alt = "Capabilities. " + " ".join(f"{g['group']}: {', '.join(n for _, n, _ in g['items'])}." for g in groups)
    s = Svg(W, H, alt)
    head(s, m, "03", "TECHNOLOGY MATRIX", "" if mobile else f"{len(groups)} MODULES")

    def item(x, y, code, name, seen, fs, maxw):
        rect(s, x, y, 42, 42, SURF, FG if seen else "#55555F")
        s.text(x+21, y+28, code, "mm", 18, FG if seen else MUTE, 0, "middle")
        s.fit(x+54, y+29, name, "b", fs, maxw, fill=FG if seen else MUTE)

    if mobile:
        y = 76
        for gi, g in enumerate(groups):
            s.text(m, y+46, f"{chr(65+gi)} / {g['group']}", "mm", 21, RED, 2)
            y += 74
            for k, it in enumerate(g["items"]):
                item(m+(k % 2)*270, y+(k//2)*62, *it, 24, 200)
            y += half[gi]*62
            line(s, 0, y, W, y)
    else:
        cw = (W-4)/len(groups)
        for gi, g in enumerate(groups):
            x = 2+gi*cw
            if gi:
                line(s, x, 76, x, H-70)
            s.text(x+32, 122, f"{chr(65+gi)} / {g['group']}", "mm", 18, RED, 2)
            for k, it in enumerate(g["items"]):
                item(x+32, 150+k*rh, *it, 21, cw-98)
        line(s, 0, H-70, W, H-70)
    ky, fs = H-28, 19 if mobile else 16
    rect(s, m, ky-13, 13, 13, FG)
    x = m+24
    x += s.text(x, ky, "IN PUBLIC CODE", "m", fs, FG, 1) + 34
    rect(s, x, ky-13, 13, 13, stroke="#55555F")
    s.text(x+24, ky, "SELF-LISTED", "m", fs, MUTE, 1)
    s.add(f'<rect class="scan" x="2" y="77" width="{W-4}" height="1.5" fill="{RED}" opacity="0"/>')
    s.css.append(f".scan{{animation:scan 9s linear infinite}}@keyframes scan{{0%{{opacity:.7;transform:translateY(0)}}45%{{opacity:.7}}50%,100%{{opacity:0;transform:translateY({H-150}px)}}}}")
    s.save(f"sections/capabilities{'-mobile' if mobile else ''}.svg")

# ---------- now loading ----------
def focus(mobile=False):
    W, m = (600, 36) if mobile else (1200, 56)
    rowh = 108 if mobile else 66
    H = 76 + rowh*len(P["now"])
    s = Svg(W, H, "Now loading: " + "; ".join(f"{a.lower()} {b}" for a, b in P["now"]))
    head(s, m, "//", "NOW LOADING", "" if mobile else "A STANDING LIST, NOT LIVE DATA")
    for i, (verb, what) in enumerate(P["now"]):
        y = 76+i*rowh
        if mobile:
            s.text(m, y+38, verb, "mm", 19, RED, 2)
            s.fit(m, y+74, what, "h", 25, W-2*m)
            bx, by, bw = m, y+92, W-2*m
        else:
            s.text(m, y+41, verb, "mm", 18, RED, 2)
            s.text(250, y+42, what, "h", 25)
            bx, by, bw = 814, y+32, W-814-m
        rect(s, bx, by, bw, 3, LINE)
        s.add(f'<svg x="{bx}" y="{by}" width="{bw}" height="3"><rect class="load" x="{bw*.12*i:.0f}" width="{bw*.22:.0f}" height="3" fill="{FG}" style="animation-delay:-{i*1.1:.1f}s"/></svg>')
        if i:
            line(s, 0, y, W, y)
    s.css.append(".load{animation:load 5s ease-in-out infinite alternate}@keyframes load{from{transform:translateX(-60px)}to{transform:translateX(320px)}}")
    s.save(f"sections/current-focus{'-mobile' if mobile else ''}.svg")

# ---------- record ----------
def record(mobile=False):
    W, m = (600, 36) if mobile else (1200, 56)
    R, cols, ch = P["records"], 1 if mobile else 2, 150
    H = 76 + math.ceil(len(R)/cols)*ch
    s = Svg(W, H, "Record: " + "; ".join(f"{a}: {b}, {c}" for a, b, c in R))
    head(s, m, "04", "ENGINEERING SIGNALS", "" if mobile else "CERTIFICATES + EVENTS")
    for i, (org, title, sub) in enumerate(R):
        x, y = (i % cols)*(W/cols), 76+(i//cols)*ch
        if i % cols:
            line(s, x, y, x, y+ch)
        if i//cols:
            line(s, x, y, x+W/cols, y)
        s.text(x+m, y+42, org.upper(), "m", 19 if mobile else 17, RED, 2)
        s.fit(x+m, y+88, title, "h", 33, W/cols-2*m)
        s.fit(x+m, y+122, sub, "b", 23 if mobile else 20, W/cols-2*m, fill=MUTE)
    s.save(f"sections/signals{'-mobile' if mobile else ''}.svg")

# ---------- contact + footer ----------
def contact(mobile=False):
    W, H, m = (600, 560, 36) if mobile else (1200, 450, 56)
    s = Svg(W, H, " ".join(P["closing"]))
    head(s, m, "05", "OPEN A CHANNEL", "" if mobile else "CONTACT")
    words = ["GOOD SYSTEMS", "BEGIN WITH", "GOOD QUESTIONS."] if mobile else P["closing"]
    size = min(min((W-2*m) / s.width(t, "d", 100) * 100 for t in words), 80)
    y = 76 + size + (44 if mobile else 52)
    for i, t in enumerate(words):
        s.text(m-2, y, t, "d", size, RED if i == len(words)-1 else FG)
        y += size*1.05
    s.wrap(m, y+6, "Internships, collaborations and ideas in AI, vision or security.", W-2*m, size=25 if mobile else 22)
    s.save(f"contact/panel{'-mobile' if mobile else ''}.svg")

def buttons():
    for i, (k, url) in enumerate((k, u) for k, u in P["contact"].items() if u):
        s = Svg(280, 84, k, False)
        primary = i == 0
        s.add(f'<path d="{cham(1, 1, 278, 82, 20)}" fill="{RED if primary else SURF}" stroke="{RED if primary else HAIR}" stroke-width="1.5"/>')
        s.fit(20, 52, k.upper(), "h", 27, 210, fill=BG if primary else FG)
        s.text(262, 54, "↗", "mm", 30, BG if primary else RED, 0, "end")
        s.save(f"contact/{k.lower()}.svg")

def footer(mobile=False):
    W, H, m = (600, 190, 36) if mobile else (1200, 140, 56)
    s = Svg(W, H, f"{P['brand']}. Engineering intelligence. Pune, India.")
    top = 36 if mobile else H/2-28
    monogram(s, m, top, 56)
    s.text(m+80, top+24, P["brand"], "h", 27, FG, 1)
    s.text(m+80, top+54, "ENGINEERING INTELLIGENCE.", "m", 20 if mobile else 17, MUTE, 1)
    if mobile:
        line(s, 0, 122, W, 122)
        s.text(m, 164, "PUNE, INDIA.", "m", 20, MUTE, 2)
        circ(s, W-m-6, 157, 6, RED, extra='class="sig"')
        s.css.append(".sig{animation:sig 2.4s ease-in-out infinite}@keyframes sig{50%{opacity:.2}}")
    else:
        s.text(W-m, H/2+6, "PUNE, INDIA.", "m", 18, MUTE, 3, "end")
        d = f"M560 {H/2}H660l10 -18l14 36l12 -26l8 8H900"
        s.add(f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="2"/>')
        s.add(f'<path class="sig" d="{d}" fill="none" stroke="{RED}" stroke-width="2" stroke-dasharray="40 600"/>')
        s.css.append(".sig{animation:sig 5s linear infinite}@keyframes sig{from{stroke-dashoffset:40}to{stroke-dashoffset:-600}}")
    s.save(f"footer{'-mobile' if mobile else ''}.svg")

# ---------- README ----------
def attr(t):
    return escape(t, {'"': "&quot;"})

def pic(base, alt, href=None):
    img = (f'<picture><source media="(max-width: 600px)" srcset="./assets/{base}-mobile.svg">'
           f'<img src="./assets/{base}.svg" width="100%" alt="{attr(alt)}"></picture>')
    return f'<a href="{href}">{img}</a>' if href else img

def readme():
    c = {k: u for k, u in P["contact"].items() if u}
    name = " ".join(n.title() for n in P["name"])
    o = [pic("hero", f"{P['brand']}: {' '.join(P['name'])}. {' '.join(P['tagline'])} Third-year CSE student at MIT-WPU, Pune.")]
    o.append('<p align="center">\n' + "\n".join(
        f'<a href="#{slug}"><img src="./assets/navigation/{slug}.svg" width="18%" alt="{label.title()}"></a>'
        for slug, label in NAV) + "\n</p>")
    o.append("## About\n\n" + pic("sections/operator", "The human layer: identity panel"))
    o.append(f"**{name}** · {P['education']} · {P['location']}\n\n{P['about']}\n\n**Current focus:** {P['focus']}.")
    o.append("## Projects")
    for p in P["projects"]:
        o.append(pic(f"projects/{p['id']}", f"{p['name']}: {p['line']}", p["url"] or None))
        title = f"[{p['name']}]({p['url']})" if p["url"] else p["name"]
        team = " Built by Nishad Patil (team lead), Sandesh Kotwal, Arnav Awatipatil, Sai Chavan and Devdatta Shahane." if p["id"] == "sutra" else ""
        o.append(f"**{title}** · {p['status'].capitalize()}<br>\n{p['title']}. {p['line']}{team}<br>\n<sub>{' · '.join(p['stack'])}</sub>")
    o.append("<details>\n<summary><b>Foundations archive</b>: coursework and practice repositories</summary>\n<br>\n\n" +
             "\n".join(f"- [{r}](https://github.com/{P['username']}/{r}): {d}" for r, d in P["archive"]) + "\n\n</details>")
    o.append("## Capabilities\n\n" + pic("sections/capabilities", "Technology matrix"))
    o.append("<details>\n<summary>Read the matrix as text</summary>\n<br>\n\n" + "\n".join(
        f"- **{g['group']}:** " + ", ".join(n for _, n, _ in g["items"]) for g in P["capabilities"]) + "\n\n</details>")
    o.append(pic("sections/current-focus", "Now loading: " + "; ".join(f"{a.lower()} {b.lower()}" for a, b in P["now"])))
    o.append("## Activity\n\n" + pic("sections/signals", "Certificates and events"))
    o.append("\n".join(f"- {org}: {t}. {sub}." for org, t, sub in P["records"]))
    o.append("## Contact\n\n" + pic("contact/panel", " ".join(P["closing"])))
    o.append('<p align="center">\n' + "\n".join(
        f'<a href="{u}"><img src="./assets/contact/{k.lower()}.svg" width="{min(23, 92//len(c))}%" alt="{k}"></a>' for k, u in c.items()) + "\n</p>")
    o.append('<p align="center">' + " · ".join(f'<a href="{u}">{k}</a>' for k, u in c.items()) + "</p>")
    o.append(pic("footer", f"{P['brand']}. Engineering intelligence. Pune, India."))
    (ROOT/"README.md").write_text("\n\n".join(o) + "\n", encoding="utf-8")

if __name__ == "__main__":
    for mob in (False, True):
        for fn in (hero, operator, capabilities, focus, record, contact, footer):
            fn(mob)
    nav()
    projects()
    buttons()
    readme()
    print("built", len(list(OUT.rglob("*.svg"))), "SVG assets and README.md")
