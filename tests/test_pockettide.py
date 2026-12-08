import json
import tempfile
import unittest
from pathlib import Path

from pockettide import watchlist as wl
from pockettide.briefing import (build_briefing, clean_coins, compute_mood,
                                 digest_markdown, digest_whatsapp,
                                 explain_mover, magnitude_word, top_movers)
from pockettide.clients import CoinGeckoClient, FetchError, solana_network_status
from pockettide.render import render_html


def row(cid, change, mcap=100_000_000, price=10.0, name=None):
    return {"id": cid, "symbol": cid[:4], "name": name or cid.title(),
            "current_price": price, "market_cap": mcap, "total_volume": 1_000_000,
            "market_cap_rank": 10,
            "price_change_percentage_24h_in_currency": change,
            "price_change_percentage_7d_in_currency": change * 2}


def sample_markets():
    return [row("solana", 3.0, 30_000_000_000, 150.0, "Solana"),
            row("tether", 0.01, 100_000_000_000, 1.0, "Tether"),
            row("jupiter-exchange-solana", 9.0, 2_000_000_000, 0.8, "Jupiter"),
            row("raydium", -6.0, 500_000_000, 2.0, "Raydium"),
            row("tiny-coin", 80.0, 50_000, 0.001, "TinyCoin"),
            row("bonk", 1.0, 1_000_000_000, 0.00002, "Bonk")]


TRENDING = {"coins": [{"item": {"id": "solana", "name": "Solana", "symbol": "sol",
                                "market_cap_rank": 6}},
                      {"item": {"id": "bitcoin", "name": "Bitcoin", "symbol": "btc",
                                "market_cap_rank": 1}}]}
NETWORK = {"health": "ok", "epoch": 1108, "absolute_slot": 478828172,
           "block_height": 456836958, "transaction_count": 570251374061}


class MoodTests(unittest.TestCase):
    def test_calm_when_moves_small(self):
        coins = clean_coins([row(f"c{i}", 0.5) for i in range(5)])
        self.assertEqual(compute_mood(coins)["label"], "Calm")

    def test_busy_and_stormy_thresholds(self):
        busy = clean_coins([row(f"c{i}", 3.0) for i in range(5)])
        stormy = clean_coins([row(f"c{i}", -7.0) for i in range(5)])
        self.assertEqual(compute_mood(busy)["label"], "Busy")
        self.assertEqual(compute_mood(stormy)["label"], "Stormy")

    def test_sol_crash_forces_stormy(self):
        markets = [row("solana", -9.0)] + [row(f"c{i}", 0.2) for i in range(6)]
        self.assertEqual(compute_mood(clean_coins(markets))["label"], "Stormy")

    def test_stablecoins_excluded_from_mood(self):
        mood = compute_mood(clean_coins(sample_markets()))
        self.assertEqual(mood["coins_counted"], 5)  # tether excluded

    def test_direction_from_breadth(self):
        up = clean_coins([row(f"c{i}", 1.0) for i in range(4)] + [row("x", -1.0)])
        self.assertEqual(compute_mood(up)["direction"], "leaning up")
        self.assertIn("published rule", compute_mood(up)["why"])


class LanguageTests(unittest.TestCase):
    def test_magnitude_words(self):
        self.assertEqual(magnitude_word(0.2), "barely moved")
        self.assertEqual(magnitude_word(10), "moved a lot")
        self.assertEqual(magnitude_word(30), "moved sharply")

    def test_explain_mover_plain_sentence(self):
        coin = clean_coins([row("solana", -3.47, price=59.24, name="Solana")])[0]
        text = explain_mover(coin)
        self.assertIn("moved noticeably down 3.5%", text)
        self.assertIn("$59.24", text)

    def test_tiny_coin_cannot_headline_movers(self):
        risers, fallers = top_movers(clean_coins(sample_markets()))
        self.assertNotIn("tiny-coin", [c["id"] for c in risers])
        self.assertEqual(risers[0]["id"], "jupiter-exchange-solana")
        self.assertEqual(fallers[0]["id"], "raydium")

    def test_no_advice_language_in_digests(self):
        b = build_briefing(sample_markets(), TRENDING, NETWORK,
                           captured_at="2026-12-08T00:00:00+00:00")
        for text in (digest_markdown(b), digest_whatsapp(b)):
            self.assertIn("not financial advice", text)
            for banned in ("buy now", "you should buy", "guaranteed", "to the moon"):
                self.assertNotIn(banned, text.lower())


class BriefingTests(unittest.TestCase):
    def setUp(self):
        self.b = build_briefing(sample_markets(), TRENDING, NETWORK,
                                captured_at="2026-12-08T00:00:00+00:00",
                                watchlist_ids=["solana", "bonk"])

    def test_cards_cover_changed_today(self):
        titles = [c["title"] for c in self.b["cards"]]
        for expected in ("The mood", "SOL, Solana's own coin", "How many rose?",
                         "What people are searching", "Solana network"):
            self.assertIn(expected, titles)

    def test_trending_marks_ecosystem_membership(self):
        flags = {t["id"]: t["in_solana_ecosystem"] for t in self.b["trending"]}
        self.assertEqual(flags, {"solana": True, "bitcoin": False})

    def test_network_sentence_plain(self):
        self.assertEqual(self.b["network"]["status"], "healthy")
        self.assertIn("epoch 1,108", self.b["network"]["sentence"])

    def test_missing_network_is_graceful(self):
        b = build_briefing(sample_markets(), None, None)
        self.assertEqual(b["network"]["status"], "unknown")

    def test_watchlist_in_digest(self):
        self.assertIn("Your watchlist", digest_whatsapp(self.b))
        self.assertEqual(len(self.b["watchlist"]), 2)

    def test_html_self_contained_and_safe(self):
        evil = sample_markets() + [row("evil", 1.0, name="<script>alert(1)</script>")]
        page = render_html(build_briefing(evil, TRENDING, NETWORK))
        self.assertNotIn("<script>alert(1)</script>", page)
        self.assertIn("localStorage", page)
        self.assertNotIn('src="http', page)       # no external scripts/images
        self.assertNotIn('<link rel="stylesheet"', page)
        self.assertIn("never asks for a wallet", page)

    def test_real_fixture_builds(self):
        fixture = Path("fixtures/live_capture.json")
        if not fixture.exists():
            self.skipTest("no fixture")
        data = json.loads(fixture.read_text())
        self.assertIn("captured_at", data)
        b = build_briefing(data["markets"], data.get("trending"), data.get("network"),
                           captured_at=data["captured_at"])
        self.assertGreater(b["mood"]["coins_counted"], 20)
        self.assertIsNotNone(b["sol"])


class ClientTests(unittest.TestCase):
    def test_retry_on_429_then_success(self):
        calls = []
        def opener(req, timeout=20):
            calls.append(req)
            return (429, b"slow down") if len(calls) == 1 else (200, b'[{"id":"solana"}]')
        with tempfile.TemporaryDirectory() as tmp:
            client = CoinGeckoClient(api_key=None, cache_dir=tmp, opener=opener,
                                     sleep=lambda s: None)
            self.assertEqual(client.solana_ecosystem_markets()[0]["id"], "solana")
            self.assertEqual(len(calls), 2)
            # second call served from disk cache — no new request
            client.solana_ecosystem_markets()
            self.assertEqual(len(calls), 2)

    def test_api_key_header_sent_but_not_cached_in_filename(self):
        seen = {}
        def opener(req, timeout=20):
            seen.update(dict(req.header_items()))
            return 200, b"[]"
        with tempfile.TemporaryDirectory() as tmp:
            client = CoinGeckoClient(api_key="secret-test-key", cache_dir=tmp,
                                     opener=opener, sleep=lambda s: None)
            client.trending()
            names = [p.name for p in Path(tmp).iterdir()]
        self.assertEqual(seen.get("X-cg-demo-api-key"), "secret-test-key")
        self.assertNotIn("secret-test-key", " ".join(names))

    def test_http_error_raises_fetch_error(self):
        def opener(req, timeout=20):
            return 401, b"no"
        with tempfile.TemporaryDirectory() as tmp:
            client = CoinGeckoClient(api_key=None, cache_dir=tmp, opener=opener,
                                     sleep=lambda s: None)
            with self.assertRaises(FetchError):
                client.trending()

    def test_solana_rpc_parsing(self):
        def opener(req, timeout=20):
            body = json.loads(req.data)
            result = "ok" if body["method"] == "getHealth" else {
                "epoch": 1108, "absoluteSlot": 478828172, "blockHeight": 1,
                "transactionCount": 2}
            return 200, json.dumps({"jsonrpc": "2.0", "id": 1, "result": result}).encode()
        status = solana_network_status(opener=opener)
        self.assertEqual(status["health"], "ok")
        self.assertEqual(status["epoch"], 1108)


class WatchlistTests(unittest.TestCase):
    def test_roundtrip_add_remove(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "watchlist.json"
            self.assertEqual(wl.load(path), [])
            wl.add("Solana", path); wl.add("bonk", path); wl.add("solana", path)
            self.assertEqual(wl.load(path), ["solana", "bonk"])
            self.assertEqual(wl.remove("solana", path), ["bonk"])


if __name__ == "__main__":
    unittest.main()
