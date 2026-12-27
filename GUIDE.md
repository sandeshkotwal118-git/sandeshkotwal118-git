# SANDESH.OS guide

## 1. Three directions and the pick

| | A. SANDESH.OS | B. Engineered Intelligence | C. Signal / Noise |
|---|---|---|---|
| Identity | AI operating system, modules and boot sequence | Swiss editorial pages with technical drawings | Creative coding, identity built from data |
| Layout | Framed modules, command bar | Strict 12 columns, large margins | Irregular tiles, plots and fields |
| Type | Extended sans with mono labels | Grotesk with numbered captions | Mono-led with oversized numerals |
| Colour | Obsidian, crimson, small lime | Off-white on black, one red rule | Black and white with crimson data points |
| Motion | Boot sweep, role states | Almost none | Noise resolving into shapes |
| Projects | "Missions" with schematics | Case-study spreads with diagrams | Each project as a generated data portrait |
| GitHub fit | Good: stacked SVG modules | Best: mostly static | Weakest: dense motion and large files |
| Mobile | Needs separate narrow art | Reflows most easily | Fine detail gets lost |

**Pick: A's structure, B's discipline, C's data drawings.** A carries the personal brand. B stops it turning into a hacker-movie costume. C gives each project a drawing that means something.

The signature idea is a computer-vision bounding box that locks onto one node for each of your roles, in step with the role text.

## 2. Design system

- **Colour:** obsidian `#09090B`, carbon `#141418`, line `#29292F`, crimson `#FF2345`, titanium `#F4F4F5`, silver `#A1A1AA`. Lime `#A3E635` is only for status.
- **Type:** Archivo (extended 800 for display, 650 for headings, 420 for body) and IBM Plex Mono for labels. Both are SIL OFL. All lettering is converted to vector paths.
- **Canvas:** 1200 wide on desktop with 56 margins; 600 wide on mobile with 36 margins.
- **Geometry:** square boxes with one cut top-right corner, 1.5 hairlines, corner brackets.
- **Monogram:** S drawn as one orthogonal stroke, K as a stem with two 45° arms, the arms in crimson.
- **Motion:** 12-second hero loop (sweep, box lock, role change, orbit). Smaller movements on S.U.T.R.A., the matrix scan, Now Loading and the footer. Reduced-motion settings stop them all.

## 3. Install

Your profile repo `sandeshkotwal118-git/sandeshkotwal118-git` already exists. When checked, its `README.md` was empty and SVG files sat loose in the root, while the earlier README expected them in `assets/`.

**Browser:** unzip, open the repo, choose *Add file → Upload files*, then drag in `README.md`, `LICENSE`, `GUIDE.md` and the **`assets` and `source` folders themselves**. Dragging the folders keeps their structure. Commit.

**Git:**
```bash
git clone https://github.com/sandeshkotwal118-git/sandeshkotwal118-git
# unzip sandesh-os.zip into that folder, replacing README.md
cd sandeshkotwal118-git
git add README.md LICENSE GUIDE.md assets source previews
git commit -m "Add SANDESH.OS profile"
git push
```
The old loose SVGs and the old zip in the root are no longer used. Delete them if you wish.

## 4. Add your email

The email button is deliberately left out of this build. Easiest way: add this line to `README.md` under Contact, with your address:

```markdown
[Email](mailto:YOUR_ADDRESS)
```
For a matching button, rebuild with `CONTACT_EMAIL="YOUR_ADDRESS" python source/build.py` (PowerShell: `$env:CONTACT_EMAIL="YOUR_ADDRESS"; python source/build.py`). Set it on every later rebuild, or put `mailto:YOUR_ADDRESS` in `source/profile.json`.

## 5. Customise

```bash
pip install fonttools brotli uharfbuzz
python source/build.py
# optional previews and GIF (also needs ffmpeg)
pip install playwright markdown && playwright install chromium
python source/preview.py
```

| To change | Edit |
|---|---|
| Name, roles (keep five), tagline, stack, status | `source/profile.json` |
| Project text, repo links, portfolio or other contact links | `source/profile.json` |
| Colours and margins | `source/design-tokens.json` |
| Layout, drawings, the three-line About headline | `source/build.py` |

`README.md` is generated, so change the source and rebuild rather than editing it by hand.

## 6. Content choices to check

- **S.U.T.R.A.** is shown as a five-member team project, linked to the team lead's repository, which names you.
- **A.C.R.E.** is labelled a concept. **AI Log Analysis** and **Bank Marketing ML** are labelled "repository not public" because no public repo was found. Their descriptions come from your brief. If any of the three is a team project, add the credit.
- **Matrix squares:** a solid outline means the technology appears in public code (yours or the S.U.T.R.A. team's). A dim one means self-listed.
- **Roles:** "AI / ML Developer" and "AI Product Builder" became "AI / ML Learner" and "C++ Problem Solver", which your public repos support better.
- **React** came from your earlier README. **Web Audio API** was left out because it was not found in the code.
- **Certificates:** only the four with PDFs in your repos are shown. Scaler and CodeChef from your earlier README can be added under `records`.
- **LinkedIn** URL was taken from your earlier README and not opened. **Portfolio** is omitted until you have a URL.

## 7. GitHub limitations

- SVGs load as images: no JavaScript, hover or clicks inside them. Every link is a separate linked image or text link.
- Mobile art is chosen with `<picture media="(max-width: 600px)">`. GitHub documents `<picture>` for themes, not for width, so **check this on your phone**. The GitHub mobile app may render differently from a mobile browser.
- The dark panels are the same in light and dark themes by design.
- GitHub caches images. After an update, allow a few minutes or hard-refresh.
- No live statistics, third-party widgets or Actions workflow are used. The Activity section is a fixed record, so there is nothing to break or cache.
- If the animated SVG ever fails, replace the hero `<picture>` block with `<img src="./assets/hero.gif" width="100%" alt="Sandesh Kotwal">`. The GIF is desktop-shaped, and `hero-static.png` is the still.

## 8. Verification

Tested locally in Chromium, with an approximation of GitHub's page (not GitHub's own renderer):
- [x] All SVGs parse; every image path in the README exists
- [x] No broken images or horizontal overflow at 900px and 390px, dark and light
- [x] Hero animates when embedded as an image; its first frame is complete
- [x] Your six lab repos and the S.U.T.R.A. repo cloned successfully

After you push, check on GitHub:
- [ ] Hero animates
- [ ] Phone shows the narrow artwork
- [ ] Five navigation buttons jump to their sections
- [ ] S.U.T.R.A. card, contact buttons and LinkedIn open correctly
