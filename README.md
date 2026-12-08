# PocketTide 🌊 — Solana today, in plain words

**A daily Solana briefing for people who don't trade.** PocketTide turns
CoinGecko's Solana-ecosystem data into one friendly screen: a mood
(**Calm / Busy / Stormy**) with its thresholds printed next to it,
"what changed today" cards in ordinary sentences, the biggest movers
explained like a friend would, what people are searching for, and a
Solana network heartbeat — plus a copy-paste text version for
WhatsApp/Telegram and a watchlist that lives only on your device.

No charts to decode. No account. **No wallet connection, ever** —
PocketTide is read-only and will never ask for a seed phrase. That is a
deliberate consumer-safety choice: the #1 way newcomers lose crypto is
being trained to connect wallets to random sites. PocketTide trains the
opposite habit.

> PocketTide is a news-style summary for learning, **not financial
> advice**. Prices can fall as fast as they rise. Never spend money you
> cannot afford to lose.

![Mood and what changed](screenshots/01-mood-what-changed.png)
![Movers in plain words](screenshots/02-movers-plain-words.png)
![Share and watchlist](screenshots/03-share-watchlist.png)

## Quick start (Python 3.10+, zero dependencies)

```bash
# Live briefing (CoinGecko public API + Solana public RPC)
python3 -m pockettide briefing

# Offline, from the real capture recorded in this repo
python3 -m pockettide briefing --offline fixtures/live_capture.json

# Your local watchlist (stored in ~/.config/pockettide/watchlist.json)
python3 -m pockettide watch add solana
python3 -m pockettide watch list

# Tests
python3 -m unittest discover -s tests -v
```

Outputs in `out/`: `briefing.html` (self-contained shareable page —
inline CSS/JS, zero external requests, works offline, star coins into
browser `localStorage`, search, copy button), `digest.md`,
`digest.txt` (WhatsApp/Telegram paste-ready), `briefing.json`.

An optional free CoinGecko key raises rate limits: copy `.env.example`,
set `COINGECKO_API_KEY` in your environment (sent as
`x-cg-demo-api-key`; never written to cache filenames or logs). Responses
are disk-cached for 15 minutes and HTTP 429s are retried with polite
backoff, so a once-a-day briefing is gentle on the free tier.

## How the mood works (transparent by design)

Mood is the **median absolute 24h move** across ordinary
Solana-ecosystem coins, with published thresholds printed in every
briefing:

| Median move | Mood |
|---|---|
| under 2% | **Calm** |
| 2–5% | **Busy** |
| over 5% (or SOL itself moves ≥8%) | **Stormy** |

Direction ("leaning up / mixed / leaning down") comes from breadth —
the share of tracked coins that rose (≥60% / ≤40% cut-offs). Every
briefing shows the actual numbers behind its label.

Two honesty filters matter:

- **Dollar/treasury tokens and wrapped/staked copies are excluded from
  mood and movers** (they stay listed, tagged with the reason). The top
  of CoinGecko's `solana-ecosystem` category is full of USDT/USDC,
  tokenised treasuries and wrapped BTC/SOL; counting them would make
  every day look "calm" and let a copy of SOL headline as its own mover.
  In the recorded capture, 27 of 49 usable rows were excluded this way.
- **Movers must be sized** (market cap ≥ US$10M) so a tiny coin
  doubling on no volume can't fake a headline.

Plain-language choices: magnitude words instead of bare percentages
("moved noticeably down 3.5%"), colour always paired with words/arrows
(never colour alone), a glossary for every term used ("24h change",
"market cap", "epoch"), large type, dark-mode support, and a
"popular ≠ safe" warning on trending searches.

## How CoinGecko API is used

- `GET /coins/markets?category=solana-ecosystem&price_change_percentage=24h,7d`
  — the 50 largest Solana-ecosystem coins: price, 24h/7d change, market
  cap, volume. This is the raw material for mood, breadth, movers,
  watchlist and the coin list.
- `GET /search/trending` — most-searched coins, cross-checked against
  the Solana-ecosystem list so readers see which searches are actually
  Solana-related.
- Optional `COINGECKO_API_KEY`, 15-minute disk cache, 429 backoff.

## How Solana is used

- The briefing is **about the Solana ecosystem**: SOL is the anchor card
  ("what you pay tiny fees with when using Solana apps"), and every
  tracked coin is a Solana-ecosystem asset from CoinGecko's category.
- **Network heartbeat** via Solana's public JSON-RPC
  (`https://api.mainnet-beta.solana.com`, override with
  `SOLANA_RPC_URL`): `getHealth` + `getEpochInfo`, explained in plain
  words ("epoch = a longer chapter of 432,000 slots"). Read-only; if
  the RPC is unreachable the card says so gracefully instead of failing
  the briefing. (At fixture-capture time the public RPC timed out from
  the build environment, so the recorded fixture has `network: null`
  and shows exactly that graceful path; the RPC parsing is unit-tested
  and the endpoint was verified live separately.)

## Recorded real data

`fixtures/live_capture.json` is a **real capture** from the live
CoinGecko API on 2026-12-08T02:47:44Z (labelled in-file): SOL $59.24
(−3.47% 24h), mood **Calm, mixed** (22 ordinary coins counted, median
move 1.8%, 41% rose), biggest riser Starknet +9.1%, biggest faller
Jupiter −5.4%, trending led by Cash Cat / Bitcoin / Quantus. The
committed `out/` briefing and screenshots are built from this capture,
so judges can verify every number offline. Re-capture anytime with
`python3 -m pockettide capture-fixture fixtures/live_capture.json`.

## Project layout

```
pockettide/briefing.py   mood, plain-language sentences, cards, digests (pure logic)
pockettide/clients.py    CoinGecko client (cache/retry/key) + Solana RPC heartbeat
pockettide/render.py     self-contained HTML page (localStorage watchlist)
pockettide/watchlist.py  CLI watchlist (~/.config/pockettide/watchlist.json)
pockettide/__main__.py   CLI: briefing / watch / capture-fixture
tests/                   21 unit tests (mood thresholds, exclusions, retry, …)
fixtures/                real recorded API capture
screenshots/             submission screenshots (PIL render of the same data)
scripts_make_screenshots.py
```

## Roadmap (consumer-first)

- Localised briefings (Bahasa Indonesia first — the builder's community
  shares crypto news over WhatsApp, hence the paste-ready digest).
- "Explain like I'm five" per-coin pages from CoinGecko descriptions.
- Optional daily delivery via a user-owned bot/webhook; still no
  accounts, still no wallet.
- Accessibility pass with screen-reader testing.

## License

MIT — see `LICENSE`. Data by CoinGecko; Solana is a trademark of the
Solana Foundation. Not affiliated with either.
