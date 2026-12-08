# Superteam Earn — Long Tail hackathon, Consumer Apps track

Deadline: **2026-12-15 23:59 UTC** · Track 1st prize: US$3,000 USDC ·
Submit as: `gold-crowded-18` · Distinct from TailScope (AI Agents) and
SectorTide (Analytics) — different project per track.

## Paste-ready form fields

**Project name:** PocketTide — Solana today, in plain words

**One-liner:** A daily Solana briefing for non-traders: a Calm/Busy/Stormy
mood with published thresholds, "what changed today" in ordinary
sentences, a device-only watchlist, and a WhatsApp-ready text digest.
No account, no wallet connection, ever.

**Description:**
Crypto dashboards are built for traders. PocketTide is built for the
friend who gets crypto news forwarded on WhatsApp. One command pulls
CoinGecko's Solana-ecosystem markets (top 50) and trending searches,
checks Solana's network heartbeat via public RPC (getHealth /
getEpochInfo), and produces: (1) a self-contained HTML briefing page —
mood with transparent thresholds, plain-language cards, sized-coin
movers explained in sentences, trending with a "popular ≠ safe"
warning, glossary, star-to-watchlist saved only in the browser; and
(2) a paste-ready text digest for WhatsApp/Telegram. Dollar/treasury
tokens and wrapped/staked copies are excluded from the mood (and tagged
in the list) so every day doesn't fake "calm". Python standard library
only, zero dependencies, optional free CoinGecko API key, disk cache +
429 backoff. Read-only by design: it never asks for a wallet, training
newcomers in the safest habit. Not financial advice — printed on every
briefing. A real live API capture (2026-12-08) is committed as a
fixture so every number is verifiable offline; 21 unit tests pass.

**How CoinGecko API is used:** `/coins/markets?category=solana-ecosystem`
(price, 24h/7d change, market cap, volume for mood/breadth/movers/
watchlist) and `/search/trending` (cross-checked against the Solana
list). Optional `COINGECKO_API_KEY` header, 15-min cache, 429 retry.

**How Solana is used:** The product is a Solana-ecosystem briefing (SOL
anchor card + ecosystem coins), with a read-only network heartbeat from
Solana public RPC explained in plain words (epoch/slot glossary).

**Tech stack:** Python 3 stdlib only; generated self-contained HTML/CSS/JS.

**GitHub repo:** https://github.com/rapumatra-code/pockettide  ← create + push (step below), then paste

**Demo video:** ← upload (step below), then paste YouTube link

**Screenshots:** `screenshots/01-mood-what-changed.png`,
`02-movers-plain-words.png`, `03-share-watchlist.png` (in repo)

## Steps only Rama can do

1. **Create public GitHub repo** `pockettide` under `rapumatra-code`
   (github.com/new, public, no README/gitignore — repo already has them).
2. **Push** (from this folder; Muse can run this if GitHub connector
   access allows, otherwise Rama runs):
   ```bash
   cd ~/workspace/bounties/superteam-long-tail-consumer
   git remote add origin https://github.com/rapumatra-code/pockettide.git
   git push -u origin main
   ```
3. **Demo video:** record ≤3 min following `DEMO_SCRIPT.md` (or ask Muse
   to generate it like TailScope's), upload to YouTube (unlisted is
   fine), disclose AI narration if used.
4. **Submit** on Superteam Earn → Long Tail hackathon → **Consumer Apps**
   track as `gold-crowded-18`, paste the fields above + repo + video
   links, before **2026-12-15 23:59 UTC** (2026-12-16 06:59 WIB).
5. Screenshot the "Submission created successfully" confirmation.

No spending, no wallet signing, no KYC needed for submission itself.
Prize (if placed) pays USDC to the Phantom Solana wallet already on the
Superteam profile.
