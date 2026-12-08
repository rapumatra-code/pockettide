"""Network clients: CoinGecko (prices) + Solana public RPC (heartbeat).

Standard library only. Disk cache + polite retry on HTTP 429 so a free
CoinGecko key (or no key) is enough for a once-a-day consumer briefing.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

COINGECKO_BASE = "https://api.coingecko.com/api/v3"
SOLANA_RPC = "https://api.mainnet-beta.solana.com"
USER_AGENT = "PocketTide/1.0 (plain-language Solana briefing)"


class FetchError(RuntimeError):
    pass


def _default_opener(request, timeout=20):
    with urllib.request.urlopen(request, timeout=timeout) as resp:
        return resp.status, resp.read()


class CoinGeckoClient:
    def __init__(self, api_key=None, cache_dir=None, cache_ttl=900,
                 opener=None, sleep=time.sleep, max_retries=3):
        self.api_key = api_key if api_key is not None else os.environ.get("COINGECKO_API_KEY")
        self.cache_dir = Path(cache_dir) if cache_dir else Path(".cache/pockettide")
        self.cache_ttl = cache_ttl
        self.opener = opener or _default_opener
        self.sleep = sleep
        self.max_retries = max_retries

    def _cache_path(self, url):
        # Key material is never part of the cache key or filename.
        digest = hashlib.sha256(url.encode()).hexdigest()[:24]
        return self.cache_dir / f"cg-{digest}.json"

    def get_json(self, path, params=None):
        url = COINGECKO_BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        cache = self._cache_path(url)
        if cache.exists() and time.time() - cache.stat().st_mtime < self.cache_ttl:
            return json.loads(cache.read_text())
        headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
        if self.api_key:
            headers["x-cg-demo-api-key"] = self.api_key
        last_error = None
        for attempt in range(self.max_retries + 1):
            try:
                status, body = self.opener(urllib.request.Request(url, headers=headers))
            except urllib.error.HTTPError as exc:  # real opener path
                status, body = exc.code, exc.read() if hasattr(exc, "read") else b""
            except OSError as exc:
                last_error = FetchError(f"CoinGecko unreachable: {exc}")
                status, body = None, b""
            if status == 200:
                data = json.loads(body.decode("utf-8"))
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                cache.write_text(json.dumps(data))
                return data
            if status in (429, 500, 502, 503) and attempt < self.max_retries:
                self.sleep(2 ** attempt * 2)  # 2s, 4s, 8s — polite backoff
                continue
            if status is not None:
                raise FetchError(f"CoinGecko HTTP {status} for {path}")
        raise last_error or FetchError(f"CoinGecko request failed for {path}")

    def solana_ecosystem_markets(self, per_page=50):
        return self.get_json("/coins/markets", {
            "vs_currency": "usd", "category": "solana-ecosystem",
            "order": "market_cap_desc", "per_page": per_page, "page": 1,
            "sparkline": "false", "price_change_percentage": "24h,7d"})

    def trending(self):
        return self.get_json("/search/trending")


def solana_network_status(rpc_url=SOLANA_RPC, opener=None):
    """Read-only heartbeat via Solana's public JSON-RPC. No wallet, no signing."""
    opener = opener or _default_opener
    out = {}
    for method, key in (("getHealth", "health"), ("getEpochInfo", "epoch_info")):
        payload = json.dumps({"jsonrpc": "2.0", "id": 1, "method": method}).encode()
        request = urllib.request.Request(
            rpc_url, data=payload,
            headers={"Content-Type": "application/json", "User-Agent": USER_AGENT})
        try:
            status, body = opener(request)
        except OSError:  # public RPC can be slow; one retry, then give up
            status, body = opener(request)
        if status != 200:
            raise FetchError(f"Solana RPC HTTP {status} for {method}")
        out[key] = json.loads(body.decode("utf-8")).get("result")
    info = out.get("epoch_info") or {}
    return {"health": out.get("health"), "epoch": info.get("epoch"),
            "absolute_slot": info.get("absoluteSlot"),
            "block_height": info.get("blockHeight"),
            "transaction_count": info.get("transactionCount")}
