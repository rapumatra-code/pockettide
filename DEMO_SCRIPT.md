# PocketTide demo script (≤3 minutes)

Tone: friendly, like showing a non-crypto friend. Screen: terminal +
`out/briefing.html` in a browser. Say the disclaimer out loud once.

**0:00–0:25 — The problem**
"Crypto dashboards are built for traders — charts, jargon, and a
'connect wallet' button. My family shares crypto news on WhatsApp, and
none of it is written for them. PocketTide is a daily Solana briefing
for people who don't trade. No account, and it never asks for a wallet."

**0:25–0:55 — Run it live**
```bash
python3 -m pockettide briefing
```
"One command. It pulls the 50 largest Solana-ecosystem coins and
trending searches from CoinGecko, checks Solana's network heartbeat
over public RPC, and writes a shareable page plus a text digest.
Python standard library only — zero dependencies."
(If live API is slow, use `--offline fixtures/live_capture.json` and say
it's a real capture from 8 December 2026.)

**0:55–1:40 — The briefing page** (open `out/briefing.html`)
"First thing: the mood — Calm, Busy or Stormy — and right under it,
exactly why: the median move, how many coins rose, and our published
thresholds. No black box. Dollar tokens and wrapped copies are excluded
and tagged, because they'd make every day look calm.
Then 'what changed today' in plain sentences: SOL's price, breadth,
biggest riser and faller among sized coins, what people are searching —
with a 'popular does not mean safe' warning — and the Solana heartbeat
explained in normal words."

**1:40–2:15 — Consumer features**
"Star coins you care about — saved only in your browser, no account.
Search the list. Every term we use is in the glossary at the bottom.
And the share button copies a short text briefing you can paste into
WhatsApp or Telegram — that's how this actually spreads." (Paste it
into a chat window to prove it.)

**2:15–2:45 — Trust & tests**
"PocketTide is read-only: it cannot move money and trains newcomers
*not* to connect wallets to random sites. It's a summary for learning,
not financial advice — printed on every briefing.
21 unit tests cover the mood thresholds, the exclusion filters, API
retry/caching, and that no 'buy now' language ever appears."
```bash
python3 -m unittest discover -s tests
```

**2:45–3:00 — Close**
"Next: Bahasa Indonesia briefings and per-coin explainers. PocketTide —
Solana today, in plain words. Thanks for watching!"
