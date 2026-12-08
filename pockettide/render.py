"""Render the shareable, self-contained briefing page.

One HTML file, inline CSS/JS, zero external requests — it works offline,
can be sent as a file, and the watchlist lives in the reader's browser
(localStorage), never on a server. No account, no wallet prompt, ever.
"""
from __future__ import annotations

import html
import json

from .briefing import digest_whatsapp, format_big_usd, format_price

MOOD_STYLE = {  # colour is decoration only; the word always carries meaning
    "Calm": ("#0e7c66", "#e3f4ee", "〰"),
    "Busy": ("#b26a00", "#fdf0dc", "≋"),
    "Stormy": ("#b3261e", "#fbe7e5", "≋≋"),
}


def _esc(value):
    return html.escape(str(value), quote=True)


def _coin_row(coin):
    pct = coin["change_24h_pct"]
    arrow = "▲ up" if pct > 0.05 else "▼ down" if pct < -0.05 else "● flat"
    cls = "up" if pct > 0.05 else "down" if pct < -0.05 else "flat"
    stable = (f' <span class="tag">{_esc(coin["mood_exclusion"])} · left out of mood</span>'
              if coin.get("mood_exclusion") else "")
    return f"""<li class="coin" data-id="{_esc(coin['id'])}" data-name="{_esc((coin['name'] + ' ' + coin['symbol']).lower())}">
  <button class="star" data-star="{_esc(coin['id'])}" aria-label="Star {_esc(coin['name'])}">☆</button>
  <span class="avatar" aria-hidden="true">{_esc(coin['symbol'][:2])}</span>
  <span class="coin-main"><a href="{_esc(coin['coingecko_url'])}">{_esc(coin['name'])}</a>
    <small>{_esc(coin['symbol'])} · size {format_big_usd(coin['market_cap_usd'])}{stable}</small></span>
  <span class="coin-nums"><strong>{format_price(coin['price_usd'])}</strong>
    <small class="{cls}">{arrow} {abs(pct):.1f}% today</small></span></li>"""


def _mover_list(title, movers):
    if not movers:
        return ""
    items = "".join(
        f'<li><strong>{_esc(c["name"])} {c["change_24h_pct"]:+.1f}%</strong>'
        f'<p>{_esc(c["sentence"])}</p></li>' for c in movers)
    return f'<section class="panel"><h2>{_esc(title)}</h2><ul class="movers">{items}</ul></section>'


def render_html(b):
    colour, bg, glyph = MOOD_STYLE.get(b["mood"]["label"], MOOD_STYLE["Calm"])
    cards = "".join(
        f'<article class="card"><h3>{_esc(c["title"])}</h3>'
        f'<p class="big">{_esc(c["big"])}</p><p>{_esc(c["sentence"])}</p></article>'
        for c in b["cards"][1:])
    coins = "".join(_coin_row(c) for c in b["coins"])
    glossary = "".join(
        f"<dt>{_esc(g['term'])}</dt><dd>{_esc(g['meaning'])}</dd>" for g in b["glossary"])
    digest = digest_whatsapp(b)
    date = str(b["captured_at"])[:10]
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>PocketTide — Solana today, in plain words ({_esc(date)})</title>
<style>
:root{{--ink:#17242b;--muted:#5b6b73;--paper:#fffaf2;--card:#fff;--line:#e8ddcb;
--mood:{colour};--mood-bg:{bg}}}
*{{box-sizing:border-box}} body{{margin:0;font:18px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;
background:var(--paper);color:var(--ink)}}
main{{max-width:880px;margin:0 auto;padding:24px 18px 64px}}
header .kicker{{letter-spacing:.14em;text-transform:uppercase;font-size:13px;color:var(--muted)}}
h1{{font-size:40px;line-height:1.1;margin:6px 0}} h2{{font-size:26px;margin:0 0 12px}}
.mood{{background:var(--mood-bg);border:2px solid var(--mood);border-radius:20px;padding:22px;margin:20px 0}}
.mood .glyph{{font-size:34px;color:var(--mood)}} .mood .headline{{font-size:38px;font-weight:800;color:var(--mood)}}
.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px}}
.card,.panel{{background:var(--card);border:1px solid var(--line);border-radius:16px;padding:18px}}
.card h3{{margin:0 0 6px;font-size:15px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted)}}
.card .big{{font-size:22px;font-weight:700;margin:0 0 8px}} p{{margin:0 0 10px}}
section{{margin-top:28px}} ul{{list-style:none;margin:0;padding:0}}
.movers li{{border-top:1px solid var(--line);padding:10px 0}} .movers p{{color:var(--muted);margin:2px 0 0}}
.coin{{display:flex;align-items:center;gap:12px;padding:10px 4px;border-top:1px solid var(--line)}}
.avatar{{width:42px;height:42px;border-radius:50%;background:var(--mood-bg);color:var(--mood);
display:grid;place-items:center;font-weight:800;font-size:14px;flex:none}}
.coin-main{{flex:1;display:flex;flex-direction:column}} .coin-main a{{color:inherit;font-weight:700;text-decoration:none}}
small{{color:var(--muted)}} .coin-nums{{text-align:right;display:flex;flex-direction:column}}
.up{{color:#0e7c66}} .down{{color:#b3261e}} .tag{{background:#eef2f3;border-radius:8px;padding:1px 7px}}
.star{{font-size:24px;background:none;border:0;cursor:pointer;color:#b26a00;padding:4px}}
.star.on{{color:#e09f00}} input[type=search]{{width:100%;padding:12px 14px;font-size:17px;
border:1px solid var(--line);border-radius:12px;margin-bottom:8px}}
button.action{{background:var(--mood);color:#fff;border:0;border-radius:12px;padding:12px 18px;
font-size:17px;font-weight:700;cursor:pointer}} textarea{{width:100%;min-height:180px;font:15px/1.5 monospace;
border:1px solid var(--line);border-radius:12px;padding:12px;margin-top:10px}}
dt{{font-weight:700;margin-top:12px}} dd{{margin:2px 0 0;color:var(--muted)}}
footer{{margin-top:36px;color:var(--muted);font-size:15px;border-top:1px solid var(--line);padding-top:16px}}
@media (prefers-color-scheme:dark){{:root{{--ink:#eef3f1;--muted:#a7b6ba;--paper:#121a1e;--card:#1a262c;--line:#2c3d44}}}}
</style></head><body><main>
<header><p class="kicker">PocketTide · daily Solana briefing for humans</p>
<h1>Solana today, in plain words</h1>
<p>{_esc(date)} · Source: {_esc(b['source_label'])} · captured {_esc(b['captured_at'])}</p></header>

<div class="mood" id="mood"><span class="glyph" aria-hidden="true">{glyph}</span>
<div class="headline">Mood: {_esc(b['mood']['headline'])}</div>
<p>{_esc(b['mood']['why'])}</p>
<p><small>{b['stablecoins_excluded']} dollar/treasury tokens and wrapped/staked copies were
left out of the mood on purpose — they are designed to track $1 or another coin. Thresholds are published above, not a secret recipe.</small></p></div>

<section id="changed"><h2>What changed today</h2><div class="grid">{cards}</div></section>

<div id="movers">{_mover_list("Rose the most (sized coins only)", b["risers"])}
{_mover_list("Fell the most (sized coins only)", b["fallers"])}</div>

<section class="panel" id="share"><h2>Share this briefing</h2>
<p>Copy a short text version and paste it into WhatsApp or Telegram — no link, no sign-up for your friends.</p>
<button class="action" id="copy">Copy text briefing</button>
<textarea id="digest" readonly>{_esc(digest)}</textarea></section>

<section class="panel" id="watchlist"><h2>Solana-ecosystem coins</h2>
<p>Tap ☆ to star coins you care about. Stars are saved <strong>only in this browser</strong>
(localStorage) — PocketTide has no account and never asks for a wallet or seed phrase.</p>
<input type="search" id="search" placeholder="Search a coin name…" aria-label="Search coins">
<label><input type="checkbox" id="only-starred"> Show only my starred coins</label>
<ul id="coins">{coins}</ul></section>

<section class="panel" id="glossary"><h2>Words we used, explained</h2><dl>{glossary}</dl></section>

<footer><p>{_esc(b['disclaimer'])}</p>
<p>Data: CoinGecko (solana-ecosystem markets + trending) and Solana public RPC heartbeat.
PocketTide is read-only: it cannot move money and will never ask you to connect a wallet.</p></footer>
</main>
<script>
const KEY="pockettide-watchlist";
const load=()=>{{try{{return new Set(JSON.parse(localStorage.getItem(KEY)||"[]"))}}catch(e){{return new Set()}}}};
let starred=load();
function paint(){{document.querySelectorAll("[data-star]").forEach(btn=>{{
  const on=starred.has(btn.dataset.star);btn.textContent=on?"★":"☆";btn.classList.toggle("on",on);}});
  const q=document.getElementById("search").value.toLowerCase();
  const only=document.getElementById("only-starred").checked;
  document.querySelectorAll(".coin").forEach(row=>{{
    row.style.display=(!q||row.dataset.name.includes(q))&&(!only||starred.has(row.dataset.id))?"":"none";}});}}
document.querySelectorAll("[data-star]").forEach(btn=>btn.addEventListener("click",()=>{{
  starred.has(btn.dataset.star)?starred.delete(btn.dataset.star):starred.add(btn.dataset.star);
  localStorage.setItem(KEY,JSON.stringify([...starred]));paint();}}));
document.getElementById("search").addEventListener("input",paint);
document.getElementById("only-starred").addEventListener("change",paint);
document.getElementById("copy").addEventListener("click",async()=>{{
  const box=document.getElementById("digest");
  try{{await navigator.clipboard.writeText(box.value);}}catch(e){{box.select();document.execCommand("copy");}}
  document.getElementById("copy").textContent="Copied ✓ paste it anywhere";}});
paint();
</script></body></html>
"""
