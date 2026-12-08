"""Render 3 submission screenshots (PNG) from out/briefing.json via PIL.

No headless browser is available in the build environment, so these are
faithful renderings of the exact same briefing data that
out/briefing.html shows in any browser. Run the briefing first:
  python3 -m pockettide briefing --offline fixtures/live_capture.json
  python3 scripts_make_screenshots.py
"""
import json
import textwrap
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

B = json.loads(Path("out/briefing.json").read_text())
PAPER, CARD, INK, MUTED, LINE = (255, 250, 242), (255, 255, 255), (23, 36, 43), (91, 107, 115), (232, 221, 203)
MOOD = {"Calm": (14, 124, 102), "Busy": (178, 106, 0), "Stormy": (179, 38, 30)}[B["mood"]["label"]]
MOOD_BG = {"Calm": (227, 244, 238), "Busy": (253, 240, 220), "Stormy": (251, 231, 229)}[B["mood"]["label"]]
UP, DOWN = (14, 124, 102), (179, 38, 30)


def font(size, bold=False):
    name = "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/{name}", size)


def canvas(title, sub):
    img = Image.new("RGB", (1280, 800), PAPER)
    d = ImageDraw.Draw(img)
    d.text((48, 34), title, font=font(38, True), fill=INK)
    d.text((48, 86), sub, font=font(19), fill=MUTED)
    d.text((48, 756), "PocketTide · real CoinGecko capture · not financial advice · "
                      "same data renders as out/briefing.html", font=font(16), fill=MUTED)
    return img, d


def card(d, x, y, w, h, fill=CARD, outline=LINE):
    d.rounded_rectangle([x, y, x + w, y + h], 18, fill=fill, outline=outline, width=2)


def wrapped(d, text, x, y, width_chars, size=19, fill=INK, bold=False, leading=27):
    for line in textwrap.wrap(text, width_chars):
        d.text((x, y), line, font=font(size, bold), fill=fill)
        y += leading
    return y


sub = f"Solana today, in plain words · captured {B['captured_at'][:16].replace('T', ' ')} UTC"

# 1 — mood + what changed
img, d = canvas("PocketTide — your Solana day briefing", sub)
card(d, 48, 128, 1184, 190, fill=MOOD_BG, outline=MOOD)
d.text((80, 150), f"Mood: {B['mood']['headline']}", font=font(44, True), fill=MOOD)
wrapped(d, B["mood"]["why"], 80, 214, 108, 19, INK)
x = 48
for c in B["cards"][1:4]:
    card(d, x, 344, 378, 252)
    d.text((x + 24, 366), c["title"].upper()[:34], font=font(15, True), fill=MUTED)
    wrapped(d, c["big"], x + 24, 396, 26, 23, INK, bold=True, leading=30)
    wrapped(d, c["sentence"], x + 24, 442, 38, 17, MUTED, leading=24)
    x += 403
wrapped(d, "No charts to decode, no wallet to connect. One screen a non-trader "
           "can read with morning coffee.", 48, 626, 105, 21, INK, bold=True)
img.save("screenshots/01-mood-what-changed.png")

# 2 — movers in plain sentences + trending
img, d = canvas("Movers, explained like a friend would", sub)
for i, (title, movers, colour) in enumerate(
        [("Rose the most (sized coins)", B["risers"], UP),
         ("Fell the most (sized coins)", B["fallers"], DOWN)]):
    x = 48 + i * 604
    card(d, x, 128, 580, 380)
    d.text((x + 26, 150), title, font=font(25, True), fill=colour)
    y = 202
    for m in movers:
        d.text((x + 26, y), f"{m['name']}  {m['change_24h_pct']:+.1f}%",
               font=font(22, True), fill=INK)
        y = wrapped(d, m["sentence"], x + 26, y + 34, 52, 17, MUTED, leading=24) + 18
card(d, 48, 536, 1184, 170)
d.text((74, 558), "What people are searching (CoinGecko trending)", font=font(24, True), fill=INK)
names = "   ·   ".join(t["name"] + ("  [Solana list]" if t["in_solana_ecosystem"] else "")
                       for t in B["trending"][:6])
wrapped(d, names, 74, 606, 100, 20, MUTED)
wrapped(d, "Popular does not mean safe — PocketTide says so, every time.", 74, 660, 100, 18, INK)
img.save("screenshots/02-movers-plain-words.png")

# 3 — shareable digest + watchlist + glossary
img, d = canvas("Share it on WhatsApp, star your coins", sub)
card(d, 48, 128, 700, 578)
d.text((74, 150), "Copy-paste text briefing", font=font(25, True), fill=INK)
digest = Path("out/digest.txt").read_text().replace("🌊 ", "").splitlines()
y = 196
for line in digest[:14]:
    for part in textwrap.wrap(line, 62) or [""]:
        d.text((74, y), part, font=font(16), fill=INK)
        y += 23
card(d, 772, 128, 460, 270)
d.text((798, 150), "Your watchlist", font=font(25, True), fill=INK)
y = 196
for w in B["watchlist"] or []:
    y = wrapped(d, "★ " + w["sentence"], 798, y, 42, 17, MUTED, leading=24) + 10
if not B["watchlist"]:
    y = wrapped(d, "Star coins in the page; they are saved only in your browser.",
                798, y, 42, 17, MUTED)
card(d, 772, 422, 460, 284)
d.text((798, 444), "Words, explained", font=font(25, True), fill=INK)
y = 492
for g in B["glossary"][:2]:
    d.text((798, y), g["term"], font=font(19, True), fill=INK)
    y = wrapped(d, g["meaning"], 798, y + 28, 44, 16, MUTED, leading=22) + 12
img.save("screenshots/03-share-watchlist.png")
print("screenshots done:", sorted(p.name for p in Path("screenshots").glob("*.png")))
