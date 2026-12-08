"""CLI:  python3 -m pockettide briefing [--offline fixtures/live_capture.json]
         python3 -m pockettide watch add|remove|list [coin-id]
         python3 -m pockettide capture-fixture fixtures/live_capture.json
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import watchlist as wl
from .briefing import build_briefing, digest_markdown, digest_whatsapp
from .clients import CoinGeckoClient, FetchError, solana_network_status
from .render import render_html


def fetch_live(per_page=50):
    client = CoinGeckoClient()
    markets = client.solana_ecosystem_markets(per_page=per_page)
    try:
        trending = client.trending()
    except FetchError:
        trending = None
    try:
        network = solana_network_status(
            rpc_url=os.environ.get("SOLANA_RPC_URL",
                                   "https://api.mainnet-beta.solana.com"))
    except Exception:  # heartbeat is a bonus card, never a blocker
        network = None
    return markets, trending, network


def cmd_briefing(args):
    if args.offline:
        fixture = json.loads(Path(args.offline).read_text())
        markets, trending, network = (fixture["markets"], fixture.get("trending"),
                                      fixture.get("network"))
        captured = fixture.get("captured_at")
        source = fixture.get("source_label", f"recorded fixture {args.offline}")
    else:
        markets, trending, network = fetch_live(args.per_page)
        captured, source = None, "live CoinGecko API + Solana public RPC"
    briefing = build_briefing(markets, trending, network, captured_at=captured,
                              source_label=source,
                              watchlist_ids=wl.load(args.watchlist))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "briefing.html").write_text(render_html(briefing))
    (out / "digest.md").write_text(digest_markdown(briefing))
    (out / "digest.txt").write_text(digest_whatsapp(briefing))
    (out / "briefing.json").write_text(json.dumps(briefing, indent=2))
    print(f"PocketTide mood: {briefing['mood']['headline']} "
          f"({briefing['mood']['coins_counted']} coins counted, "
          f"{briefing['stablecoins_excluded']} dollar/wrapped tokens excluded)")
    if briefing["sol"]:
        sol = briefing["sol"]
        print(f"SOL ${sol['price_usd']:,.2f} ({sol['change_24h_pct']:+.2f}% 24h)")
    print(f"Wrote {out}/briefing.html, digest.md, digest.txt, briefing.json")
    print("Not financial advice — a plain-language summary for learning.")
    return 0


def cmd_capture(args):
    markets, trending, network = fetch_live(args.per_page)
    fixture = {
        "captured_at": datetime.now(timezone.utc).isoformat(),
        "source_label": "REAL live capture: CoinGecko solana-ecosystem markets "
                        "+ search/trending + Solana public RPC",
        "markets": markets, "trending": trending, "network": network,
    }
    Path(args.path).parent.mkdir(parents=True, exist_ok=True)
    Path(args.path).write_text(json.dumps(fixture, indent=2))
    print(f"Captured {len(markets)} market rows -> {args.path} "
          f"at {fixture['captured_at']}")
    return 0


def cmd_watch(args):
    if args.action == "add":
        print("Watching:", ", ".join(wl.add(args.coin_id, args.watchlist)) or "(none)")
    elif args.action == "remove":
        print("Watching:", ", ".join(wl.remove(args.coin_id, args.watchlist)) or "(none)")
    else:
        print("Watching:", ", ".join(wl.load(args.watchlist)) or "(none yet — "
              "try: python3 -m pockettide watch add solana)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pockettide", description=__doc__)
    sub = parser.add_subparsers(dest="command")
    b = sub.add_parser("briefing", help="build today's briefing (default)")
    b.add_argument("--offline", help="build from a recorded fixture JSON instead of live APIs")
    b.add_argument("--out", default="out")
    b.add_argument("--per-page", type=int, default=50)
    b.add_argument("--watchlist", default=str(wl.DEFAULT_PATH))
    c = sub.add_parser("capture-fixture", help="record a real live API capture as a fixture")
    c.add_argument("path")
    c.add_argument("--per-page", type=int, default=50)
    w = sub.add_parser("watch", help="manage your local watchlist")
    w.add_argument("action", choices=["add", "remove", "list"])
    w.add_argument("coin_id", nargs="?", help="CoinGecko id, e.g. solana")
    w.add_argument("--watchlist", default=str(wl.DEFAULT_PATH))
    args = parser.parse_args(argv)
    if args.command == "capture-fixture":
        return cmd_capture(args)
    if args.command == "watch":
        if args.action in ("add", "remove") and not args.coin_id:
            parser.error("watch add/remove needs a coin id")
        return cmd_watch(args)
    if not hasattr(args, "offline"):  # bare `python3 -m pockettide`
        args = parser.parse_args(["briefing"])
    try:
        return cmd_briefing(args)
    except FetchError as exc:
        print(f"Could not fetch live data ({exc}).\n"
              "Tip: retry in a minute, set COINGECKO_API_KEY, or run offline:\n"
              "  python3 -m pockettide briefing --offline fixtures/live_capture.json",
              file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
