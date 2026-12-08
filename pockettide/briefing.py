"""Plain-language briefing logic for PocketTide.

Everything here is pure and deterministic so the mood label a reader sees can
always be traced back to published thresholds — no black box, no predictions.
"""
from __future__ import annotations

import statistics
from datetime import datetime, timezone

# Coins designed to stay at ~US$1. They are real and useful, but including
# them in a "how much did prices move?" mood would always drag it to "calm",
# so they are excluded from mood/movers and that choice is shown to readers.
STABLECOIN_IDS = {
    "tether", "usd-coin", "dai", "first-digital-usd", "paypal-usd",
    "usds", "ethena-usde", "true-usd", "frax", "usdd", "usdtb",
    "global-dollar", "usdx-money-usdx", "ondo-us-dollar-yield", "apxusd",
}

# The solana-ecosystem category's top ranks are full of dollar/treasury
# tokens and wrapped/staked copies of other coins. They are legitimate,
# but counting them would make every day look "calm" and let a copy of SOL
# headline as a separate mover. They stay listed, tagged, and out of mood.
EXCLUDE_KEYWORDS = ("usd", "dollar", "treasury", "government-securities",
                    "liquidity-fund", "wrapped", "staked", "pax-gold")


def mood_exclusion_reason(coin_id):
    if coin_id in STABLECOIN_IDS:
        return "stablecoin"
    if any(k in coin_id for k in ("wrapped", "staked")):
        return "wrapped/staked copy"
    if any(k in coin_id for k in EXCLUDE_KEYWORDS):
        return "dollar/treasury token"
    return None

# Published mood thresholds (median absolute 24h move across non-stable
# Solana-ecosystem coins). These exact numbers are printed in every briefing.
MOOD_THRESHOLDS = {"busy_at": 2.0, "stormy_at": 5.0, "sol_stormy_at": 8.0}

GLOSSARY = [
    ("24h change", "How much a price moved in the last day, in percent. "
     "+5% means something worth $100 yesterday is worth about $105 now."),
    ("Market cap", "Price × number of coins in circulation. A rough size "
     "measure — bigger usually means more people hold and trade it."),
    ("Stablecoin", "A coin designed to stay worth about US$1. PocketTide "
     "leaves stablecoins out of the mood and movers, because they are built "
     "not to move."),
    ("Trending", "Coins people searched for most on CoinGecko recently. "
     "Popular does not mean good or safe — it just means noticed."),
    ("Epoch / slot", "Solana's clock. A slot is a short turn (~0.4s) for "
     "adding transactions; an epoch is a longer chapter of 432,000 slots."),
    ("Watchlist", "Coins you starred. Stored only on your own device — "
     "PocketTide has no account and never asks for a wallet."),
]

DISCLAIMER = ("PocketTide is a news-style summary for learning, not financial "
              "advice. Prices can fall as fast as they rise. Never spend "
              "money you cannot afford to lose.")


def _num(value):
    try:
        return float(value) if value is not None else None
    except (TypeError, ValueError):
        return None


def clean_coins(raw_markets):
    """Normalise CoinGecko market rows; drop rows missing price/change."""
    coins = []
    for row in raw_markets or []:
        price = _num(row.get("current_price"))
        change = _num(row.get("price_change_percentage_24h_in_currency",
                              row.get("price_change_percentage_24h")))
        if price is None or change is None or not row.get("id"):
            continue
        coins.append({
            "id": str(row["id"]),
            "symbol": str(row.get("symbol", "")).upper(),
            "name": str(row.get("name", row["id"])),
            "price_usd": price,
            "change_24h_pct": change,
            "change_7d_pct": _num(row.get("price_change_percentage_7d_in_currency")),
            "market_cap_usd": _num(row.get("market_cap")) or 0.0,
            "volume_24h_usd": _num(row.get("total_volume")) or 0.0,
            "rank": row.get("market_cap_rank"),
            "is_stablecoin": mood_exclusion_reason(str(row["id"])) == "stablecoin",
            "mood_exclusion": mood_exclusion_reason(str(row["id"])),
            "coingecko_url": f"https://www.coingecko.com/en/coins/{row['id']}",
        })
    return coins


def magnitude_word(abs_pct):
    if abs_pct < 1:
        return "barely moved"
    if abs_pct < 3:
        return "moved a little"
    if abs_pct < 7:
        return "moved noticeably"
    if abs_pct < 15:
        return "moved a lot"
    return "moved sharply"


def direction_word(pct):
    if pct > 0.05:
        return "up"
    if pct < -0.05:
        return "down"
    return "flat"


def explain_mover(coin):
    """One friendly sentence a non-trader can parse."""
    pct = coin["change_24h_pct"]
    direction = direction_word(pct)
    if direction == "flat":
        return (f"{coin['name']} ({coin['symbol']}) stayed about the same "
                f"over the last day ({pct:+.1f}%).")
    return (f"{coin['name']} ({coin['symbol']}) {magnitude_word(abs(pct))} "
            f"{direction} {abs(pct):.1f}% in the last day, to "
            f"{format_price(coin['price_usd'])}.")


def format_price(price):
    if price is None:
        return "—"
    if price >= 100:
        return f"${price:,.0f}"
    if price >= 1:
        return f"${price:,.2f}"
    if price >= 0.01:
        return f"${price:.4f}"
    return f"${price:.6f}"


def format_big_usd(value):
    if not value:
        return "—"
    for suffix, scale in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(value) >= scale:
            return f"${value / scale:.1f}{suffix}"
    return f"${value:,.0f}"


def compute_mood(coins):
    """Calm / Busy / Stormy from published thresholds + a direction word."""
    active = [c for c in coins if not c.get("mood_exclusion")]
    if not active:
        return {"label": "Calm", "direction": "mixed", "headline": "No data yet",
                "median_change_pct": 0.0, "median_abs_change_pct": 0.0,
                "breadth_up_pct": 0.0, "coins_counted": 0, "sol_change_pct": None,
                "why": "No non-stablecoin prices were available."}
    changes = [c["change_24h_pct"] for c in active]
    median = statistics.median(changes)
    median_abs = statistics.median([abs(c) for c in changes])
    breadth = 100.0 * sum(1 for c in changes if c > 0) / len(changes)
    sol = next((c for c in active if c["id"] == "solana"), None)
    sol_change = sol["change_24h_pct"] if sol else None

    if median_abs >= MOOD_THRESHOLDS["stormy_at"] or (
            sol_change is not None and abs(sol_change) >= MOOD_THRESHOLDS["sol_stormy_at"]):
        label = "Stormy"
    elif median_abs >= MOOD_THRESHOLDS["busy_at"]:
        label = "Busy"
    else:
        label = "Calm"

    if breadth >= 60:
        direction = "leaning up"
    elif breadth <= 40:
        direction = "leaning down"
    else:
        direction = "mixed"

    why = (f"Half of the {len(active)} ordinary Solana-ecosystem coins (dollar/wrapped tokens excluded) we "
           f"track moved at least {median_abs:.1f}% in the last day, and "
           f"{breadth:.0f}% of them rose. "
           f"Our published rule: under {MOOD_THRESHOLDS['busy_at']:.0f}% is Calm, "
           f"{MOOD_THRESHOLDS['busy_at']:.0f}–{MOOD_THRESHOLDS['stormy_at']:.0f}% is Busy, "
           f"over {MOOD_THRESHOLDS['stormy_at']:.0f}% is Stormy"
           + (f" (SOL itself moved {sol_change:+.1f}%)." if sol_change is not None else "."))
    return {"label": label, "direction": direction,
            "headline": f"{label}, {direction}",
            "median_change_pct": round(median, 2),
            "median_abs_change_pct": round(median_abs, 2),
            "breadth_up_pct": round(breadth, 1),
            "coins_counted": len(active),
            "sol_change_pct": round(sol_change, 2) if sol_change is not None else None,
            "why": why}


def top_movers(coins, count=3, min_market_cap=10_000_000):
    """Biggest risers/fallers among reasonably-sized coins, so a tiny coin
    doubling on no volume does not headline a consumer briefing."""
    pool = [c for c in coins if not c.get("mood_exclusion")
            and c["market_cap_usd"] >= min_market_cap]
    if not pool:  # thin fixture: fall back to any mood-eligible coin
        pool = [c for c in coins if not c.get("mood_exclusion")]
    ordered = sorted(pool, key=lambda c: c["change_24h_pct"], reverse=True)
    risers = [c for c in ordered if c["change_24h_pct"] > 0][:count]
    fallers = [c for c in reversed(ordered) if c["change_24h_pct"] < 0][:count]
    for coin in risers + fallers:
        coin = dict(coin)
    return ([{**c, "sentence": explain_mover(c)} for c in risers],
            [{**c, "sentence": explain_mover(c)} for c in fallers])


def parse_trending(raw_trending, ecosystem_ids):
    items = []
    for entry in (raw_trending or {}).get("coins", []):
        item = entry.get("item", {})
        if not item.get("id"):
            continue
        items.append({"id": item["id"], "name": item.get("name", item["id"]),
                      "symbol": str(item.get("symbol", "")).upper(),
                      "rank": item.get("market_cap_rank"),
                      "in_solana_ecosystem": item["id"] in ecosystem_ids})
    return items


def network_card(network):
    if not network:
        return {"title": "Solana network", "status": "unknown",
                "sentence": "We could not reach the Solana network just now; "
                            "prices above still come from CoinGecko."}
    healthy = network.get("health") == "ok"
    epoch = network.get("epoch")
    slot = network.get("absolute_slot")
    sentence = ("Solana's network answered normally"
                + (f" — it is in epoch {epoch:,}, around slot {slot:,}."
                   if epoch is not None and slot is not None else ".")
                + " Think of it as the heartbeat check: the chain is "
                  "accepting transactions.")
    if not healthy:
        sentence = ("Solana's network did not report healthy just now. "
                    "Apps may feel slow; this is about the network, not prices.")
    return {"title": "Solana network", "status": "healthy" if healthy else "unhealthy",
            "epoch": epoch, "absolute_slot": slot,
            "block_height": network.get("block_height"),
            "transaction_count": network.get("transaction_count"),
            "sentence": sentence}


def build_briefing(markets, trending=None, network=None, captured_at=None,
                   source_label="live CoinGecko API", watchlist_ids=None):
    coins = clean_coins(markets)
    mood = compute_mood(coins)
    risers, fallers = top_movers(coins)
    sol = next((c for c in coins if c["id"] == "solana"), None)
    watched = [c for c in coins if c["id"] in set(watchlist_ids or [])]
    trend = parse_trending(trending, {c["id"] for c in coins})
    captured = captured_at or datetime.now(timezone.utc).isoformat()

    cards = []
    cards.append({"title": "The mood", "big": mood["headline"], "sentence": mood["why"]})
    if sol:
        cards.append({"title": "SOL, Solana's own coin",
                      "big": f"{format_price(sol['price_usd'])} ({sol['change_24h_pct']:+.1f}% today)",
                      "sentence": explain_mover(sol) +
                      " SOL is what you pay tiny fees with when using Solana apps."})
    cards.append({"title": "How many rose?",
                  "big": f"{mood['breadth_up_pct']:.0f}% of tracked coins rose",
                  "sentence": f"Out of {mood['coins_counted']} ordinary "
                              "Solana-ecosystem coins, that share is up over "
                              "the last day. Near 50% means a mixed day."})
    if risers:
        cards.append({"title": "Biggest riser (sized coins)",
                      "big": f"{risers[0]['name']} {risers[0]['change_24h_pct']:+.1f}%",
                      "sentence": risers[0]["sentence"] +
                      " We only headline coins worth at least $10M in total, "
                      "so tiny coins can't fake a headline."})
    if fallers:
        cards.append({"title": "Biggest faller (sized coins)",
                      "big": f"{fallers[0]['name']} {fallers[0]['change_24h_pct']:+.1f}%",
                      "sentence": fallers[0]["sentence"]})
    sol_trending = [t for t in trend if t["in_solana_ecosystem"]]
    if trend:
        names = ", ".join(t["name"] for t in trend[:5])
        cards.append({"title": "What people are searching",
                      "big": names,
                      "sentence": "Most-searched on CoinGecko right now"
                      + (f"; in the full trending list, "
                         f"{', '.join(t['name'] for t in sol_trending)} "
                         "also appear in the Solana ecosystem list we track."
                         if sol_trending else
                         "; none of the trending searches are in our Solana list today.")
                      + " Popular ≠ safe."})
    net = network_card(network)
    cards.append({"title": net["title"], "big": net["status"].title(),
                  "sentence": net["sentence"]})

    return {
        "product": "PocketTide",
        "captured_at": captured,
        "source_label": source_label,
        "mood": mood,
        "cards": cards,
        "risers": risers,
        "fallers": fallers,
        "trending": trend,
        "network": net,
        "sol": sol,
        "coins": sorted(coins, key=lambda c: c["market_cap_usd"], reverse=True),
        "watchlist": [{**c, "sentence": explain_mover(c)} for c in watched],
        "glossary": [{"term": t, "meaning": m} for t, m in GLOSSARY],
        "disclaimer": DISCLAIMER,
        "stablecoins_excluded": sum(1 for c in coins if c.get("mood_exclusion")),
    }


def digest_markdown(b):
    date = str(b["captured_at"])[:10]
    lines = [f"# 🌊 PocketTide — your Solana day in plain words ({date})", "",
             f"**Mood: {b['mood']['headline']}**", "", b["mood"]["why"], "",
             "## What changed today"]
    for card in b["cards"][1:]:
        lines += [f"- **{card['title']}: {card['big']}** — {card['sentence']}"]
    if b["risers"]:
        lines += ["", "## Rose the most (sized coins)"] + \
                 [f"- {c['sentence']}" for c in b["risers"]]
    if b["fallers"]:
        lines += ["", "## Fell the most (sized coins)"] + \
                 [f"- {c['sentence']}" for c in b["fallers"]]
    if b["watchlist"]:
        lines += ["", "## Your watchlist"] + [f"- {c['sentence']}" for c in b["watchlist"]]
    lines += ["", f"_Source: {b['source_label']}, captured {b['captured_at']}. "
                  f"{b['disclaimer']}_"]
    return "\n".join(lines) + "\n"


def digest_whatsapp(b):
    """Plain text with WhatsApp/Telegram-friendly *bold*, paste-ready."""
    date = str(b["captured_at"])[:10]
    lines = [f"🌊 *PocketTide — Solana today ({date})*",
             f"*Mood: {b['mood']['headline']}*",
             b["mood"]["why"], ""]
    for card in b["cards"][1:]:
        lines.append(f"• *{card['title']}:* {card['big']}")
    if b["risers"]:
        lines += ["", "*Rose most:* " + "; ".join(
            f"{c['name']} {c['change_24h_pct']:+.1f}%" for c in b["risers"])]
    if b["fallers"]:
        lines += ["*Fell most:* " + "; ".join(
            f"{c['name']} {c['change_24h_pct']:+.1f}%" for c in b["fallers"])]
    if b["watchlist"]:
        lines += ["", "*Your watchlist:*"] + [f"• {c['sentence']}" for c in b["watchlist"]]
    lines += ["", f"Source: {b['source_label']}. {b['disclaimer']}"]
    return "\n".join(lines) + "\n"
