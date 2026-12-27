#!/usr/bin/env python3
"""Local approximation of a GitHub profile: previews/*.png, hero.gif and hero-static.png.
Run after build.py: pip install playwright markdown && python source/preview.py  (needs ffmpeg)"""
import subprocess, tempfile
from pathlib import Path
import markdown
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
body = markdown.markdown((ROOT/"README.md").read_text(encoding="utf-8").replace("<details>", '<details markdown="1">'),
                         extensions=["md_in_html"])

def page_html(dark):
    bg, fg, bd = ("#0d1117", "#e6edf3", "#30363d") if dark else ("#ffffff", "#1f2328", "#d1d9e0")
    return ("<!doctype html><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><style>"
            f"body{{margin:0;padding:16px;background:{bg};color:{fg};font:16px/1.5 -apple-system,Segoe UI,Helvetica,Arial,sans-serif}}"
            f"main{{max-width:846px;margin:auto}}h2{{border-bottom:1px solid {bd};padding-bottom:.3em}}a{{color:#4493f8}}"
            f"img{{max-width:100%;vertical-align:middle}}picture{{display:block}}p{{margin:0 0 16px}}</style><main>{body}</main>")

with sync_playwright() as pw:
    b = pw.chromium.launch()
    (ROOT/"previews").mkdir(exist_ok=True)
    tmp = ROOT/"_preview.html"
    for name, w, dark, mob in [("desktop", 900, True, False), ("desktop-light", 900, False, False),
                               ("mobile", 390, True, True), ("mobile-light", 390, False, True)]:
        p = b.new_page(viewport={"width": w, "height": 900}, is_mobile=mob)
        tmp.write_text(page_html(dark), encoding="utf-8")
        p.goto(tmp.as_uri(), wait_until="load")
        p.wait_for_timeout(1500)
        bad = p.eval_on_selector_all("img", "e=>e.filter(i=>!i.naturalWidth).map(i=>i.src)")
        over = p.evaluate("document.documentElement.scrollWidth-innerWidth")
        p.screenshot(path=str(ROOT/f"previews/{name}.png"), full_page=True)
        print(name, "broken images:", bad, "horizontal overflow:", over)
        p.close()
    tmp.unlink()
    # hero still and GIF: seek the CSS timeline frame by frame
    p = b.new_page(viewport={"width": 1200, "height": 660})
    p.set_content("<style>body{margin:0;background:#09090B}svg{display:block}</style>" + (ROOT/"assets/hero.svg").read_text(encoding="utf-8"))

    def seek(ms):
        p.evaluate("t=>document.getAnimations().forEach(a=>{a.pause();a.currentTime=t})", ms)

    seek(0)
    p.screenshot(path=str(ROOT/"assets/hero-static.png"))
    with tempfile.TemporaryDirectory() as d:
        fps = 12
        for i in range(12*fps):
            seek(i*1000/fps)
            p.screenshot(path=f"{d}/{i:04d}.png")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(fps), "-i", f"{d}/%04d.png", "-vf",
                        "scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=160:stats_mode=diff[p];[b][p]paletteuse=dither=none:diff_mode=rectangle",
                        "-loop", "0", str(ROOT/"assets/hero.gif")], check=True)
    b.close()
