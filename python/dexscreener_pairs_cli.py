#!/usr/bin/env python3
"""Zero-dependency CLI starter for the DEX Screener Pairs Scraper Apify Actor.

Usage:
    export APIFY_TOKEN="apify_api_..."
    python3 python/dexscreener_pairs_cli.py
    python3 python/dexscreener_pairs_cli.py --query ethereum --max-results 10
    python3 python/dexscreener_pairs_cli.py --query USDC --max-results 20 --csv pairs.csv
    python3 python/dexscreener_pairs_cli.py --dry-run
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ACTOR_ID = "benthepythondev~dexscreener-pairs-scraper"
API_BASE = "https://api.apify.com/v2"
PRODUCT_URL = "https://apify.com/benthepythondev/dexscreener-pairs-scraper"
TOKEN_URL = "https://console.apify.com/settings/integrations"
DEFAULT_QUERY = "USDC"
DEFAULT_MAX_RESULTS = 3
MAX_RESULTS_LIMIT = 1000
START_EVENT_USD = 0.00005
RESULT_EVENT_USD = 0.003
DEFAULT_MEMORY_MB = 512
MIN_MEMORY_MB = 512
NEW_PAIR_DAYS = 7

ACTOR_FIELDS = [
    "name",
    "quotetoken_name",
    "url",
    "symbol",
    "quotetoken_symbol",
    "fdv",
    "dexid",
    "chainid",
    "priceusd",
    "marketcap",
    "pairaddress",
    "pricenative",
    "paircreatedat",
    "h1",
    "source",
    "scraped_at",
]

DERIVED_FIELDS = [
    "token_pair",
    "price_usd",
    "pair_created_iso",
    "pair_age_days",
    "is_new_pair",
    "dex_venue",
    "fdv_marketcap_ratio",
    "records_returned",
    "unique_chains",
    "unique_dexs",
    "total_market_cap_usd",
    "total_h1_volume_usd",
    "new_pairs_returned",
]

CSV_COLUMNS = ACTOR_FIELDS + DERIVED_FIELDS


def build_input(
    max_results: Any = DEFAULT_MAX_RESULTS, query: Any = DEFAULT_QUERY
) -> Dict[str, Any]:
    """Build the Actor input object, keeping only values the input schema accepts."""
    try:
        max_int = int(max_results)
    except (TypeError, ValueError):
        max_int = DEFAULT_MAX_RESULTS
    text = DEFAULT_QUERY if query is None else str(query).strip()
    if not text:
        raise ValueError(
            "query must not be empty; DEX Screener search requires a term such as USDC or ethereum"
        )
    return {
        "query": text,
        "maxResults": max(1, min(MAX_RESULTS_LIMIT, max_int)),
    }


def estimate_cap(actor_input: Dict[str, Any], memory_mb: int = DEFAULT_MEMORY_MB) -> float:
    """Worst-case Free-plan charge: start events plus one result per allowed record."""
    results = max(0, int(actor_input.get("maxResults", 0) or 0))
    start_events = max(1, math.ceil(int(memory_mb) / 1024))
    return round(start_events * START_EVENT_USD + results * RESULT_EVENT_USD, 6)


def build_run_url(
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
    api_base: str = API_BASE,
) -> str:
    params: Dict[str, Any] = {}
    if max_charge_usd is not None:
        params["maxTotalChargeUsd"] = f"{float(max_charge_usd):.5f}"
    if timeout_secs is not None:
        params["timeout"] = int(timeout_secs)
    if memory_mb is not None:
        params["memory"] = int(memory_mb)
    query = f"?{urlencode(params)}" if params else ""
    return f"{api_base}/acts/{ACTOR_ID}/run-sync-get-dataset-items{query}"


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _number(value: Any) -> Optional[float]:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        result = float(value)
        return result if math.isfinite(result) else None
    text = str(value).strip()
    if not text:
        return None
    try:
        result = float(text)
    except ValueError:
        return None
    return result if math.isfinite(result) else None


def _parse_iso(value: Any) -> Optional[datetime]:
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _pair_created_ms(value: Any) -> Optional[float]:
    ms = _number(value)
    if ms is None or ms <= 0:
        return None
    return ms


def pair_created_iso(value: Any) -> Optional[str]:
    """Convert a pairCreatedAt epoch-millisecond value to UTC ISO seconds."""
    ms = _pair_created_ms(value)
    if ms is None:
        return None
    try:
        created = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return created.strftime("%Y-%m-%dT%H:%M:%SZ")


def pair_age_days(pair_created_at: Any, scraped_at: Any) -> Optional[int]:
    """Whole days between pair creation and the Actor scrape, clamped to 0."""
    ms = _pair_created_ms(pair_created_at)
    scraped = _parse_iso(scraped_at)
    if ms is None or scraped is None:
        return None
    try:
        created = datetime.fromtimestamp(ms / 1000.0, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    seconds = (scraped - created).total_seconds()
    if not math.isfinite(seconds):
        return None
    return max(0, int(seconds // 86400))


def token_pair(row: Dict[str, Any]) -> Optional[str]:
    base = _text(row.get("symbol"))
    quote = _text(row.get("quotetoken_symbol"))
    if not base or not quote:
        return None
    return f"{base}/{quote}"


def dex_venue(row: Dict[str, Any]) -> Optional[str]:
    chain = _text(row.get("chainid"))
    dex = _text(row.get("dexid"))
    if chain and dex:
        return f"{chain}:{dex}"
    return chain or dex or None


def fdv_marketcap_ratio(row: Dict[str, Any]) -> Optional[float]:
    fdv = _number(row.get("fdv"))
    cap = _number(row.get("marketcap"))
    if fdv is None or cap is None or cap <= 0:
        return None
    return round(fdv / cap, 6)


def _row_fields(row: Dict[str, Any]) -> Dict[str, Any]:
    age = pair_age_days(row.get("paircreatedat"), row.get("scraped_at"))
    return {
        "token_pair": token_pair(row),
        "price_usd": _number(row.get("priceusd")),
        "pair_created_iso": pair_created_iso(row.get("paircreatedat")),
        "pair_age_days": age,
        "is_new_pair": bool(age is not None and age <= NEW_PAIR_DAYS),
        "dex_venue": dex_venue(row),
        "fdv_marketcap_ratio": fdv_marketcap_ratio(row),
    }


def _money(value: float) -> Any:
    rounded = round(value, 2)
    return int(rounded) if rounded == int(rounded) else rounded


def run_stats(rows: List[Dict[str, Any]]) -> Dict[str, Any]:
    caps = [v for v in (_number(row.get("marketcap")) for row in rows) if v is not None]
    volumes = [v for v in (_number(row.get("h1")) for row in rows) if v is not None]
    chains = {_text(row.get("chainid")) for row in rows if _text(row.get("chainid"))}
    dexs = {_text(row.get("dexid")) for row in rows if _text(row.get("dexid"))}
    return {
        "records_returned": len(rows),
        "unique_chains": len(chains),
        "unique_dexs": len(dexs),
        "total_market_cap_usd": _money(sum(caps)) if caps else 0,
        "total_h1_volume_usd": _money(sum(volumes)) if volumes else 0,
        "new_pairs_returned": sum(1 for row in rows if row.get("is_new_pair") is True),
    }


def normalize_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Keep every Actor field and add derived pair and run fields."""
    normalized: List[Dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        normalized.append({**row, **_row_fields(row)})
    stats = run_stats(normalized)
    return [{**row, **stats} for row in normalized]


def normalize_row(row: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    rows = normalize_rows([row])
    return rows[0] if rows else None


def _csv_cell(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, (list, dict)):
        return json.dumps(value, ensure_ascii=False)
    return value


def flatten_row(row: Dict[str, Any]) -> Dict[str, Any]:
    return {column: _csv_cell(row.get(column)) for column in CSV_COLUMNS}


def write_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        for row in rows:
            writer.writerow(flatten_row(row))


def fetch(
    actor_input: Dict[str, Any],
    token: str,
    max_charge_usd: Optional[float] = None,
    timeout_secs: Optional[int] = None,
    memory_mb: Optional[int] = None,
) -> List[Dict[str, Any]]:
    url = build_run_url(
        max_charge_usd=max_charge_usd,
        timeout_secs=timeout_secs,
        memory_mb=memory_mb,
    )
    body = json.dumps(actor_input).encode("utf-8")
    request = Request(
        url,
        data=body,
        method="POST",
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "starter-dexscreener-pairs-scraper/1.0",
            "X-IE-Probe": "1",
        },
    )
    try:
        with urlopen(request, timeout=600) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:500]
        raise RuntimeError(f"Apify API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach the Apify API: {exc.reason}") from exc
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected response from the Apify API: {str(payload)[:500]}")
    return payload


def summarize(rows: List[Dict[str, Any]]) -> str:
    if not rows:
        return "0 pair records returned"
    stats = run_stats(rows)
    return (
        f"{stats['records_returned']} pair record(s), "
        f"{stats['unique_chains']} chain(s), "
        f"{stats['unique_dexs']} dex(es), "
        f"{stats['new_pairs_returned']} new pair(s)"
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Search DEX Screener trading pairs with the DEX Screener Pairs Scraper Apify Actor.",
        epilog=f"Actor page: {PRODUCT_URL}",
    )
    parser.add_argument(
        "--query",
        default=DEFAULT_QUERY,
        help='DEX Screener search term such as USDC or ethereum (default "USDC")',
    )
    parser.add_argument(
        "--max-results",
        type=int,
        default=DEFAULT_MAX_RESULTS,
        help="Maximum pair records saved by the Actor, 1-1000 (default 3)",
    )
    parser.add_argument(
        "--max-charge",
        type=float,
        default=None,
        help="Apify maxTotalChargeUsd cap; defaults to the computed worst case",
    )
    parser.add_argument("--timeout", type=int, default=None, help="Apify run timeout in seconds")
    parser.add_argument(
        "--memory",
        type=int,
        default=DEFAULT_MEMORY_MB,
        help=f"Apify run memory in MB (minimum {MIN_MEMORY_MB}, default {DEFAULT_MEMORY_MB})",
    )
    parser.add_argument(
        "--token",
        default=None,
        help="Apify token (default: APIFY_TOKEN environment variable)",
    )
    parser.add_argument("--output", default=None, help="Write the full JSON rows to this file")
    parser.add_argument("--csv", dest="csv_path", default=None, help="Write a flat CSV to this file")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the request without calling Apify",
    )
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    if args.memory < MIN_MEMORY_MB:
        print(f"Input error: --memory must be at least {MIN_MEMORY_MB}", file=sys.stderr)
        return 2
    try:
        payload = build_input(max_results=args.max_results, query=args.query)
    except ValueError as exc:
        print(f"Input error: {exc}", file=sys.stderr)
        return 2
    computed_cap = estimate_cap(payload, args.memory)
    cap = args.max_charge if args.max_charge is not None else computed_cap
    if not (cap > 0):
        print("Input error: --max-charge must be greater than 0", file=sys.stderr)
        return 2
    url = build_run_url(max_charge_usd=cap, timeout_secs=args.timeout, memory_mb=args.memory)
    if args.dry_run:
        print(
            json.dumps(
                {
                    "url": url,
                    "input": payload,
                    "max_total_charge_usd": cap,
                    "estimated_max_charge_usd": computed_cap,
                },
                indent=2,
            )
        )
        return 0
    token = args.token or os.environ.get("APIFY_TOKEN", "")
    if not token:
        print(
            f"Missing APIFY_TOKEN. Get a free token at {TOKEN_URL} and export APIFY_TOKEN.",
            file=sys.stderr,
        )
        return 2
    try:
        rows = fetch(
            payload,
            token,
            max_charge_usd=cap,
            timeout_secs=args.timeout,
            memory_mb=args.memory,
        )
    except RuntimeError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    normalized = normalize_rows(rows)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as handle:
            json.dump(normalized, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
    if args.csv_path:
        write_csv(normalized, args.csv_path)
    if args.output or args.csv_path:
        print(summarize(normalized), file=sys.stderr)
        if args.output:
            print(f"JSON: {args.output}", file=sys.stderr)
        if args.csv_path:
            print(f"CSV: {args.csv_path}", file=sys.stderr)
    else:
        print(json.dumps(normalized, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
